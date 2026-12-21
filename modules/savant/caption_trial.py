# SPDX-License-Identifier: Apache-2.0
"""B11: compare approved caption supervision and issue-rule imitation on held-out tables."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from math import log
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bi-improve"))
import improve


def read_columns(path):
    columns = defaultdict(dict)
    with path.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            if row["status"] == "approved" and row["subject"].startswith("column:"):
                columns[row["subject"]][row["attr"]] = row["value"]
    return columns


def words(name):
    return re.findall(r"[a-z0-9]+", name.lower())


def winner(votes, fallback):
    return min(votes, key=lambda label: (-votes[label], label)) if votes else fallback


def field(subject, attrs, raw):
    name = subject.rsplit(".", 1)[1]
    return dict(name=name, caption=None if raw else attrs.get("caption"),
                description=None if raw else attrs.get("description"),
                hidden=not raw and attrs.get("hidden") == "true",
                kind="column", role="dimension", aggregation=None, formula=None, remote=None)


def issue_features(item):
    caption = item["caption"] or item["name"]
    length = len(item["description"] or "")
    return (
        f'hidden={item["hidden"]}',
        f'caption_present={bool(item["caption"])}',
        f'description_length={min(length // 5, 10)}',
        f'caption_starts_digit={caption[0].isdigit()}',
        f'caption_starts_z={caption.lower().startswith("z")}',
        f'name_has_underscore={"_" in item["name"]}',
        f'name_lowercase={item["name"].islower()}',
    )


def issue_labels(item):
    inventory = dict(fields=[item], folders=[], relationships=[], drills=["out of scope"], ordering="")
    return {row["kind"] for row in improve.issues(inventory)}


def learn_issues(examples, weights):
    labeled = [(issue_features(item), issue_labels(item)) for item in examples]
    labels = sorted(set().union(*(expected for _, expected in labeled)))
    domains = defaultdict(set)
    for features, expected in labeled:
        for label in labels:
            weights["issue-prior", "all"][(label, label in expected)] += 1
        for feature in features:
            domains[feature.split("=", 1)[0]].add(feature)
            for label in labels:
                weights["issue", feature][(label, label in expected)] += 1
    return labels, domains


def predict_issues(item, labels, domains, weights):
    priors = weights.get(("issue-prior", "all"), {})
    predicted = set()
    for label in labels:
        positive, negative = priors.get((label, True), 0), priors.get((label, False), 0)
        score = log((positive + 1) / (negative + 1))
        for feature in issue_features(item):
            counts = weights.get(("issue", feature))
            if counts is None:
                continue
            # Each feature family contributes one categorical observation.
            size = len(domains[feature.split("=", 1)[0]])
            score += log((counts.get((label, True), 0) + 1) / (positive + size))
            score -= log((counts.get((label, False), 0) + 1) / (negative + size))
        if score > 0:
            predicted.add(label)
    return predicted


def weight_rows(weights):
    for (kind, key), votes in sorted(weights.items()):
        for label, count in sorted(votes.items()):
            if kind in ("issue", "issue-prior"):
                label, positive = label
                yield kind, key, label, str(positive).lower(), count
            else:
                yield kind, key, label, "", count


def ask_ollama(url, model, train, test):
    examples = [[subject.rsplit(".", 1)[1], data["caption"]] for subject, data in train]
    names = {subject: subject.split(":", 1)[1] for subject, _ in test}
    prompt = (
        "Give readable captions for database fields. Return a JSON object keyed by the exact input "
        "field IDs, with caption strings as values. Follow the style of these examples.\n"
        f"Examples: {json.dumps(examples)}\nFields: {json.dumps(list(names.values()))}"
    )
    payload = dict(model=model, prompt=prompt, format="json", stream=False,
                   options=dict(temperature=0, seed=42, num_predict=1200))
    request = Request(url.rstrip("/") + "/api/generate", json.dumps(payload).encode(),
                      {"Content-Type": "application/json"})
    with urlopen(request, timeout=120) as response:
        result = json.load(response)
    predictions = json.loads(result["response"])
    if not isinstance(predictions, dict):
        raise ValueError("Expected an Ollama JSON object")
    return {subject: predictions.get(key, "") for subject, key in names.items()}, result


def write_rows(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def run(metadata, output, holdout, ollama=None, model=None):
    columns = read_columns(metadata)
    train, test = [], []
    for subject, attrs in sorted(columns.items()):
        table = subject.split(":", 1)[1].split(".", 1)[0]
        (test if table in holdout else train).append((subject, attrs))
    train_captions = [(s, a) for s, a in train if a.get("caption")]
    test_captions = [(s, a) for s, a in test if a.get("caption")]
    if not train_captions or not test_captions:
        raise ValueError("Need approved captions on both sides of the table split")

    weights = defaultdict(Counter)
    for subject, attrs in train_captions:
        name = subject.rsplit(".", 1)[1]
        caption = attrs["caption"]
        weights["field", name][caption] += 1
        tokens, labels = words(name), caption.split()
        if len(tokens) == len(labels):
            for token, label in zip(tokens, labels):
                weights["token", token][label] += 1

    issue_examples = [field(s, a, raw) for s, a in train for raw in (False, True)]
    labels, domains = learn_issues(issue_examples, weights)

    output.mkdir(parents=True, exist_ok=True)
    write_rows(output / "caption-trial-weights.csv", ["model", "feature", "label", "positive", "votes"],
               weight_rows(weights))

    local = {}
    if ollama:
        local, receipt = ask_ollama(ollama, model, train_captions, test_captions)
        write_rows(output / "caption-trial-compute.csv", ["backend", "model", "input_tokens", "output_tokens", "done_reason"],
                   [(f"Ollama ({urlsplit(ollama).hostname})", model,
                     receipt["prompt_eval_count"], receipt["eval_count"],
                     receipt.get("done_reason", ""))])

    results = []
    seen_names = {subject.rsplit(".", 1)[1] for subject, _ in train_captions}
    for subject, attrs in test_captions:
        name = subject.rsplit(".", 1)[1]
        lexical = " ".join(winner(weights.get(("token", token)), token.capitalize()) for token in words(name))
        predictions = {"bi-improve": improve.pretty(name), "votes": winner(weights.get(("field", name)), lexical)}
        if ollama:
            predictions[model] = local[subject] if isinstance(local[subject], str) else ""
        for method, prediction in predictions.items():
            expected = attrs["caption"]
            match = (prediction or "").casefold() == expected.casefold()
            split = "seen" if name in seen_names else "unseen"
            results.append(("caption", subject, method, expected, prediction, int(match), split))
    for subject, attrs in test:
        for raw in (False, True):
            item = field(subject, attrs, raw)
            expected = issue_labels(item)
            predicted = predict_issues(item, labels, domains, weights)
            results.append(("issues", subject + (":raw" if raw else ":curated"), "naive-bayes",
                            "|".join(sorted(expected)), "|".join(sorted(predicted)), int(expected == predicted), ""))
    write_rows(output / "caption-trial-results.csv",
               ["task", "subject", "method", "expected", "prediction", "match", "name_split"], results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metadata", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--holdout", nargs="+", default=["dim_provider", "fct_claim"])
    parser.add_argument("--ollama")
    parser.add_argument("--model", default="qwen2.5:3b")
    args = parser.parse_args()
    run(args.metadata, args.output, set(args.holdout), args.ollama, args.model)

"""Everyday asks from Spider's dev set, labelled with the High word their gold SQL means.

Spider (Tao Yu, Rui Zhang, Kai Yang, Michihiro Yasunaga, Dongxu Wang, Zifan Li, James Ma, Irene Li, Qingning Yao,
Shanelle Roman, Zilin Zhang and Dragomir Radev; Yale, EMNLP 2018): 1,034 questions written by 11 college students
years before rows/phrasings.csv existed, so they are blind to it. The dataset is CC BY-SA 4.0, so asks-spider-dev.csv
stays CC BY-SA 4.0 and keeps this credit. Only the question text and a label are kept; no database content.

Labels come from the shape of the gold SQL alone, not from the question, so the phrasings can't leak into them:
  count where  SELECT count(*) FROM t WHERE ...      (one table, nothing nested)
  count by     SELECT x, count(*) FROM t GROUP BY x
  average of   SELECT avg(x) FROM t
  none         everything else (a phrasing that grabs one of these is counted wrong)

  python3 findings/handoff/spider.py dev.json > findings/handoff/asks-spider-dev.csv
"""

import csv
import json
import re
import sys

LABELS = [
    ("count where", r"^select count\(\*\) from \w+(?: as \w+)? where (?!.*\b(select|join|group|having|union|intersect|except|order|limit)\b).*$"),
    ("count by", r"^select (?:\w+\.)?(\w+) ?, count\(\*\) from \w+(?: as \w+)? group by (?:\w+\.)?\1$"),
    ("count by", r"^select count\(\*\) ?, (?:\w+\.)?(\w+) from \w+(?: as \w+)? group by (?:\w+\.)?\1$"),
    ("average of", r"^select avg\((?:\w+\.)?\w+\) from \w+(?: as \w+)?$"),
]


def label(sql):
    q = re.sub(r"\s+", " ", sql.strip().lower()).rstrip(";").strip()
    for word, pat in LABELS:
        if re.match(pat, q):
            return word
    return "none"


def main(path):
    with open(path, encoding="utf-8") as f:
        rows = json.load(f)
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(["id", "ask", "expect", "author", "licence"])
    for i, r in enumerate(rows):
        w.writerow(["spider-dev-%04d" % i, r["question"], label(r["query"]), "Spider annotators (Yale, 2018)", "CC BY-SA 4.0"])


if __name__ == "__main__":
    main(sys.argv[1])

# SPDX-License-Identifier: Apache-2.0
"""Thinking is never the answer: the one copy of strip_think, used by the Ask box's fallback bench and by
pocket-kin's bench_high (audit3 CW-P1-3; dup-scan found the two copies)."""
import re


def strip_think(text):
    """Whole <think> blocks go, so does everything before a closing tag whose opening tag the template wrote, and an
    unclosed block to the end (cut off mid-thought)."""
    text = re.sub(r"(?is)<think>.*?</think>", "", text or "")
    text = re.split(r"(?i)</think>", text)[-1]
    return re.split(r"(?i)<think>", text)[0]

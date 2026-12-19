# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The C rung: to_lang.Writer with the c rows of backends.csv (kept as its own name for metal.py and the tests)."""
from to_lang import Writer


class CWriter(Writer):
    def __init__(self, prog, fname):
        super().__init__(prog, fname, "c")

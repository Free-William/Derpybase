#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Maple Hollow Community Food Bank: invented from the rows in spec/ by ../synth.py. Run: python build.py"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.exit(subprocess.call([sys.executable, os.path.join(os.path.dirname(HERE), "synth.py"), HERE]))

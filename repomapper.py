#!/usr/bin/env python3
"""Run repomapper from a checkout: ./repomapper.py <command> ...  (same as python3 -m repomapper)."""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from repomapper.__main__ import main

main()

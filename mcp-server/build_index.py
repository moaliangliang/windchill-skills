#!/usr/bin/env python3
"""Convenience wrapper: `python build_index.py ...` — delegates to windchill_mcp package."""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from windchill_mcp.build_index import main

main()

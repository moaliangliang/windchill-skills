#!/usr/bin/env python3
"""Convenience wrapper: `python server.py` — delegates to windchill_mcp package."""

import sys
import os

# Ensure the package is importable from the project root
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from windchill_mcp import main

main()

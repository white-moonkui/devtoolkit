#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
DevToolkit - AI辅助开发工具包
"""
import os
import sys
import argparse
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
sys.path.insert(0, str(SCRIPT_DIR / "src"))

from devtoolkit import __version__
from devtoolkit.cli import main

if __name__ == "__main__":
    main()

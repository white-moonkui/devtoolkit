#!/usr/bin/env python
# -*- coding: utf-8 -*-
import sys
import os
from pathlib import Path

# Use ASCII symbols for Windows GBK compatibility
OK = "[OK]"
FAIL = "[X]"
WARN = "[!]"

# Get project root (parent of devtoolkit directory)
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent

# Switch to project root
os.chdir(PROJECT_ROOT)
sys.path.insert(0, str(SCRIPT_DIR / "src"))

print("=" * 60)
print("DevToolkit Health Check")
print("=" * 60)

# 1. Check core modules
print("\n1. Checking core modules...")
try:
    from devtoolkit import __version__
    print(f"   {OK} Version: {__version__}")
except Exception as e:
    print(f"   {FAIL} Failed: {e}")

try:
    from devtoolkit.evolution import (
        load_errors, save_errors, add_error,
        Category, ProgressiveDisclosure, COMPACT_FILE
    )
    print(f"   {OK} evolution.py imported successfully")
except Exception as e:
    print(f"   {FAIL} evolution.py import failed: {e}")

try:
    from devtoolkit.bridge import SHARED, LOCAL
    print(f"   {OK} bridge.py imported successfully")
    print(f"   - Shared path: {SHARED}")
    print(f"   - Local path: {LOCAL}")
except Exception as e:
    print(f"   {FAIL} bridge.py import failed: {e}")

try:
    from devtoolkit.reviewer import review_code
    print(f"   {OK} reviewer.py imported successfully")
except Exception as e:
    print(f"   {FAIL} reviewer.py import failed: {e}")

try:
    from devtoolkit.snap import create_snap, list_snaps
    print(f"   {OK} snap.py imported successfully")
except Exception as e:
    print(f"   {FAIL} snap.py import failed: {e}")

# 2. Check config
print("\n2. Checking config file...")
config_file = Path.cwd() / ".devtoolkit" / "config"
if config_file.exists():
    content = config_file.read_text(encoding='utf-8')
    if 'SHARED_EVO_PATH=' in content:
        print(f"   {OK} config file exists")
        for line in content.split('\n'):
            if line.startswith('SHARED_EVO_PATH='):
                raw_path = line.split('=', 1)[1].strip()
                # Expand environment variables like %USERPROFILE%
                expanded_path = os.path.expandvars(raw_path)
                if expanded_path == raw_path:
                    expanded_path = os.path.expanduser(raw_path)
                path = expanded_path
                if Path(path).exists():
                    print(f"   {OK} shared file path correct: {path}")
                else:
                    print(f"   {FAIL} shared file not found: {path}")
                break
    else:
        print(f"   {FAIL} config file format error")
else:
    print(f"   {FAIL} config file not found")

# 3. Check shared file (read from config)
print("\n3. Checking shared file...")
SHARED_FILE = None
config_file = Path.cwd() / ".devtoolkit" / "config"
if config_file.exists():
    content = config_file.read_text(encoding='utf-8')
    for line in content.split('\n'):
        if line.startswith('SHARED_EVO_PATH='):
            raw_path = line.split('=', 1)[1].strip()
            expanded_path = os.path.expandvars(raw_path)
            if expanded_path == raw_path:
                expanded_path = os.path.expanduser(raw_path)
            if expanded_path and Path(expanded_path).exists():
                SHARED_FILE = Path(expanded_path)
                break

if SHARED_FILE and SHARED_FILE.exists():
    print(f"   {OK} shared file exists: {SHARED_FILE}")
    try:
        import json
        with open(SHARED_FILE, encoding='utf-8') as f:
            data = json.load(f)
        if isinstance(data, list):
            print(f"   {OK} shared file format correct, {len(data)} records")
            # Count by status
            new_count = sum(1 for e in data if e.get('status') == 'new')
            print(f"   - Status: new: {new_count} records")
            dev_count = sum(1 for e in data if e.get('category', '').startswith('dev_'))
            test_count = sum(1 for e in data if e.get('category', '').startswith('test_'))
            print(f"   - Dev issues: {dev_count} records")
            print(f"   - Test issues: {test_count} records")
        else:
            print(f"   {FAIL} shared file format error")
    except Exception as e:
        print(f"   {FAIL} shared file parse failed: {e}")
else:
    print(f"   {FAIL} shared file not found")

# 4. Check local file
print("\n4. Checking local file...")
local_file = Path.cwd() / ".devtoolkit" / "evolution.json"
if local_file.exists():
    print(f"   {OK} local file exists: {local_file}")
    try:
        import json
        with open(local_file, encoding='utf-8') as f:
            data = json.load(f)
        if isinstance(data, list):
            print(f"   {OK} local file format correct, {len(data)} records")
        else:
            print(f"   {FAIL} local file format error")
    except Exception as e:
        print(f"   {FAIL} local file parse failed: {e}")
else:
    print(f"   {WARN} local file not found (first time use)")

# 5. Test loading errors
print("\n5. Testing load errors...")
try:
    from devtoolkit.evolution import load_errors
    errors = load_errors(status="new", limit=5, details=True)
    print(f"   {OK} loaded {len(errors)} errors to review")
    if errors:
        print("   First 3:")
        for i, e in enumerate(errors[:3], 1):
            print(f"     {i}. [{e.get('category')}] {e.get('summary', '')[:40]}")
except Exception as e:
    print(f"   {FAIL} load failed: {e}")

print("\n" + "=" * 60)
print("Health Check Complete")
print("=" * 60)

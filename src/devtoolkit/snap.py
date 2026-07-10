#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""DevToolkit Snap - 快照管理"""
import json
import shutil
import difflib
from datetime import datetime
from pathlib import Path

# 动态推断项目根目录: devtoolkit/src/devtoolkit/../../../ = 项目根
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
SNAPSHOT_DIR = PROJECT_ROOT / ".devtoolkit" / "snapshots"


def get_id():
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def create_snap(msg=""):
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    sid = get_id()
    sd = SNAPSHOT_DIR / sid
    sd.mkdir()
    meta = {"id": sid, "timestamp": datetime.now().isoformat(), "message": msg, "files": []}
    src = sd / "src"
    src.mkdir()
    for item in ['src', 'tests', 'SPEC.md', 'PLAN.md']:
        if (PROJECT_ROOT / item).exists():
            dest = src / item
            if (PROJECT_ROOT / item).is_dir():
                shutil.copytree(PROJECT_ROOT / item, dest)
            else:
                shutil.copy2(PROJECT_ROOT / item, dest)
            meta["files"].append(item)
    with open(sd / "meta.json", 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    evo = PROJECT_ROOT / ".devtoolkit/evolution.json"
    if evo.exists():
        shutil.copy2(evo, sd / "evolution.json")
    print(f"[OK] 快照: {sid}")


def list_snaps():
    if not SNAPSHOT_DIR.exists():
        print("无快照")
        return
    snaps = []
    for d in SNAPSHOT_DIR.iterdir():
        if d.is_dir():
            mf = d / "meta.json"
            if mf.exists():
                try:
                    snaps.append(json.load(open(mf, encoding='utf-8')))
                except:
                    snaps.append({"id": d.name})
            else:
                snaps.append({"id": d.name})
    snaps.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
    print(f"\n快照 ({len(snaps)}个):")
    for s in snaps:
        print(f"  {s['id']} | {s.get('message','')}")


def restore_snap(sid):
    sd = SNAPSHOT_DIR / sid
    if not sd.exists():
        print("不存在")
        return
    confirm = input(f"恢复{sid}? y/n:")
    if confirm.lower() != 'y':
        print("取消")
        return
    src = sd / "src"
    if src.exists():
        for item in src.iterdir():
            dest = PROJECT_ROOT / item.name
            if item.is_dir():
                if dest.exists():
                    shutil.rmtree(dest)
                shutil.copytree(item, dest)
            else:
                shutil.copy2(item, dest)
    print(f"[OK] 已恢复")


def diff_snap(sid):
    sd = SNAPSHOT_DIR / sid
    if not sd.exists():
        print("不存在")
        return
    print(f"\n快照: {sid}")
    src = sd / "src"
    if not src.exists():
        print("无源码")
        return
    for sf in src.rglob('*'):
        if sf.is_file():
            cf = PROJECT_ROOT / sf.relative_to(src)
            print(f"\n{sf.relative_to(src)}")
            if not cf.exists():
                print("  新文件")
            else:
                try:
                    od = sf.read_text(encoding='utf-8')
                    nd = cf.read_text(encoding='utf-8')
                    if od != nd:
                        for line in list(difflib.unified_diff(od.splitlines(), nd.splitlines(), lineterm=''))[:10]:
                            print(f"  {line}")
                except:
                    pass

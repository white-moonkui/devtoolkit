#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""DevToolkit Bridge - 数据同步"""
import json
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path.cwd()
LOCAL = PROJECT_ROOT / ".devtoolkit" / "evolution.json"
COMPACT = PROJECT_ROOT / ".devtoolkit" / "evolution_compact.json"
SHARED = Path(__import__('os').environ.get('DEV_TOOLKIT_EVO', ''))
PROJ_EVO = Path(__file__).resolve().parent.parent.parent.parent / ".devtoolkit" / "evolution.json"


def load(p):
    if not p.exists(): return {}
    try: return json.load(open(p, encoding='utf-8'))
    except: return {}


def save(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=2)


def sync_all():
    print("\n" + "="*40 + "\n同步\n" + "="*40)
    srcs = {}
    if LOCAL.exists(): srcs['本地'] = load(LOCAL)
    if COMPACT.exists(): srcs['紧凑'] = load(COMPACT)
    if SHARED.exists(): srcs['共享'] = load(SHARED)
    if PROJ_EVO.exists(): srcs['PE'] = load(PROJ_EVO)
    for n, d in srcs.items(): print(f"{n}: {len(d.get('errors',[])) if isinstance(d,dict) else len(d)}条")
    merged, ids = [], set()
    for d in srcs.values():
        items = d.get('errors',[]) if isinstance(d,dict) else (d if isinstance(d,list) else [])
        for i in items:
            if i.get('id') not in ids:
                ids.add(i.get('id')); merged.append(i)
    merged.sort(key=lambda x: x.get('timestamp',''), reverse=True)
    print(f"\n合并: {len(merged)}条")
    save(LOCAL, {"errors": merged, "last_sync": datetime.now().isoformat()})
    if SHARED: save(SHARED, merged)
    print("完成")


def export_to(fmt):
    data = load(LOCAL)
    errors = data.get('errors', [])
    if fmt == "json":
        save(PROJECT_ROOT / "errors.json", errors)
        print("[OK] errors.json")
    elif fmt == "markdown":
        md = "# 错误记录\n\n"
        for e in errors:
            md += f"## {e.get('id')} - {e.get('category')}\n"
            md += f"**问题**: {e.get('problem')}\n\n**解决**: {e.get('solution')}\n\n---\n\n"
        (PROJECT_ROOT / "ERRORS.md").write_text(md, encoding='utf-8')
        print("[OK] ERRORS.md")



def import_from(source):
    print(f"[TODO] 从 {source} 导入")
# -*- coding: utf-8 -*-
"""
DevToolkit 路径自愈模块
自动修复因项目复制导致的硬编码路径问题
"""
import os
import re
import sys
from pathlib import Path


def get_project_root():
    """
    推断项目根目录
    fix_paths.py 位于 devtoolkit/src/devtoolkit/
    → 上 4 层 = 项目根
    """
    return Path(__file__).parent.parent.parent.parent


def find_hardcoded_paths(root_dir):
    """
    扫描 devtoolkit 下所有文本文件，找出硬编码的绝对路径
    返回: [(file_path, line_number, old_path), ...]
    """
    findings = []
    patterns = [
        r'[A-Za-z]:\\[^\s\'"`#]{10,}',  # Windows 绝对路径
        r'/[A-Za-z]/[^\s\'"`#]{10,}',   # Unix 路径
    ]

    # 已知旧项目名模式的简单匹配
    known_bad_patterns = [
        'AI_Quality_Audit',
        'logging-study-platform-1',
        'logging-study-platform',
    ]

    for filepath in root_dir.rglob('*'):
        if filepath.is_dir():
            continue
        # 跳过二进制和缓存文件
        if filepath.suffix in ('.pyc', '.pyo', '.exe', '.dll', '.bin'):
            continue
        if '__pycache__' in str(filepath) or '.git' in str(filepath):
            continue
        if filepath.name in ('node_modules', 'venv'):
            continue

        try:
            with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
                for i, line in enumerate(f, 1):
                    for pattern in known_bad_patterns:
                        if pattern in line and not line.strip().startswith('#'):
                            findings.append((filepath, i, line.rstrip()))
                            break
        except Exception:
            pass

    return findings


def fix_all_paths(dry_run=False):
    """
    修复 devtoolkit 中所有已知的硬编码路径问题
    返回: (fixed_count, skipped_count)
    """
    project_root = get_project_root()
    devtoolkit_dir = project_root / 'devtoolkit'
    fixed = 0
    skipped = 0

    print(f'项目根目录: {project_root}')
    print(f'DevToolkit: {devtoolkit_dir}')
    print()

    # === 修复 1: cli.py 的 PROJECT_ROOT ===
    cli_py = devtoolkit_dir / 'src' / 'devtoolkit' / 'cli.py'
    if cli_py.exists():
        content = cli_py.read_text('utf-8')
        old = 'PROJECT_ROOT = Path(r"'
        if old in content:
            # 找到硬编码的 PROJECT_ROOT 行
            lines = content.split('\n')
            new_lines = []
            for line in lines:
                stripped = line.strip()
                if stripped.startswith('PROJECT_ROOT = Path(r"') and 'SCRIPT_DIR' not in stripped:
                    new_lines.append(f'PROJECT_ROOT = SCRIPT_DIR.parent.parent  # 自动推断: {project_root}')
                    if not dry_run:
                        fixed += 1
                else:
                    new_lines.append(line)
            if not dry_run:
                cli_py.write_text('\n'.join(new_lines), 'utf-8')
                print(f'  ✅ 修复: {cli_py.relative_to(project_root)} — PROJECT_ROOT 改为动态推断')
        else:
            print(f'  ℹ️  跳过: {cli_py.relative_to(project_root)} — 已是动态路径')
            skipped += 1

    # === 修复 2: .devtoolkit/config 的 SHARED_EVO_PATH ===
    config_file = project_root / '.devtoolkit' / 'config'
    if config_file.exists():
        content = config_file.read_text('utf-8')
        lines = content.split('\n')
        evo_lines = [l for l in lines if l.strip().startswith('SHARED_EVO_PATH=')]
        if len(evo_lines) > 1:
            if not dry_run:
                # 只保留最后一行有效值
                new_lines = []
                found_first = False
                for line in lines:
                    if line.strip().startswith('SHARED_EVO_PATH='):
                        if found_first:
                            continue  # 跳过重复行
                        found_first = True
                    new_lines.append(line)
                config_file.write_text('\n'.join(new_lines), 'utf-8')
                fixed += 1
                print(f'  ✅ 修复: .devtoolkit/config — 移除 {len(evo_lines) - 1} 条重复 SHARED_EVO_PATH')
            else:
                print(f'  📋 发现: .devtoolkit/config — {len(evo_lines)} 条重复 SHARED_EVO_PATH')
        else:
            skipped += 1
            print(f'  ℹ️  跳过: .devtoolkit/config — 配置正常')

    # === 修复 3: 文档中的旧路径 ===
    doc_files = [
        devtoolkit_dir / 'AGENTS.md',
        devtoolkit_dir / 'FIX_README.md',
        devtoolkit_dir / '快速参考卡.md',
        devtoolkit_dir / 'DevToolkit使用说明.md',
    ]
    old_names = ['AI_Quality_Audit', 'logging-study-platform-1']
    for doc_file in doc_files:
        if doc_file.exists():
            content = doc_file.read_text('utf-8', errors='replace')
            changed = False
            for old_name in old_names:
                if old_name in content:
                    content = content.replace(old_name, str(project_root.name))
                    changed = True
            if changed:
                if not dry_run:
                    doc_file.write_text(content, 'utf-8')
                    fixed += 1
                    print(f'  ✅ 修复: {doc_file.relative_to(project_root)} — 更新项目路径引用')
            else:
                skipped += 1

    print()
    print(f'总计: {fixed} 个修复, {skipped} 个跳过')
    return fixed, skipped


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='DevToolkit 路径自愈')
    parser.add_argument('--dry-run', action='store_true', help='只扫描不修改')
    args = parser.parse_args()

    if args.dry_run:
        print('=== 扫描模式（不修改） ===')
    else:
        print('=== 修复模式 ===')

    fix_all_paths(dry_run=args.dry_run)

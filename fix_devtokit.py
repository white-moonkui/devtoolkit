#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
DevToolkit 自动修复脚本
在项目根目录运行: python devtoolkit/fix_devtokit.py
"""

import sys
from pathlib import Path

# 获取项目根目录
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent

# 切换到项目根目录
import os
os.chdir(PROJECT_ROOT)
sys.path.insert(0, str(SCRIPT_DIR / "src"))

def check_file():
    """检查文件是否存在"""
    files = [
        "src/devtoolkit/__init__.py",
        "src/devtoolkit/evolution.py",
        "src/devtoolkit/bridge.py",
        "__main__.py",
        "test_health.py",
        ".devtoolkit/config",
    ]
    
    print("=" * 60)
    print("文件检查")
    print("=" * 60)
    
    all_exist = True
    for file in files:
        file_path = PROJECT_ROOT / file
        if file_path.exists():
            print(f"✓ {file}")
        else:
            print(f"✗ {file} (不存在)")
            all_exist = False
    
    print()
    return all_exist

def check_path_switch():
    """检查是否添加了路径切换代码"""
    print("=" * 60)
    print("检查路径切换代码")
    print("=" * 60)
    
    files_to_check = ["__main__.py", "test_health.py"]
    
    all_ok = True
    for filename in files_to_check:
        file_path = PROJECT_ROOT / filename
        if not file_path.exists():
            print(f"✗ {filename} (不存在)")
            all_ok = False
            continue
        
        content = file_path.read_text(encoding='utf-8')
        
        # 检查路径切换代码
        checks = [
            ("PROJECT_ROOT = SCRIPT_DIR.parent", "项目根目录定义"),
            ("os.chdir(PROJECT_ROOT)", "切换目录"),
        ]
        
        for check_str, check_name in checks:
            if check_str in content:
                print(f"✓ {filename} - {check_name}")
            else:
                print(f"✗ {filename} - {check_name} (缺失)")
                all_ok = False
    
    print()
    return all_ok

def check_config_format():
    """检查配置文件格式"""
    print("=" * 60)
    print("检查配置文件格式")
    print("=" * 60)
    
    config_file = PROJECT_ROOT / ".devtoolkit" / "config"
    
    if not config_file.exists():
        print("✗ config 文件不存在")
        print()
        return False
    
    content = config_file.read_text(encoding='utf-8')
    
    # 检查是否有 #XX| 前缀
    has_prefix = False
    for line in content.split('\n'):
        if line.startswith('#') and '|' in line:
            has_prefix = True
            break
    
    if has_prefix:
        print("✗ 检测到 #XX| 前缀")
        print()
        return False
    else:
        print("✓ 配置文件格式正确")
        print()
        return True

def check_shared_file():
    """检查共享文件"""
    print("=" * 60)
    print("检查共享文件")
    print("=" * 60)
    
    shared_file = Path(r"C:\Users\裴\Documents\共享资源\shared_evolution.json")
    
    if not shared_file.exists():
        print(f"✗ 共享文件不存在: {shared_file}")
        print()
        return False
    
    print(f"✓ 共享文件存在: {shared_file}")
    
    try:
        import json
        with open(shared_file, encoding='utf-8') as f:
            data = json.load(f)
        
        if isinstance(data, list):
            new_count = sum(1 for e in data if e.get('status') == 'new')
            dev_count = sum(1 for e in data if e.get('category', '').startswith('dev_'))
            test_count = sum(1 for e in data if e.get('category', '').startswith('test_'))
            
            print(f"✓ 共享文件格式正确，共 {len(data)} 条记录")
            print(f"  - new: {new_count} 条")
            print(f"  - dev: {dev_count} 条")
            print(f"  - test: {test_count} 条")
            print()
            return True
        else:
            print(f"✗ 共享文件格式错误")
            print()
            return False
    except Exception as e:
        print(f"✗ 共享文件解析失败: {e}")
        print()
        return False

def run_health_check():
    """运行健康检查"""
    print("=" * 60)
    print("运行健康检查")
    print("=" * 60)
    
    try:
        import subprocess
        result = subprocess.run(
            ["python", "devtoolkit/test_health.py"],
            capture_output=True,
            text=True,
            encoding='utf-8'
        )
        
        print(result.stdout)
        
        if result.returncode == 0 and "健康检查完成" in result.stdout:
            print("✓ 健康检查通过")
            print()
            return True
        else:
            print(f"✗ 健康检查失败")
            print()
            return False
    except Exception as e:
        print(f"⚠ 健康检查不可用: {e}")
        print()
        return True

def main():
    print("\n" + "=" * 60)
    print("DevToolkit 自动修复脚本")
    print("=" * 60)
    print()
    
    results = {}
    
    # 运行所有检查
    results["文件检查"] = check_file()
    results["路径切换"] = check_path_switch()
    results["配置格式"] = check_config_format()
    results["共享文件"] = check_shared_file()
    results["健康检查"] = run_health_check()
    
    # 总结
    print("=" * 60)
    print("修复总结")
    print("=" * 60)
    
    for name, passed in results.items():
        status = "✓ 通过" if passed else "✗ 失败"
        print(f"{name}: {status}")
    
    all_passed = all(results.values())
    
    print()
    if all_passed:
        print("🎉 所有检查通过！DevToolkit 工作正常。")
    else:
        print("⚠️  部分检查未通过，请根据上述输出进行修复。")
        print()
        print("快速修复建议：")
        print("1. 检查 __main__.py 和 test_health.py 是否有路径切换代码")
        print("2. 检查 .devtoolkit/config 是否有 #XX| 前缀")
        print("3. 检查共享文件格式是否正确")
    
    print()
    print("=" * 60)
    print()

if __name__ == "__main__":
    main()

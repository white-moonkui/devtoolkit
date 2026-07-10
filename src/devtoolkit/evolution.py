#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""DevToolkit Evolution - 错误进化系统
- 问题分类: dev_* (开发问题) / test_* (测试问题)
- 渐进式披露: 初次只显示摘要，详细按需加载
- 最小体积存储
"""
import os
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional

# 动态推断项目根目录: devtoolkit/src/devtoolkit/../../../ = 项目根
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
EVOLUTION_FILE = PROJECT_ROOT / ".devtoolkit" / "evolution.json"
COMPACT_FILE = PROJECT_ROOT / ".devtoolkit" / "evolution_compact.json"
SHARED_EVO = os.environ.get('DEV_TOOLKIT_EVO')


# ==================== 问题分类 ====================
class Category:
    """问题分类常量"""
    # 开发问题
    DEV_SYNTAX = "dev_syntax"        # 语法错误
    DEV_IMPORT = "dev_import"        # 导入错误
    DEV_RUNTIME = "dev_runtime"      # 运行时错误
    DEV_LOGIC = "dev_logic"          # 逻辑错误
    DEV_API = "dev_api"              # API调用错误
    DEV_CONFIG = "dev_config"         # 配置错误
    DEV_OTHER = "dev_other"          # 其他开发问题
    
    # 测试问题
    TEST_ASSERT = "test_assert"      # 断言失败
    TEST_IMPORT = "test_import"      # 测试导入错误
    TEST_FIXTURE = "test_fixture"     # Fixture错误
    TEST_MOCK = "test_mock"          # Mock错误
    TEST_TIMEOUT = "test_timeout"    # 超时
    TEST_FLAKY = "test_flaky"        # 虚假测试
    TEST_OTHER = "test_other"         # 其他测试问题
    
    # 分类列表
    ALL = [
        DEV_SYNTAX, DEV_IMPORT, DEV_RUNTIME, DEV_LOGIC, DEV_API, DEV_CONFIG, DEV_OTHER,
        TEST_ASSERT, TEST_IMPORT, TEST_FIXTURE, TEST_MOCK, TEST_TIMEOUT, TEST_FLAKY, TEST_OTHER
    ]
    
    @staticmethod
    def is_dev(cat: str) -> bool:
        return cat.startswith("dev_")
    
    @staticmethod
    def is_test(cat: str) -> bool:
        return cat.startswith("test_")


# ==================== 渐进式披露 ====================
class ProgressiveDisclosure:
    """渐进式披露 - 减少token消耗"""
    
    # 初次显示的字段 (最小集)
    SUMMARY_FIELDS = ['id', 'category', 'summary', 'frequency', 'status']
    
    # 详情字段 (按需加载)
    DETAIL_FIELDS = ['problem', 'solution', 'stack_trace', 'timestamp', 'project']
    
    @staticmethod
    def to_summary(error: Dict) -> Dict:
        """转换为摘要格式"""
        return {k: error.get(k) for k in ProgressiveDisclosure.SUMMARY_FIELDS if k in error}
    
    @staticmethod
    def to_full(error: Dict) -> Dict:
        """完整格式"""
        return error
    
    @staticmethod
    def filter_by_category(errors: List[Dict], category_prefix: str) -> List[Dict]:
        """按分类前缀过滤"""
        if not category_prefix:
            return errors
        return [e for e in errors if e.get('category', '').startswith(category_prefix)]


# ==================== 紧凑存储 ====================
class CompactError:
    """最小体积存储"""
    # 字段映射 (短名称)
    FIELDS = {
        'id': 'i', 'timestamp': 't', 'category': 'c', 'summary': 's',
        'problem': 'p', 'solution': 'l', 'project': 'j', 
        'frequency': 'f', 'status': 'r', 'stack_trace': 'st'
    }
    REVERSE = {v: k for k, v in FIELDS.items()}
    
    @staticmethod
    def to_compact(e: Dict) -> Dict:
        return {CompactError.FIELDS.get(k, k): v for k, v in e.items() if k in e and v}
    
    @staticmethod
    def from_compact(c: Dict) -> Dict:
        return {CompactError.REVERSE.get(k, k): v for k, v in c.items() if k in c}


# ==================== 核心函数 ====================
def load_errors(
    category: str = None,
    status: str = None,
    limit: int = 10,
    details: bool = False
) -> List[Dict]:
    """加载错误列表
    
    Args:
        category: 分类过滤 (dev_*/test_*/具体分类)
        status: 状态过滤 (new/in_progress/resolved)
        limit: 返回数量限制
        details: 是否返回详情 (默认False, 渐进式披露)
    """
    errors = []
    
    # 加载compact格式
    if COMPACT_FILE.exists():
        try:
            with open(COMPACT_FILE, 'r', encoding='utf-8') as f:
                for c in json.load(f):
                    errors.append(CompactError.from_compact(c))
        except: pass
    
    # 加载标准格式
    if EVOLUTION_FILE.exists():
        try:
            with open(EVOLUTION_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, list):
                    errors.extend(data)
                elif isinstance(data, dict):
                    errors.extend(data.get('errors', []))
        except: pass
    
    # 加载共享文件
    if SHARED_EVO:
        shared = Path(SHARED_EVO)
        if shared.exists():
            try:
                with open(shared, 'r', encoding='utf-8') as f:
                    for s in json.load(f):
                        if not any(e.get('id') == s.get('id') for e in errors):
                            errors.append(s)
            except: pass
    
    # 过滤
    if category:
        if category.endswith('_'):
            category = category[:-1]
        errors = [e for e in errors if e.get('category', '').startswith(category)]
    
    if status:
        errors = [e for e in errors if e.get('status') == status]
    
    # 按频率排序
    errors.sort(key=lambda x: x.get('frequency', 0), reverse=True)
    
    # 渐进式披露: 默认只返回摘要
    if not details:
        errors = [ProgressiveDisclosure.to_summary(e) for e in errors]
    
    return errors[:limit] if limit else errors


def save_errors(errors, compact=True):
    """保存错误"""
    PROJECT_ROOT.joinpath(".devtoolkit").mkdir(parents=True, exist_ok=True)
    if compact:
        with open(COMPACT_FILE, 'w', encoding='utf-8') as f:
            json.dump([CompactError.to_compact(e) for e in errors], f, ensure_ascii=False, indent=1)
    with open(EVOLUTION_FILE, 'w', encoding='utf-8') as f:
        json.dump(errors, f, ensure_ascii=False, indent=2)


def add_error(category, summary, problem, solution="", project=None, stack_trace=""):
    """添加错误"""
    errors = load_errors(details=True, limit=None) if EVOLUTION_FILE.exists() else []
    
    # 检查是否已存在
    for e in errors:
        if e.get('problem') == problem:
            e['frequency'] = e.get('frequency', 1) + 1
            e['last_seen'] = datetime.now().isoformat()
            save_errors(errors)
            print(f"[更新] 频率: {e['frequency']}")
            return
    
    # 新增
    errors.append({
        "id": f"e{datetime.now().strftime('%y%m%d%H%M')}{uuid.uuid4().hex[:4]}",
        "timestamp": datetime.now().isoformat(),
        "category": category,
        "summary": summary[:50] if summary else problem[:50],
        "problem": problem,
        "solution": solution,
        "project": project or PROJECT_ROOT.name,
        "frequency": 1,
        "status": "new",
        "stack_trace": stack_trace[:1000] if stack_trace else ""
    })
    save_errors(errors)
    print("[OK] 添加成功")


def show_errors(limit=10, category=None, dev_only=False, test_only=False):
    """显示错误列表 - 渐进式披露"""
    # 确定分类
    cat_filter = None
    if dev_only:
        cat_filter = "dev"
    elif test_only:
        cat_filter = "test"
    elif category:
        cat_filter = category
    
    errors = load_errors(category=cat_filter, limit=limit)
    
    if not errors:
        print("暂无错误")
        return
    
    # 分类统计
    dev_count = sum(1 for e in errors if Category.is_dev(e.get('category', '')))
    test_count = sum(1 for e in errors if Category.is_test(e.get('category', '')))
    
    print(f"\n错误记录 ({len(errors)}条, 开发:{dev_count} 测试:{test_count})")
    print("=" * 60)
    
    for i, e in enumerate(errors, 1):
        cat = e.get('category', '')
        prefix = "[开发]" if Category.is_dev(cat) else "[测试]"
        freq = e.get('frequency', 1)
        status = e.get('status', '')
        
        print(f"{i}. {prefix} [{cat}] {e.get('summary', '')[:40]}")
        print(f"   状态: {status} | 出现: {freq}次")
    
    if len(errors) >= limit:
        print(f"\n... 还有更多 (使用 --limit 查看更多)")


def show_detail(error_id: str):
    """显示错误详情 - 按需加载"""
    errors = load_errors(details=True, limit=None)
    
    for e in errors:
        if e.get('id') == error_id:
            print(f"\n错误详情:")
            print(f"  ID: {e.get('id')}")
            print(f"  分类: {e.get('category')}")
            print(f"  项目: {e.get('project')}")
            print(f"  时间: {e.get('timestamp')}")
            print(f"  频率: {e.get('frequency', 1)}次")
            print(f"  状态: {e.get('status')}")
            print(f"\n问题:")
            print(f"  {e.get('problem', '')[:200]}")
            print(f"\n解决方案:")
            print(f"  {e.get('solution', '(待解决)')[:200]}")
            if e.get('stack_trace'):
                print(f"\n堆栈:")
                print(f"  {e.get('stack_trace')[:500]}")
            return
    
    print("未找到错误")


def search_errors(keyword):
    """搜索错误"""
    errors = load_errors(details=True, limit=None)
    results = [e for e in errors if keyword.lower() in 
               (e.get('problem', '') + e.get('summary', '') + e.get('solution', '')).lower()]
    
    print(f"搜索 '{keyword}': {len(results)}条")
    for e in results[:10]:
        print(f"  [{e.get('category')}] {e.get('summary', '')[:50]}")


def require_review():
    """强制复习 - 渐进式披露"""
    errors = load_errors(status="new", limit=20)
    
    if not errors:
        print("[OK] 没有需要复习的错误!")
        return
    
    # 分类显示
    dev_errors = [e for e in errors if Category.is_dev(e.get('category', ''))]
    test_errors = [e for e in errors if Category.is_test(e.get('category', ''))]
    
    print(f"\n需要复习 ({len(errors)}条):")
    print("=" * 50)
    
    if dev_errors:
        print(f"\n开发问题 ({len(dev_errors)}条):")
        for e in dev_errors[:10]:
            print(f"  [{e.get('category')}] {e.get('summary', '')[:45]}")
    
    if test_errors:
        print(f"\n测试问题 ({len(test_errors)}条):")
        for e in test_errors[:10]:
            print(f"  [{e.get('category')}] {e.get('summary', '')[:45]}")
    
    print("\n使用 --detail <id> 查看详情")


def compact_errors():
    """压缩错误清单"""
    errors = load_errors(details=True, limit=None)
    save_errors(errors, compact=True)
    print(f"[OK] 压缩完成: {len(errors)}条")


def get_stats() -> Dict:
    """获取统计信息"""
    errors = load_errors(details=True, limit=None) if EVOLUTION_FILE.exists() else []
    
    dev_errors = [e for e in errors if Category.is_dev(e.get('category', ''))]
    test_errors = [e for e in errors if Category.is_test(e.get('category', ''))]
    
    return {
        "total": len(errors),
        "dev": len(dev_errors),
        "test": len(test_errors),
        "new": sum(1 for e in errors if e.get('status') == 'new'),
        "resolved": sum(1 for e in errors if e.get('status') in ['resolved', 'verified_fixed'])
    }


# CLI入口
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="DevToolkit Evolution")
    parser.add_argument("--show", action="store_true", help="显示错误")
    parser.add_argument("--add", nargs=4, metavar=("CATEGORY", "SUMMARY", "PROBLEM", "SOLUTION"), help="添加错误")
    parser.add_argument("--search", help="搜索")
    parser.add_argument("--review", action="store_true", help="强制复习")
    parser.add_argument("--compact", action="store_true", help="压缩")
    parser.add_argument("--limit", type=int, default=10, help="显示数量")
    parser.add_argument("--dev", action="store_true", help="只显示开发问题")
    parser.add_argument("--test", action="store_true", help="只显示测试问题")
    parser.add_argument("--detail", help="查看详情")
    args = parser.parse_args()
    
    if args.show:
        show_errors(args.limit, dev_only=args.dev, test_only=args.test)
    elif args.add:
        add_error(*args.add)
    elif args.search:
        search_errors(args.search)
    elif args.review:
        require_review()
    elif args.compact:
        compact_errors()
    elif args.detail:
        show_detail(args.detail)
    else:
        stats = get_stats()
        print(f"统计: 共{stats['total']}条 (开发:{stats['dev']} 测试:{stats['test']})")

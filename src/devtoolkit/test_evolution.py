from devtoolkit.evolution import (
    PROJECT_ROOT,
    EVOLUTION_FILE,
    COMPACT_FILE,
    SHARED_EVO,
    CompactError,
    Category,
    load_errors as _load_errors,
    save_errors as _save_errors
)
"""测试Evolution集成 - Test Evolution
与devtoolkit统一问题清单格式兼容

导入自 evolution.py:
- PROJECT_ROOT, EVOLUTION_FILE, COMPACT_FILE, SHARED_EVO
- CompactError, Category
- _load_evolution_errors, _save_evolution_errors
"""
import os
import json
import uuid
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

# 导入统一配置
from devtoolkit.evolution import (
    PROJECT_ROOT,
    EVOLUTION_FILE,
    COMPACT_FILE,
    SHARED_EVO,
    CompactError,
    Category,
    _load_evolution_errors as _load_errors,
    _save_evolution_errors as _save_errors
)


class TestEvolution:
    """测试问题自动记录 - 统一格式"""
    
    def __init__(self, project_root: Optional[str] = None):
        self.project_root = Path(project_root) if project_root else PROJECT_ROOT
    
    def record_failure(
        self,
        test_name: str,
        error_message: str,
        error_type: str = "failure",
        stack_trace: str = "",
        solution: str = ""
    ) -> Dict[str, Any]:
        """记录测试失败 - 写入统一问题清单
        
        Args:
            test_name: 测试名称
            error_message: 错误信息
            error_type: 错误类型 (assert/import/fixture/mock/timeout/flaky/other)
            stack_trace: 堆栈跟踪
            solution: 解决方案
        
        Returns:
            记录结果 {"status": "recorded"|"updated", "error": error_dict}
        """
        errors = _load_errors()
        
        # 规范化错误类型
        category = f"test_{error_type}" if not error_type.startswith("test_") else error_type
        
        # 检查是否已存在相同问题
        for existing in errors:
            if existing.get('problem') == error_message and existing.get('category') == category:
                existing['frequency'] = existing.get('frequency', 1) + 1
                existing['timestamp'] = datetime.now().isoformat()
                _save_errors(errors)
                return {"status": "updated", "error": existing}
        
        # 添加新错误 (统一格式)
        new_error = {
            "id": f"e{datetime.now().strftime('%y%m%d%H%M')}{uuid.uuid4().hex[:4]}",
            "timestamp": datetime.now().isoformat(),
            "category": category,
            "summary": f"[测试] {test_name}: {error_message[:30]}",
            "problem": error_message,
            "solution": solution,
            "project": self.project_root.name,
            "frequency": 1,
            "status": "new",
            "test_name": test_name,
            "stack_trace": stack_trace[:500] if stack_trace else ""
        }
        
        errors.append(new_error)
        _save_errors(errors)
        
        # 同步到共享文件
        self._sync_to_shared(new_error)
        
        return {"status": "recorded", "error": new_error}
    
    def _sync_to_shared(self, error: Dict):
        """同步到共享问题清单"""
        if not SHARED_EVO:
            return
        shared_path = Path(SHARED_EVO)
        shared_errors = []
        if shared_path.exists():
            try:
                with open(shared_path, 'r', encoding='utf-8') as f:
                    shared_errors = json.load(f)
            except:
                shared_errors = []
        
        # 检查是否已存在
        if not any(e.get('problem') == error.get('problem') for e in shared_errors):
            shared_errors.append(error)
            try:
                with open(shared_path, 'w', encoding='utf-8') as f:
                    json.dump(shared_errors, f, ensure_ascii=False, indent=2)
            except:
                pass
    
    def record_success(self, test_name: str):
        """记录测试成功 - 标记为已修复"""
        errors = _load_errors()
        for e in errors:
            if e.get('test_name') == test_name and e.get('status') == 'new':
                e['status'] = 'verified_fixed'
                e['resolved_at'] = datetime.now().isoformat()
        _save_errors(errors)
    
    def verify_fix(self, test_name: str) -> Dict[str, Any]:
        """验证修复
        
        Args:
            test_name: 测试名称
        
        Returns:
            验证结果 {"verified": True|False, "error": error_dict|"未找到相关错误记录"}
        """
        errors = _load_errors()
        for error in errors:
            if error.get('test_name') == test_name and error.get('status') in ['new', 'in_progress']:
                error['status'] = 'verified_fixed'
                error['solution_verified'] = datetime.now().isoformat()
                _save_errors(errors)
                return {"verified": True, "error": error}
        return {"verified": False, "message": "未找到相关错误记录"}
    
    def get_test_errors(self, status: str = "all") -> List[Dict[str, Any]]:
        """获取测试错误
        
        Args:
            status: 过滤状态 (all/active/fixed)
        
        Returns:
            错误列表
        """
        errors = _load_errors()
        test_errors = [e for e in errors if Category.is_test(e.get('category', ''))]
        
        if status == "active":
            test_errors = [e for e in test_errors if e.get('status') in ['new', 'in_progress']]
        elif status == "fixed":
            test_errors = [e for e in test_errors if e.get('status') in ['verified_fixed', 'resolved']]
        
        return test_errors
    
    def require_review(self) -> List[Dict[str, Any]]:
        """强制复习未修复的测试错误
        
        Returns:
            需要复习的错误列表 (按频率排序, 最多10条)
        """
        errors = self.get_test_errors("active")
        if not errors:
            return []
        errors.sort(key=lambda x: x.get('frequency', 0), reverse=True)
        return errors[:10]
    
    def merge_to_shared(self, shared_file: str) -> Dict[str, Any]:
        """合并到共享错误库
        
        Args:
            shared_file: 共享文件路径
        
        Returns:
            合并结果 {"merged": count, "total": count} 或 {"error": message}
        """
        if not os.path.exists(shared_file):
            return {"error": "共享文件不存在"}
        
        try:
            with open(shared_file, 'r', encoding='utf-8') as f:
                shared_data = json.load(f)
        except:
            shared_data = []
        
        local_errors = self.get_test_errors("active")
        merged = 0
        
        for local_error in local_errors:
            exists = any(e.get('problem') == local_error.get('problem') for e in shared_data)
            if not exists:
                shared_data.append(local_error)
                merged += 1
        
        with open(shared_file, 'w', encoding='utf-8') as f:
            json.dump(shared_data, f, ensure_ascii=False, indent=2)
        
        return {"merged": merged, "total": len(shared_data)}
    
    def analyze_patterns(self) -> Dict[str, Any]:
        """分析错误模式
        
        Returns:
            分析结果 {
                "total_active": count,
                "by_type": {category: count},
                "most_common": [{test, message, count}]
            }
        """
        errors = self.get_test_errors("active")
        if not errors:
            return {"message": "没有活动错误"}
        
        by_type = {}
        for error in errors:
            cat = error.get('category', 'unknown')
            if cat not in by_type:
                by_type[cat] = []
            by_type[cat].append(error)
        
        most_common = sorted(errors, key=lambda x: x.get('frequency', 0), reverse=True)[:5]
        
        return {
            "total_active": len(errors),
            "by_type": {k: len(v) for k, v in by_type.items()},
            "most_common": [
                {
                    "test": e.get('test_name'),
                    "message": e.get('problem', '')[:50],
                    "count": e.get('frequency', 0)
                }
                for e in most_common
            ]
        }
    
    def get_summary(self) -> Dict[str, Any]:
        """获取测试错误摘要
        
        Returns:
            摘要信息
        """
        errors = self.get_test_errors("all")
        active = self.get_test_errors("active")
        fixed = self.get_test_errors("fixed")
        
        return {
            "total": len(errors),
            "active": len(active),
            "fixed": len(fixed),
            "categories": list(set(e.get('category', '') for e in errors))
        }


def test_evolve(
    record: Optional[str] = None,
    verify: Optional[str] = None,
    review: bool = False,
    merge: Optional[str] = None,
    analyze: bool = False,
    summary: bool = False
):
    """CLI测试Evolution命令
    
    Args:
        record: 记录失败: "test_name|error_message|type"
        verify: 验证修复: "test_name"
        review: 强制复习
        merge: 合并到共享库: "file_path"
        analyze: 分析错误模式
        summary: 显示摘要
    """
    evolution = TestEvolution()
    
    if record:
        parts = record.split("|")
        if len(parts) >= 2:
            result = evolution.record_failure(
                test_name=parts[0].strip(),
                error_message=parts[1].strip(),
                error_type=parts[2].strip() if len(parts) > 2 else "failure"
            )
            print(f"[OK] 已记录: {result['status']}")
        else:
            print("格式: --record 'test_name|error_message|type'")
    
    elif verify:
        result = evolution.verify_fix(verify)
        if result["verified"]:
            print(f"[OK] 已验证修复: {verify}")
        else:
            print("[!] 未找到错误记录")
    
    elif review:
        errors = evolution.require_review()
        if not errors:
            print("[OK] 没有需要复习的错误!")
        else:
            print(f"[!] 需要复习的测试错误 ({len(errors)}条):")
            for e in errors:
                print(f"   [{e.get('frequency', 1)}次] {e.get('test_name')}")
                print(f"        {e.get('problem', '')[:60]}")
    
    elif merge:
        result = evolution.merge_to_shared(merge)
        if "error" in result:
            print(f"错误: {result['error']}")
        else:
            print(f"[OK] 合并完成: {result['merged']} 个新错误, 共 {result['total']} 个")
    
    elif analyze:
        result = evolution.analyze_patterns()
        print("错误模式分析:")
        print(f"   活动错误: {result.get('total_active', 0)}")
        print(f"   按类型: {result.get('by_type', {})}")
        if result.get('most_common'):
            print(f"   最常见:")
            for e in result['most_common']:
                print(f"      [{e['count']}次] {e['test']}")
    
    elif summary:
        result = evolution.get_summary()
        print("测试错误摘要:")
        print(f"   总数: {result.get('total', 0)}")
        print(f"   活动: {result.get('active', 0)}")
        print(f"   已修复: {result.get('fixed', 0)}")
        print(f"   分类: {result.get('categories', [])}")
    
    else:
        print("用法:")
        print("  --record 'test_name|error|type'  记录失败")
        print("  --verify test_name              验证修复")
        print("  --review                        强制复习")
        print("  --merge <file>                 合并到共享库")
        print("  --analyze                      分析错误模式")
        print("  --summary                      显示摘要")

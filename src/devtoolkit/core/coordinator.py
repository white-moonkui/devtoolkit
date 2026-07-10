# -*- coding: utf-8 -*-
"""DevToolkit Coordinator — 多 Agent 协调器
从 Claude Code Coordinator Mode + Batch Work 移植
"""
import os
import json
import subprocess
import uuid
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional

# 动态推断项目根目录: devtoolkit/src/devtoolkit/core/../../../../ = 项目根
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent.parent
COORD_DIR = PROJECT_ROOT / ".devtoolkit" / "coordinator"


class Coordinator:
    """多 Agent 协调器"""

    def __init__(self, project_root: Optional[Path] = None):
        self.project_root = project_root or PROJECT_ROOT
        self.coord_dir = self.project_root / ".devtoolkit" / "coordinator"
        self.coord_dir.mkdir(parents=True, exist_ok=True)

    def _gen_id(self) -> str:
        return f"c{datetime.now().strftime('%y%m%d%H%M')}{uuid.uuid4().hex[:4]}"

    def decompose(self, goal: str, subtasks: List[str]) -> Dict[str, Any]:
        """将大型任务分解为独立单元

        Args:
            goal: 总体目标
            subtasks: 子任务列表

        Returns:
            任务计划
        """
        plan_id = self._gen_id()
        plan = {
            "id": plan_id,
            "goal": goal,
            "created": datetime.now().isoformat(),
            "status": "planned",
            "phases": [
                {"name": "research", "status": "pending", "description": "并行研究"},
                {"name": "synthesize", "status": "pending", "description": "协调器综合"},
                {"name": "implement", "status": "pending", "description": "并行实现"},
                {"name": "verify", "status": "pending", "description": "协调器验证"},
            ],
            "subtasks": [
                {
                    "id": f"{plan_id}-st-{i}",
                    "description": st,
                    "status": "pending",
                    "isolation": True,
                    "result": None,
                }
                for i, st in enumerate(subtasks)
            ],
            "results": [],
        }

        plan_file = self.coord_dir / f"{plan_id}.json"
        with open(plan_file, 'w', encoding='utf-8') as f:
            json.dump(plan, f, ensure_ascii=False, indent=2)

        return plan

    def execute_batch(self, files: List[str], task_description: str) -> Dict[str, Any]:
        """批量处理多个文件

        Args:
            files: 文件路径列表
            task_description: 任务描述

        Returns:
            执行结果
        """
        batch_id = self._gen_id()
        results = []

        for f in files:
            file_path = self.project_root / f
            if not file_path.exists():
                results.append({"file": f, "status": "error", "message": "文件不存在"})
                continue

            results.append({
                "file": f,
                "status": "pending",
                "task": task_description,
            })

        batch = {
            "id": batch_id,
            "type": "batch",
            "task": task_description,
            "created": datetime.now().isoformat(),
            "status": "planned",
            "files": results,
        }

        batch_file = self.coord_dir / f"batch_{batch_id}.json"
        with open(batch_file, 'w', encoding='utf-8') as f:
            json.dump(batch, f, ensure_ascii=False, indent=2)

        return batch

    def list_plans(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """列出所有计划"""
        plans = []
        for plan_file in self.coord_dir.glob("*.json"):
            try:
                with open(plan_file, 'r', encoding='utf-8') as f:
                    plan = json.load(f)
                if status and plan.get("status") != status:
                    continue
                plans.append(plan)
            except:
                pass
        plans.sort(key=lambda x: x.get("created", ""), reverse=True)
        return plans

    def get_plan(self, plan_id: str) -> Optional[Dict[str, Any]]:
        """获取计划详情"""
        for plan_file in self.coord_dir.glob(f"{plan_id}*.json"):
            try:
                with open(plan_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                pass
        return None

    def update_plan_status(self, plan_id: str, status: str) -> bool:
        """更新计划状态"""
        for plan_file in self.coord_dir.glob(f"{plan_id}*.json"):
            try:
                with open(plan_file, 'r', encoding='utf-8') as f:
                    plan = json.load(f)
                plan["status"] = status
                with open(plan_file, 'w', encoding='utf-8') as f:
                    json.dump(plan, f, ensure_ascii=False, indent=2)
                return True
            except:
                pass
        return False

    def synthesize(self, plan_id: str) -> Dict[str, Any]:
        """综合子任务结果 (协调器阶段)"""
        plan = self.get_plan(plan_id)
        if not plan:
            return {"error": "计划不存在"}

        completed = [st for st in plan.get("subtasks", []) if st.get("status") == "completed"]
        pending = [st for st in plan.get("subtasks", []) if st.get("status") != "completed"]

        return {
            "plan_id": plan_id,
            "goal": plan.get("goal", ""),
            "completed": len(completed),
            "total": len(plan.get("subtasks", [])),
            "pending": len(pending),
            "results": [st.get("result") for st in completed if st.get("result")],
        }


# ==================== CLI 函数 ====================

def coord_decompose(goal: str, subtasks: Optional[str] = None):
    """CLI: 分解任务"""
    coord = Coordinator()
    task_list = [s.strip() for s in subtasks.split(",")] if subtasks else []
    plan = coord.decompose(goal, task_list)
    print(f"[OK] 任务已分解: {plan['id']}")
    print(f"  目标: {plan['goal']}")
    print(f"  子任务: {len(plan['subtasks'])}")
    for st in plan['subtasks']:
        print(f"    - [{st['id']}] {st['description']}")


def coord_batch(files: str, task: str):
    """CLI: 批量处理"""
    coord = Coordinator()
    file_list = [f.strip() for f in files.split(",")]
    batch = coord.execute_batch(file_list, task)
    print(f"[OK] 批量任务已创建: {batch['id']}")
    print(f"  任务: {batch['task']}")
    print(f"  文件: {len(batch['files'])}")


def coord_list(status: Optional[str] = None):
    """CLI: 列出计划"""
    coord = Coordinator()
    plans = coord.list_plans(status)
    if not plans:
        print("[INFO] 没有计划")
        return
    print(f"计划列表 ({len(plans)} 个):")
    for p in plans:
        print(f"  [{p.get('status', '?')}] {p.get('id', '?')} - {p.get('goal', p.get('task', '?'))} ({p.get('created', '?')})")


def coord_status(plan_id: str):
    """CLI: 查看计划状态"""
    coord = Coordinator()
    plan = coord.get_plan(plan_id)
    if not plan:
        print(f"[ERROR] 计划不存在: {plan_id}")
        return
    print(f"计划: {plan['id']}")
    print(f"  目标: {plan.get('goal', plan.get('task', '?'))}")
    print(f"  状态: {plan.get('status', '?')}")
    if "subtasks" in plan:
        for st in plan["subtasks"]:
            icon = {"completed": "[x]", "pending": "[ ]"}.get(st.get("status", ""), "[?]")
            print(f"  {icon} {st['id']}: {st['description']}")

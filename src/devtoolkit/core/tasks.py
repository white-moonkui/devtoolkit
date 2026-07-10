# -*- coding: utf-8 -*-
"""DevToolkit Task Manager — 任务管理系统
从 Claude Code TodoV2 移植
"""
import os
import json
import uuid
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional

# 动态推断项目根目录: devtoolkit/src/devtoolkit/core/../../../../ = 项目根
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent.parent
TASK_DIR = PROJECT_ROOT / ".devtoolkit" / "tasks"
TASK_FILE = TASK_DIR / "TASKS.md"


class TaskManager:
    """任务管理系统"""

    def __init__(self, project_root: Optional[Path] = None):
        self.project_root = project_root or PROJECT_ROOT
        self.task_dir = self.project_root / ".devtoolkit" / "tasks"
        self.task_file = self.task_dir / "TASKS.md"
        self.task_dir.mkdir(parents=True, exist_ok=True)
        (self.task_dir / "completed").mkdir(exist_ok=True)
        self._load_tasks()

    def _load_tasks(self):
        """加载任务列表"""
        data_file = self.task_dir / "tasks.json"
        if data_file.exists():
            try:
                with open(data_file, 'r', encoding='utf-8') as f:
                    self.tasks = json.load(f)
            except:
                self.tasks = []
        else:
            self.tasks = []

    def _save_tasks(self):
        """保存任务列表"""
        data_file = self.task_dir / "tasks.json"
        with open(data_file, 'w', encoding='utf-8') as f:
            json.dump(self.tasks, f, ensure_ascii=False, indent=2)
        self._update_markdown()

    def _gen_id(self) -> str:
        num = len(self.tasks) + 1
        return f"t-{num:03d}"

    def _update_markdown(self):
        """更新 TASKS.md"""
        lines = ["# 任务列表", ""]

        # 进行中
        in_progress = [t for t in self.tasks if t["status"] == "in_progress"]
        if in_progress:
            lines.append("## 进行中")
            for t in in_progress:
                lines.append(f"- [>] {t['id']}: {t['subject']}")
            lines.append("")

        # 待执行
        pending = [t for t in self.tasks if t["status"] == "pending"]
        if pending:
            lines.append("## 待执行")
            for t in pending:
                blocked = f" (blockedBy: {', '.join(t.get('blockedBy', []))})" if t.get("blockedBy") else ""
                lines.append(f"- [ ] {t['id']}: {t['subject']}{blocked}")
            lines.append("")

        # 已阻塞
        blocked = [t for t in self.tasks if t["status"] == "blocked"]
        if blocked:
            lines.append("## 已阻塞")
            for t in blocked:
                reason = f" — {t.get('blockReason', '')}" if t.get("blockReason") else ""
                lines.append(f"- [!] {t['id']}: {t['subject']}{reason}")
            lines.append("")

        # 已完成
        completed = [t for t in self.tasks if t["status"] == "completed"]
        if completed:
            lines.append("## 已完成")
            for t in completed[-10:]:  # 最近10个
                lines.append(f"- [x] {t['id']}: {t['subject']}")
            lines.append("")

        self.task_file.write_text("\n".join(lines), encoding='utf-8')

    # ==================== 核心操作 ====================

    def create(self, subject: str, details: str = "",
               priority: str = "medium",
               blocks: Optional[List[str]] = None,
               blockedBy: Optional[List[str]] = None) -> Dict[str, Any]:
        """创建任务"""
        task_id = self._gen_id()
        task = {
            "id": task_id,
            "subject": subject,
            "details": details,
            "status": "pending",
            "priority": priority,
            "blocks": blocks or [],
            "blockedBy": blockedBy or [],
            "created": datetime.now().isoformat(),
            "updated": datetime.now().isoformat(),
            "completed": None,
            "blockReason": "",
        }
        self.tasks.append(task)
        self._save_tasks()
        return task

    def start(self, task_id: str) -> Optional[Dict[str, Any]]:
        """开始任务"""
        # 检查依赖
        for t in self.tasks:
            if t["id"] == task_id:
                # 检查前置任务
                for dep_id in t.get("blockedBy", []):
                    dep = self._find_task(dep_id)
                    if dep and dep["status"] != "completed":
                        return {"error": f"前置任务 {dep_id} 未完成"}

                # 停止其他进行中的任务
                for other in self.tasks:
                    if other["id"] != task_id and other["status"] == "in_progress":
                        other["status"] = "pending"

                t["status"] = "in_progress"
                t["updated"] = datetime.now().isoformat()
                self._save_tasks()
                return t
        return None

    def complete(self, task_id: str) -> Optional[Dict[str, Any]]:
        """完成任务"""
        for t in self.tasks:
            if t["id"] == task_id:
                t["status"] = "completed"
                t["completed"] = datetime.now().isoformat()
                t["updated"] = datetime.now().isoformat()
                self._save_tasks()

                # 自动解锁被阻塞的任务
                unlocked = []
                for other in self.tasks:
                    if task_id in other.get("blockedBy", []) and other["status"] == "blocked":
                        other["blockedBy"] = [b for b in other["blockedBy"] if b != task_id]
                        if not other["blockedBy"]:
                            other["status"] = "pending"
                            other["blockReason"] = ""
                            unlocked.append(other["id"])

                result = {"task": t}
                if unlocked:
                    result["unlocked"] = unlocked
                return result
        return None

    def block(self, task_id: str, reason: str) -> Optional[Dict[str, Any]]:
        """阻塞任务"""
        for t in self.tasks:
            if t["id"] == task_id:
                t["status"] = "blocked"
                t["blockReason"] = reason
                t["updated"] = datetime.now().isoformat()
                self._save_tasks()
                return t
        return None

    def list(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """列出任务"""
        if status:
            return [t for t in self.tasks if t["status"] == status]
        return self.tasks

    def get(self, task_id: str) -> Optional[Dict[str, Any]]:
        """获取任务详情"""
        return self._find_task(task_id)

    def report(self) -> Dict[str, Any]:
        """生成状态报告"""
        by_status = {}
        by_priority = {}
        for t in self.tasks:
            s = t["status"]
            p = t.get("priority", "medium")
            by_status[s] = by_status.get(s, 0) + 1
            by_priority[p] = by_priority.get(p, 0) + 1

        return {
            "total": len(self.tasks),
            "by_status": by_status,
            "by_priority": by_priority,
            "in_progress": [t for t in self.tasks if t["status"] == "in_progress"],
            "blocked": [t for t in self.tasks if t["status"] == "blocked"],
        }

    def _find_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        for t in self.tasks:
            if t["id"] == task_id:
                return t
        return None


# ==================== CLI 函数 ====================

def task_create(subject: str, details: str = "", priority: str = "medium",
                blocks: Optional[str] = None, blocked_by: Optional[str] = None):
    """CLI: 创建任务"""
    tm = TaskManager()
    block_list = [b.strip() for b in blocks.split(",")] if blocks else []
    blocked_by_list = [b.strip() for b in blocked_by.split(",")] if blocked_by else []
    task = tm.create(subject, details, priority, block_list, blocked_by_list)
    print(f"[OK] 任务已创建: {task['id']}")
    print(f"  主题: {task['subject']}")
    print(f"  优先级: {task['priority']}")


def task_list(status: Optional[str] = None):
    """CLI: 列出任务"""
    tm = TaskManager()
    tasks = tm.list(status)
    if not tasks:
        print("[INFO] 没有任务")
        return
    print(f"任务列表 ({len(tasks)} 个):")
    for t in tasks:
        icons = {"pending": "[ ]", "in_progress": "[>]", "completed": "[x]", "blocked": "[!]"}
        icon = icons.get(t["status"], "[?]")
        blocked = ""
        if t.get("blockedBy"):
            blocked = f" (blockedBy: {', '.join(t['blockedBy'])})"
        if t.get("blockReason"):
            blocked = f" — {t['blockReason']}"
        print(f"  {icon} {t['id']}: {t['subject']}{blocked}")


def task_start(task_id: str):
    """CLI: 开始任务"""
    tm = TaskManager()
    result = tm.start(task_id)
    if result and "error" not in result:
        print(f"[OK] 已开始: {task_id}")
    elif result:
        print(f"[ERROR] {result['error']}")
    else:
        print(f"[ERROR] 任务不存在: {task_id}")


def task_complete(task_id: str):
    """CLI: 完成任务"""
    tm = TaskManager()
    result = tm.complete(task_id)
    if result:
        print(f"[OK] 已完成: {task_id}")
        if result.get("unlocked"):
            print(f"  自动解锁: {', '.join(result['unlocked'])}")
    else:
        print(f"[ERROR] 任务不存在: {task_id}")


def task_block(task_id: str, reason: str):
    """CLI: 阻塞任务"""
    tm = TaskManager()
    result = tm.block(task_id, reason)
    if result:
        print(f"[OK] 已阻塞: {task_id}")
    else:
        print(f"[ERROR] 任务不存在: {task_id}")


def task_report():
    """CLI: 状态报告"""
    tm = TaskManager()
    report = tm.report()
    print("任务报告:")
    print(f"  总计: {report['total']}")
    print(f"  按状态: {report['by_status']}")
    print(f"  按优先级: {report['by_priority']}")
    if report["in_progress"]:
        print(f"  进行中:")
        for t in report["in_progress"]:
            print(f"    - {t['id']}: {t['subject']}")
    if report["blocked"]:
        print(f"  已阻塞:")
        for t in report["blocked"]:
            print(f"    - {t['id']}: {t['subject']} — {t.get('blockReason', '')}")

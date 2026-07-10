# -*- coding: utf-8 -*-
"""DevToolkit Memory Recall — AI 驱动记忆召回
从 Claude Code findRelevantMemories 移植
"""
import os
import re
from pathlib import Path
from typing import Dict, Any, List, Optional

from .memdir import MemorySystem

# 动态推断项目根目录: devtoolkit/src/devtoolkit/memory/../../../../ = 项目根
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent.parent


class MemoryRecall:
    """记忆召回系统"""

    def __init__(self, project_root: Optional[Path] = None):
        self.project_root = project_root or PROJECT_ROOT
        self.memory_system = MemorySystem(project_root)

    def scan_memories(self) -> List[Dict[str, Any]]:
        """扫描所有活跃记忆"""
        return self.memory_system.list(status="active", limit=200)

    def build_manifest(self) -> List[Dict[str, Any]]:
        """构建记忆清单 (用于 AI 选择)"""
        memories = self.scan_memories()
        manifest = []
        for mem in memories:
            manifest.append({
                "id": mem.get("id", ""),
                "type": mem.get("type", ""),
                "title": mem.get("title", ""),
                "tags": mem.get("tags", []),
                "date": mem.get("date", ""),
                "summary": mem.get("content", "")[:200],
            })
        return manifest

    def select_relevant(self, context_files: Optional[List[str]] = None,
                        query: Optional[str] = None) -> List[Dict[str, Any]]:
        """根据上下文选择相关记忆

        Args:
            context_files: 当前工作的文件列表
            query: 当前任务描述

        Returns:
            相关记忆列表
        """
        memories = self.scan_memories()
        if not memories:
            return []

        # 构建上下文文本
        context_text = ""
        if context_files:
            context_text += " ".join(context_files)
        if query:
            context_text += " " + query

        context_lower = context_text.lower()

        # 评分系统
        scored = []
        for mem in memories:
            score = 0

            # 1. 标签匹配
            mem_tags = [t.lower() for t in mem.get("tags", [])]
            for word in context_lower.split():
                if word in mem_tags:
                    score += 10

            # 2. 标题匹配
            title_lower = mem.get("title", "").lower()
            if title_lower and title_lower in context_lower:
                score += 20
            for word in context_lower.split():
                if word in title_lower:
                    score += 5

            # 3. 内容匹配
            content_lower = mem.get("content", "").lower()
            for word in context_lower.split():
                if len(word) > 2 and word in content_lower:
                    score += 3

            # 4. 新鲜度加分 (7天内)
            date_str = mem.get("date", "")
            if date_str:
                try:
                    from datetime import datetime
                    mem_date = datetime.strptime(date_str, "%Y-%m-%d")
                    days_old = (datetime.now() - mem_date).days
                    if days_old < 7:
                        score += 15
                    elif days_old < 30:
                        score += 5
                except:
                    pass

            # 5. 类型权重
            type_weights = {"decision": 3, "lesson": 5, "context": 2, "preference": 1, "feedback": 2}
            score += type_weights.get(mem.get("type", ""), 0)

            if score > 0:
                scored.append((score, mem))

        # 按分数排序，返回 top 10
        scored.sort(key=lambda x: x[0], reverse=True)
        return [mem for score, mem in scored[:10]]

    def inject_prompt(self, memories: List[Dict[str, Any]]) -> str:
        """将记忆注入系统提示

        Returns:
            格式化的记忆提示文本
        """
        if not memories:
            return ""

        lines = [
            "## 项目记忆",
            "以下是与当前任务相关的项目记忆，请参考:",
            "",
        ]

        for mem in memories:
            mem_type = mem.get("type", "unknown")
            title = mem.get("title", "")
            content = mem.get("content", "")
            date = mem.get("date", "")

            type_labels = {
                "decision": "决策",
                "lesson": "教训",
                "context": "上下文",
                "preference": "偏好",
                "feedback": "反馈",
            }
            label = type_labels.get(mem_type, mem_type)

            lines.append(f"### [{label}] {title} ({date})")
            lines.append(content[:500])
            lines.append("")

        return "\n".join(lines)

    def recall_for_files(self, files: List[str]) -> Dict[str, Any]:
        """为指定文件召回记忆

        Args:
            files: 文件路径列表

        Returns:
            { "memories": [...], "prompt": "..." }
        """
        relevant = self.select_relevant(context_files=files)
        prompt = self.inject_prompt(relevant)
        return {
            "memories": relevant,
            "count": len(relevant),
            "prompt": prompt,
        }

    def recall_for_task(self, task_description: str) -> Dict[str, Any]:
        """为任务描述召回记忆

        Args:
            task_description: 任务描述

        Returns:
            { "memories": [...], "prompt": "..." }
        """
        relevant = self.select_relevant(query=task_description)
        prompt = self.inject_prompt(relevant)
        return {
            "memories": relevant,
            "count": len(relevant),
            "prompt": prompt,
        }


# ==================== CLI 函数 ====================

def memory_recall(query: Optional[str] = None, files: Optional[str] = None):
    """CLI: 召回相关记忆"""
    mr = MemoryRecall()

    if files:
        file_list = [f.strip() for f in files.split(",")]
        result = mr.recall_for_files(file_list)
    elif query:
        result = mr.recall_for_task(query)
    else:
        # 默认召回所有活跃记忆
        result = {
            "memories": mr.select_relevant(),
            "count": 0,
            "prompt": "",
        }
        result["count"] = len(result["memories"])

    if not result["memories"]:
        print("[INFO] 没有相关记忆")
        return

    print(f"召回 {result['count']} 条相关记忆:")
    for mem in result["memories"]:
        print(f"  [{mem.get('type', '?')}] {mem.get('title', '?')} ({mem.get('date', '?')})")
        content = mem.get("content", "")
        if content:
            # 缩进显示内容前200字符
            for line in content[:200].split("\n")[:3]:
                if line.strip():
                    print(f"    {line.strip()}")
        print()

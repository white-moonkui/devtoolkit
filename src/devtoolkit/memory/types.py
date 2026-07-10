# -*- coding: utf-8 -*-
"""DevToolkit Memory — 记忆类型定义"""

MEMORY_TYPES = [
    "decision",      # 架构决策
    "lesson",        # 经验教训
    "context",       # 项目上下文
    "preference",    # 用户偏好
    "feedback",      # 反馈记录
]

MEMORY_STATUSES = [
    "active",        # 活跃
    "archived",      # 已归档
    "deprecated",    # 已过时
]

SEVERITY_LEVELS = [
    "low",
    "medium",
    "high",
    "critical",
]


def validate_memory_type(mem_type):
    if mem_type not in MEMORY_TYPES:
        raise ValueError(f"无效的记忆类型: {mem_type}，可选: {', '.join(MEMORY_TYPES)}")
    return mem_type


def validate_status(status):
    if status not in MEMORY_STATUSES:
        raise ValueError(f"无效的状态: {status}，可选: {', '.join(MEMORY_STATUSES)}")
    return status

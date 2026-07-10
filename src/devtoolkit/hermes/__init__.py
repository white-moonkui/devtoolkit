# -*- coding: utf-8 -*-
"""DevToolkit Hermes Integration — Hermes高价值功能兼容层

整合自sisyphus-modules的核心功能：
- Skills技能系统（兼容Hermes/agentskills.io格式）
- FTS5会话搜索（跨会话全文检索）
- 多层记忆架构
- Docker沙箱执行

用法：
    from devtoolkit.hermes import get_skill, search_sessions, get_memory
"""

__version__ = "1.0.0"
__author__ = "DevToolkit"

# ==================== 导入兼容层 ====================
# 延迟导入，避免循环依赖

def _get_hermes_skills():
    """获取Skills模块"""
    try:
        from ..hermes import skills as _skills
        return _skills
    except ImportError:
        from . import skills as _skills
        return _skills

def _get_fts5():
    """获取FTS5模块"""
    try:
        from ..hermes import fts5 as _fts5
        return _fts5
    except ImportError:
        from . import fts5 as _fts5
        return _fts5

def _get_memory_layer():
    """获取记忆模块"""
    try:
        from ..hermes import memory as _memory
        return _memory
    except ImportError:
        from . import memory as _memory
        return _memory

def _get_sandbox():
    """获取沙箱模块"""
    try:
        from ..hermes import sandbox as _sandbox
        return _sandbox
    except ImportError:
        from . import sandbox as _sandbox
        return _sandbox


# ==================== 便捷导出 ====================

def get_skill(name: str):
    """获取技能"""
    try:
        module = _get_hermes_skills()
        return module.get_skill(name)
    except Exception as e:
        return None

def search_skills(query: str):
    """搜索技能"""
    try:
        module = _get_hermes_skills()
        return module.search_skills(query)
    except Exception as e:
        return []

def list_skills(category: str = None):
    """列出技能"""
    try:
        module = _get_hermes_skills()
        return module.list_skills(category)
    except Exception as e:
        return []

def discover_skills():
    """发现技能"""
    try:
        module = _get_hermes_skills()
        return module.discover_skills()
    except Exception as e:
        return 0

def search_sessions(query: str, limit: int = 10):
    """搜索会话"""
    try:
        module = _get_fts5()
        return module.search_sessions(query, limit)
    except Exception as e:
        return []

def index_session(session_id: str, messages: list):
    """索引会话"""
    try:
        module = _get_fts5()
        return module.index_session(session_id, messages)
    except Exception as e:
        return False

def get_session(session_id: str):
    """获取会话"""
    try:
        module = _get_fts5()
        return module.get_session(session_id)
    except Exception as e:
        return None

def get_memory():
    """获取记忆管理器"""
    try:
        module = _get_memory_layer()
        return module.get_memory_manager()
    except Exception as e:
        return None

def add_memory(key: str, value: str, category: str = "lesson"):
    """添加记忆"""
    try:
        module = _get_memory_layer()
        return module.add_memory(key, value, category)
    except Exception as e:
        return False

def search_memory(query: str):
    """搜索记忆"""
    try:
        module = _get_memory_layer()
        return module.search_memory(query)
    except Exception as e:
        return []

def execute_sandbox(code: str, safe_mode: bool = True):
    """沙箱执行"""
    try:
        module = _get_sandbox()
        return module.execute_sandbox(code, safe_mode)
    except Exception as e:
        return None

def check_sandbox_status():
    """检查沙箱状态"""
    try:
        module = _get_sandbox()
        return module.check_sandbox_status()
    except Exception as e:
        return {}


__all__ = [
    # Skills
    "get_skill",
    "search_skills", 
    "list_skills",
    "discover_skills",
    
    # FTS5
    "search_sessions",
    "index_session",
    "get_session",
    
    # Memory
    "get_memory",
    "add_memory",
    "search_memory",
    
    # Sandbox
    "execute_sandbox",
    "check_sandbox_status",
]
# -*- coding: utf-8 -*-
"""DevToolkit Hermes Memory — 多层记忆架构

整合自sisyphus-modules的多层记忆：
- L1 即时记忆: session上下文
- L2 短时记忆: MEMORY.md跨会话
- L3 技能记忆: 程序化操作流程
- L4 持久记忆: FTS5会话历史
- L5 用户模型: 用户画像
- 主动提醒机制
"""

import os
import re
import json
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime

# ==================== 配置 ====================
# 动态推断项目根目录: devtoolkit/src/devtoolkit/hermes/../../../../ = 项目根
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent.parent
MEMORY_DIR = PROJECT_ROOT / ".devtoolkit" / "memories"
CONFIG_FILE = PROJECT_ROOT / ".devtoolkit" / "memory_config.json"

# 容量配置
LAYER_LIMITS = {
    "short_term": 2200,      # 字符
    "user_profile": 1375,    # 字符
    "skill": 5000,           # 单个技能
}

# ==================== 数据类 ====================

class MemoryEntry:
    """记忆条目"""
    def __init__(self, key: str, value: str, category: str = "lesson",
                 source: str = "manual", tags: List[str] = None):
        self.key = key
        self.value = value
        self.category = category  # short_term / user_profile / lesson / decision
        self.source = source     # manual / auto / skill
        self.tags = tags or []
        self.created_at = datetime.now().isoformat()


class UserProfile:
    """用户画像"""
    def __init__(self, name: str = "", preferred_style: str = "balanced",
                 expertise_areas: List[str] = None, working_hours: str = "",
                 communication_preference: str = ""):
        self.name = name
        self.preferred_style = preferred_style  # terse / detail / balanced
        self.expertise_areas = expertise_areas or []
        self.working_hours = working_hours
        self.communication_preference = communication_preference


# ==================== 记忆管理器 ====================

class MemoryManager:
    """多层记忆管理器"""
    
    def __init__(self, memory_dir: Path = None):
        self.memory_dir = memory_dir or MEMORY_DIR
        self.memory_file = self.memory_dir / "MEMORY.md"
        self.user_file = self.memory_dir / "USER.md"
        
        self._ensure_dirs()
        self._load_config()
    
    def _ensure_dirs(self):
        """确保目录存在"""
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        if not self.memory_file.exists():
            self.memory_file.write_text("# MEMORY\n\n", encoding='utf-8')
        if not self.user_file.exists():
            self.user_file.write_text("# USER PROFILE\n\n", encoding='utf-8')
    
    def _load_config(self):
        """加载配置"""
        if CONFIG_FILE.exists():
            self.config = json.loads(CONFIG_FILE.read_text(encoding='utf-8'))
        else:
            self.config = {
                "enabled": True,
                "short_term_enabled": True,
                "user_profile_enabled": True,
                "auto_reminder": True
            }
    
    def _save_config(self):
        """保存配置"""
        CONFIG_FILE.write_text(json.dumps(self.config, indent=2), encoding='utf-8')
    
    # ==================== L2 短时记忆 ====================
    
    def get_short_term(self) -> str:
        """获取短时记忆"""
        if not self.config.get("short_term_enabled"):
            return ""
        try:
            content = self.memory_file.read_text(encoding='utf-8')
            lines = content.split('\n')
            if lines and lines[0].startswith('#'):
                content = '\n'.join(lines[1:])
            return content.strip()
        except:
            return ""
    
    def add_short_term(self, key: str, value: str, tags: List[str] = None) -> bool:
        """添加短时记忆"""
        current = self.get_short_term()
        new_entry = f"\n## {key}\n{value}\n"
        
        if len(current) + len(new_entry) > LAYER_LIMITS["short_term"]:
            return False
        
        if f"## {key}" in current:
            pattern = re.compile(rf"## {re.escape(key)}.*?(?=\n## |$)", re.DOTALL)
            current = pattern.sub(new_entry.strip(), current)
        else:
            current += new_entry
        
        self.memory_file.write_text("# MEMORY\n" + current.lstrip('\n'), encoding='utf-8')
        return True
    
    def remove_short_term(self, key: str) -> bool:
        """删除短时记忆"""
        current = self.get_short_term()
        pattern = re.compile(rf"## {re.escape(key)}.*?(?=\n## |$)", re.DOTALL)
        new_content = pattern.sub('', current)
        
        if new_content != current:
            self.memory_file.write_text("# MEMORY\n" + new_content.lstrip('\n'), encoding='utf-8')
            return True
        return False
    
    # ==================== L2 用户画像 ====================
    
    def get_user_profile(self) -> str:
        """获取用户画像"""
        if not self.config.get("user_profile_enabled"):
            return ""
        try:
            return self.user_file.read_text(encoding='utf-8')
        except:
            return ""
    
    def update_user_profile(self, profile: UserProfile) -> bool:
        """更新用户画像"""
        content = f"# USER PROFILE\n\n"
        content += f"## 基本信息\n- 名称: {profile.name}\n"
        content += f"- 风格偏好: {profile.preferred_style}\n"
        content += f"- 专业领域: {', '.join(profile.expertise_areas)}\n\n"
        content += f"## 工作习惯\n- 工作时间: {profile.working_hours}\n"
        content += f"- 沟通偏好: {profile.communication_preference}\n"
        
        self.user_file.write_text(content, encoding='utf-8')
        return True
    
    # ==================== 容量管理 ====================
    
    def is_near_limit(self, category: str = "short_term") -> bool:
        """检查是否接近容量上限"""
        limit = LAYER_LIMITS.get(category, 1000)
        if category == "short_term":
            current = len(self.get_short_term())
            return current > limit * 0.8
        return False
    
    def compress(self, category: str = "short_term") -> bool:
        """压缩记忆"""
        if category == "short_term":
            content = self.get_short_term()
            if not content:
                return False
            
            lines = content.split('\n')
            compressed = []
            prev_key = None
            
            for line in lines:
                if line.startswith('## '):
                    key = line[3:]
                    if key != prev_key:
                        compressed.append(line)
                        prev_key = key
                elif line.strip():
                    compressed.append(line)
            
            new_content = '\n'.join(compressed)
            self.memory_file.write_text("# MEMORY\n" + new_content.strip() + '\n', encoding='utf-8')
            return True
        return False


# ==================== 主动提醒器 ====================

class MemoryReminder:
    """主动记忆提醒器"""
    
    TASK_COMPLEXITY_THRESHOLD = 5
    ERROR_RECOVERY_KEYWORDS = ["修复", "解决", "绕过", "改用", "改为"]
    EMPHASIS_KEYWORDS = ["记住", "记住要", "下次", "以后"]
    
    def __init__(self, memory_manager: MemoryManager = None):
        self.memory = memory_manager or MemoryManager()
        self.tool_call_count = 0
    
    def on_tool_call(self):
        """工具调用计数"""
        self.tool_call_count += 1
    
    def should_remind(self, context: dict) -> Optional[str]:
        """检查是否应该提醒"""
        if self.tool_call_count >= self.TASK_COMPLEXITY_THRESHOLD:
            if self.memory.config.get("auto_reminder"):
                return "complex_task"
        
        last_error = context.get("last_error", "")
        for kw in self.ERROR_RECOVERY_KEYWORDS:
            if kw in last_error:
                return "error_recovery"
        
        recent_messages = context.get("recent_messages", [])
        for msg in recent_messages[-3:]:
            content = msg.get("content", "")
            for kw in self.EMPHASIS_KEYWORDS:
                if kw in content:
                    return "emphasis"
        
        if context.get("is_repeated"):
            return "repeated"
        
        self.tool_call_count = 0
        return None
    
    def suggest_memory(self, context: dict) -> str:
        """生成记忆建议"""
        reminder_type = self.should_remind(context)
        
        suggestions = {
            "complex_task": "检测到复杂任务完成。是否保存为技能以便复用？",
            "error_recovery": "检测到错误修复经验。是否保存以避免再次遇到同样问题？",
            "emphasis": "您强调的内容已记录。是否持久化保存？",
            "repeated": "检测到重复问题。是否创建通用解决方案？"
        }
        
        return suggestions.get(reminder_type, "")


# ==================== 全局实例 ====================
_default_memory = None
_default_reminder = None

def get_memory_manager() -> MemoryManager:
    global _default_memory
    if _default_memory is None:
        _default_memory = MemoryManager()
    return _default_memory

def get_memory_reminder() -> MemoryReminder:
    global _default_reminder
    if _default_reminder is None:
        _default_reminder = MemoryReminder(get_memory_manager())
    return _default_reminder


# ==================== CLI兼容函数 ====================

def get_memory():
    """获取记忆"""
    return get_memory_manager()

def add_memory(key: str, value: str, category: str = "lesson") -> bool:
    """添加记忆"""
    return get_memory_manager().add_short_term(key, value)

def search_memory(query: str) -> List[str]:
    """搜索记忆"""
    content = get_memory_manager().get_short_term()
    if query.lower() in content.lower():
        return [query]
    return []

def get_user_profile() -> str:
    """获取用户画像"""
    return get_memory_manager().get_user_profile()


# ==================== 与DevToolkit集成 ====================

def load_devtoolkit_memdir():
    """加载DevToolkit记忆系统"""
    try:
        from ..memory.memdir import MemorySystem as DevToolkitMemory
        return DevToolkitMemory()
    except Exception:
        return None


def sync_from_devtoolkit():
    """从DevToolkit同步记忆"""
    try:
        dt_memory = load_devtoolkit_memdir()
        if dt_memory:
            # 导出到Hermes格式
            mgr = get_memory_manager()
            # 可扩展同步逻辑
            return True
    except Exception:
        pass
    return False


__all__ = [
    "MemoryEntry",
    "UserProfile",
    "MemoryManager",
    "MemoryReminder",
    "get_memory_manager",
    "get_memory_reminder",
    "get_memory",
    "add_memory",
    "search_memory",
    "get_user_profile",
    "sync_from_devtoolkit",
]
# -*- coding: utf-8 -*-
"""DevToolkit Hermes Skills — Skills技能系统增强版

整合自sisyphus-modules的Skills系统：
- 分层加载（Index→Detail→References）
- 双格式兼容（Sisyphus原生 + Hermes/agentskills.io）
- 自动发现与缓存
- 与DevToolkit现有skills系统互通
"""

import os
import json
import yaml
import re
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime

# ==================== 配置 ====================
# 动态推断项目根目录: devtoolkit/src/devtoolkit/hermes/../../../../ = 项目根
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent.parent
SKILL_DIR = PROJECT_ROOT / ".devtoolkit" / "skills"
SKILL_CACHE_FILE = PROJECT_ROOT / ".devtoolkit" / ".skills_cache.json"

# 技能子目录
SKILL_SUBDIRS = ["bundled", "user", "hermes", "templates"]


# ==================== 数据类 ====================
class Skill:
    """技能定义"""
    
    def __init__(self, name: str, description: str, version: str = "1.0.0",
                 author: str = "DevToolkit", platforms: List[str] = None,
                 tags: List[str] = None, category: str = "general",
                 content: str = "", file_path: Path = None,
                 success_count: int = 0, last_used: datetime = None):
        self.name = name
        self.description = description
        self.version = version
        self.author = author
        self.platforms = platforms or ["macos", "linux", "windows"]
        self.tags = tags or []
        self.category = category
        self.content = content
        self.file_path = file_path
        self.success_count = success_count
        self.last_used = last_used

    @classmethod
    def from_yaml(cls, path: Path) -> 'Skill':
        """从YAML文件加载（Hermes格式）"""
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 解析frontmatter
        if content.startswith('---'):
            parts = content.split('---', 2)
            if len(parts) >= 3:
                frontmatter = parts[1]
                body = parts[2].strip()
                
                meta = yaml.safe_load(frontmatter) or {}
                
                return cls(
                    name=meta.get('name', path.stem),
                    description=meta.get('description', ''),
                    version=meta.get('version', '1.0.0'),
                    author=meta.get('author', 'unknown'),
                    platforms=meta.get('platforms', ['macos', 'linux', 'windows']),
                    tags=meta.get('metadata', {}).get('hermes', {}).get('tags', []),
                    category=meta.get('metadata', {}).get('hermes', {}).get('category', 'general'),
                    content=body,
                    file_path=path
                )
        
        return cls(
            name=path.stem,
            description=content[:200],
            content=content,
            file_path=path
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "author": self.author,
            "platforms": self.platforms,
            "tags": self.tags,
            "category": self.category,
            "success_count": self.success_count,
            "file_path": str(self.file_path) if self.file_path else None
        }


# ==================== 技能注册表 ====================
class SkillRegistry:
    """技能注册表"""
    
    def __init__(self):
        self.skills: Dict[str, Skill] = {}
        self._load_cache()
    
    def _cache_path(self) -> Path:
        return SKILL_CACHE_FILE
    
    def _load_cache(self):
        """从缓存加载"""
        cache_file = self._cache_path()
        if cache_file.exists():
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    cache = json.load(f)
                    for name, data in cache.get('skills', {}).items():
                        fp = Path(data.get('file_path', ''))
                        if fp.exists():
                            self.skills[name] = Skill.from_yaml(fp)
            except Exception:
                pass
    
    def _save_cache(self):
        """保存缓存"""
        cache = {
            "version": "1.0",
            "updated_at": datetime.now().isoformat(),
            "skills": {name: s.to_dict() for name, s in self.skills.items()}
        }
        with open(self._cache_path(), 'w', encoding='utf-8') as f:
            json.dump(cache, f, ensure_ascii=False, indent=2)
    
    def discover(self) -> int:
        """发现并注册所有技能"""
        count = 0
        for subdir in SKILL_SUBDIRS:
            skill_path = SKILL_DIR / subdir
            if not skill_path.exists():
                continue
            
            for md_file in skill_path.rglob("SKILL.md"):
                try:
                    skill = Skill.from_yaml(md_file)
                    self.skills[skill.name] = skill
                    count += 1
                except Exception:
                    pass
        
        self._save_cache()
        return count
    
    def get(self, name: str) -> Optional[Skill]:
        return self.skills.get(name)
    
    def search(self, query: str) -> List[Skill]:
        query = query.lower()
        results = []
        for skill in self.skills.values():
            if query in skill.name.lower() or query in skill.description.lower():
                results.append(skill)
        return results
    
    def list_by_tag(self, tag: str) -> List[Skill]:
        return [s for s in self.skills.values() if tag in s.tags]
    
    def list_by_category(self, category: str) -> List[Skill]:
        return [s for s in self.skills.values() if s.category == category]


# ==================== 加载器 ====================
class SkillLoader:
    """分层技能加载器"""
    
    def __init__(self, registry: SkillRegistry = None):
        self.registry = registry or SkillRegistry()
        self._index: Dict[str, dict] = {}
    
    def load_index(self) -> Dict[str, dict]:
        """Level 0: 加载技能索引"""
        if not self._index:
            self._index = {
                s.name: {
                    "name": s.name,
                    "description": s.description[:100],
                    "tags": s.tags,
                    "category": s.category
                }
                for s in self.registry.skills.values()
            }
        return self._index
    
    def load_skill(self, name: str) -> Optional[Skill]:
        """Level 1: 加载完整技能"""
        skill = self.registry.get(name)
        if skill and skill.file_path:
            return Skill.from_yaml(skill.file_path)
        return skill


# ==================== 全局实例 ====================
_default_registry = None
_default_loader = None

def get_registry() -> SkillRegistry:
    global _default_registry
    if _default_registry is None:
        _default_registry = SkillRegistry()
    return _default_registry

def get_loader() -> SkillLoader:
    global _default_loader
    if _default_loader is None:
        _default_loader = SkillLoader(get_registry())
    return _default_loader


# ==================== CLI 兼容函数 ====================

def discover_skills() -> int:
    """发现技能"""
    return get_registry().discover()

def get_skill(name: str) -> Optional[Skill]:
    """获取技能"""
    return get_loader().load_skill(name)

def search_skills(query: str) -> List[Skill]:
    """搜索技能"""
    return get_registry().search(query)

def list_skills(category: str = None, tag: str = None) -> List[Skill]:
    """列出技能"""
    reg = get_registry()
    if category:
        return reg.list_by_category(category)
    elif tag:
        return reg.list_by_tag(tag)
    return list(reg.skills.values())


# ==================== 与DevToolkit现有skills集成 ====================

def load_devtoolkit_skills():
    """加载DevToolkit原生skills"""
    try:
        from ..core.skills import SkillLoader as DevToolkitLoader
        dt_loader = DevToolkitLoader()
        return dt_loader.load_all()
    except Exception:
        return []


def get_best_skill(name: str) -> Optional[Dict]:
    """获取最佳技能（优先Hermes，后DevToolkit）"""
    # 先从Hermes格式获取
    skill = get_skill(name)
    if skill:
        return skill.to_dict()
    
    # 回退到DevToolkit格式
    dt_skills = load_devtoolkit_skills()
    for s in dt_skills:
        if s.get("name") == name:
            return s
    
    return None


__all__ = [
    "Skill",
    "SkillRegistry", 
    "SkillLoader",
    "discover_skills",
    "get_skill",
    "search_skills",
    "list_skills",
    "get_best_skill",
    "load_devtoolkit_skills",
]
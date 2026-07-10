# -*- coding: utf-8 -*-
"""DevToolkit Skill Loader — 技能加载引擎
从 Claude Code Skills System 移植
"""
import os
import re
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional

# 动态推断项目根目录: devtoolkit/src/devtoolkit/core/../../../../ = 项目根
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent.parent
SKILL_DIR = PROJECT_ROOT / ".devtoolkit" / "skills"


class SkillLoader:
    """技能加载引擎"""

    def __init__(self, project_root: Optional[Path] = None):
        self.project_root = project_root or PROJECT_ROOT
        self.skill_dir = self.project_root / ".devtoolkit" / "skills"
        self.skill_dir.mkdir(parents=True, exist_ok=True)
        (self.skill_dir / "bundled").mkdir(exist_ok=True)
        (self.skill_dir / "user").mkdir(exist_ok=True)

    def _parse_frontmatter(self, content: str) -> Dict[str, Any]:
        """解析 YAML frontmatter"""
        match = re.match(r'^---\n(.*?)\n---\n(.*)', content, re.DOTALL)
        if not match:
            return {}, content
        fm_text = match.group(1)
        body = match.group(2).strip()
        meta = {}
        for line in fm_text.split("\n"):
            if ":" in line:
                key, _, value = line.partition(":")
                key = key.strip()
                value = value.strip()
                # 解析列表 [a, b, c]
                list_match = re.match(r'\[([^\]]*)\]', value)
                if list_match:
                    meta[key] = [v.strip() for v in list_match.group(1).split(",") if v.strip()]
                else:
                    meta[key] = value
        return meta, body

    def load_from_dir(self, dir_path: Path) -> List[Dict[str, Any]]:
        """从目录加载技能"""
        skills = []
        if not dir_path.exists():
            return skills
        for skill_dir in dir_path.iterdir():
            if skill_dir.is_dir():
                skill_file = skill_dir / "SKILL.md"
                if skill_file.exists():
                    try:
                        content = skill_file.read_text(encoding='utf-8')
                        meta, body = self._parse_frontmatter(content)
                        meta["name"] = meta.get("name", skill_dir.name)
                        meta["path"] = str(skill_file)
                        meta["content"] = body
                        skills.append(meta)
                    except:
                        pass
        return skills

    def load_bundled(self) -> List[Dict[str, Any]]:
        """加载内置技能"""
        return self.load_from_dir(self.skill_dir / "bundled")

    def load_user(self) -> List[Dict[str, Any]]:
        """加载用户技能"""
        return self.load_from_dir(self.skill_dir / "user")

    def load_all(self) -> List[Dict[str, Any]]:
        """加载所有技能"""
        bundled = self.load_bundled()
        user = self.load_user()
        return bundled + user

    def get_skill(self, name: str) -> Optional[Dict[str, Any]]:
        """获取技能"""
        for skill in self.load_all():
            if skill.get("name") == name:
                return skill
        return None

    def activate_by_context(self, files: List[str]) -> List[Dict[str, Any]]:
        """根据上下文激活技能"""
        activated = []
        context_text = " ".join(files).lower()

        for skill in self.load_all():
            score = 0
            when = skill.get("when_to_use", "").lower()

            # 空格分词匹配 (英文有效)
            for word in context_text.split():
                if word in when:
                    score += 5

            # 子串匹配
            if len(context_text) > 2 and context_text in when:
                score += 10

            # 字符级匹配 (中文有效): 上下文中连续2+字符出现在when中
            for i in range(len(context_text) - 1):
                bigram = context_text[i:i+2]
                if bigram in when:
                    score += 3

            # 匹配 tags
            tags = skill.get("tags", [])
            for tag in tags:
                if tag.lower() in context_text:
                    score += 10

            # when 中的关键词在上下文中
            for word in when.split():
                if len(word) > 1 and word in context_text:
                    score += 3

            if score > 0:
                skill["_score"] = score
                activated.append(skill)

        activated.sort(key=lambda x: x.get("_score", 0), reverse=True)
        return activated[:10]

    def create(self, name: str, description: str, when_to_use: str,
               content: str, tags: Optional[List[str]] = None) -> Dict[str, Any]:
        """创建技能"""
        skill_dir = self.skill_dir / "user" / name
        skill_dir.mkdir(parents=True, exist_ok=True)

        frontmatter = [
            "---",
            f"name: {name}",
            f"description: {description}",
            f"when_to_use: {when_to_use}",
        ]
        if tags:
            frontmatter.append(f"tags: [{', '.join(tags)}]")
        frontmatter.append("---")

        skill_file = skill_dir / "SKILL.md"
        full_content = "\n".join(frontmatter) + "\n\n" + content + "\n"
        skill_file.write_text(full_content, encoding='utf-8')

        return {
            "name": name,
            "description": description,
            "when_to_use": when_to_use,
            "tags": tags or [],
            "path": str(skill_file),
        }


# ==================== CLI 函数 ====================

def skill_list():
    """CLI: 列出技能"""
    loader = SkillLoader()
    skills = loader.load_all()
    if not skills:
        print("[INFO] 没有技能")
        return
    print(f"技能列表 ({len(skills)} 个):")
    for s in skills:
        tags = f" [{', '.join(s.get('tags', []))}]" if s.get("tags") else ""
        print(f"  - {s.get('name', '?')}: {s.get('description', '?')[:60]}{tags}")


def skill_get(name: str):
    """CLI: 获取技能"""
    loader = SkillLoader()
    skill = loader.get_skill(name)
    if skill:
        print(f"技能: {skill.get('name', '?')}")
        print(f"描述: {skill.get('description', '?')}")
        print(f"触发: {skill.get('when_to_use', '?')}")
        print(f"\n内容:\n{skill.get('content', '')[:500]}")
    else:
        print(f"[ERROR] 技能不存在: {name}")


def skill_recall(query: str):
    """CLI: 根据上下文召回技能"""
    loader = SkillLoader()
    skills = loader.activate_by_context(query.split())
    if not skills:
        print("[INFO] 没有匹配的技能")
        return
    print(f"匹配 {len(skills)} 个技能:")
    for s in skills:
        print(f"  [{s.get('_score', 0)}分] {s.get('name', '?')}: {s.get('description', '?')[:60]}")


def skill_create(name: str, description: str, when_to_use: str, content: str, tags: Optional[str] = None):
    """CLI: 创建技能"""
    loader = SkillLoader()
    tag_list = [t.strip() for t in tags.split(",")] if tags else []
    result = loader.create(name, description, when_to_use, content, tags=tag_list)
    print(f"[OK] 技能已创建: {result['name']}")
    print(f"  文件: {result['path']}")

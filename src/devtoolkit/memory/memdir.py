# -*- coding: utf-8 -*-
"""DevToolkit Memory System — 核心记忆管理
从 Claude Code memdir 移植
"""
import os
import re
import json
import uuid
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional

from .types import MEMORY_TYPES, MEMORY_STATUSES, validate_memory_type, validate_status

# 动态推断项目根目录: devtoolkit/src/devtoolkit/memory/../../../../ = 项目根
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent.parent
MEMORY_DIR = PROJECT_ROOT / ".devtoolkit" / "memory"
INDEX_FILE = MEMORY_DIR / "MEMORY.md"


class MemorySystem:
    """记忆管理系统"""

    def __init__(self, project_root: Optional[Path] = None):
        self.project_root = project_root or PROJECT_ROOT
        self.memory_dir = self.project_root / ".devtoolkit" / "memory"
        self.index_file = self.memory_dir / "MEMORY.md"
        self._ensure_dirs()

    def _ensure_dirs(self):
        """确保记忆目录结构存在"""
        for subdir in ["decisions", "lessons", "context", "preferences", "feedback"]:
            (self.memory_dir / subdir).mkdir(parents=True, exist_ok=True)

    def _type_to_dir(self, mem_type: str) -> Path:
        """记忆类型到目录的映射"""
        type_map = {
            "decision": "decisions",
            "lesson": "lessons",
            "context": "context",
            "preference": "preferences",
            "feedback": "feedback",
        }
        return self.memory_dir / type_map.get(mem_type, "lessons")

    def _generate_id(self) -> str:
        """生成记忆 ID"""
        now = datetime.now().strftime("%y%m%d%H%M")
        short = uuid.uuid4().hex[:4]
        return f"m{now}{short}"

    # ==================== 核心操作 ====================

    def add(self, mem_type: str, title: str, content: str,
            tags: Optional[List[str]] = None,
            severity: Optional[str] = None,
            project: Optional[str] = None) -> Dict[str, Any]:
        """添加记忆

        Args:
            mem_type: 记忆类型 (decision/lesson/context/preference/feedback)
            title: 标题
            content: 内容
            tags: 标签列表
            severity: 严重性 (low/medium/high/critical)
            project: 项目名称

        Returns:
            记忆字典
        """
        validate_memory_type(mem_type)
        if severity and severity not in ["low", "medium", "high", "critical"]:
            raise ValueError(f"无效的严重性: {severity}，可选: low/medium/high/critical")

        mem_id = self._generate_id()
        tags = tags or []
        project = project or self.project_root.name

        # 构建 frontmatter
        frontmatter = [
            "---",
            f"id: {mem_id}",
            f"type: {mem_type}",
            f"title: {title}",
            f"date: {datetime.now().strftime('%Y-%m-%d')}",
            f"tags: [{', '.join(tags)}]",
            f"project: {project}",
            f"status: active",
        ]
        if severity:
            frontmatter.append(f"severity: {severity}")
        frontmatter.append("---")

        # 写入文件
        dir_path = self._type_to_dir(mem_type)
        filename = f"{mem_id}_{self._slug(title)}.md"
        file_path = dir_path / filename

        full_content = "\n".join(frontmatter) + "\n\n" + content + "\n"
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(full_content)

        # 更新索引
        self._update_index()

        return {
            "id": mem_id,
            "type": mem_type,
            "title": title,
            "content": content,
            "tags": tags,
            "date": datetime.now().strftime("%Y-%m-%d"),
            "project": project,
            "status": "active",
            "file": str(file_path),
        }

    def get(self, mem_id: str) -> Optional[Dict[str, Any]]:
        """根据 ID 获取记忆"""
        for mem in self._scan_all():
            if mem.get("id") == mem_id:
                return mem
        return None

    def search(self, query: str, mem_type: Optional[str] = None,
               tags: Optional[List[str]] = None,
               project: Optional[str] = None,
               status: Optional[str] = None) -> List[Dict[str, Any]]:
        """搜索记忆

        Args:
            query: 搜索关键词 (标题/内容/标签)
            mem_type: 过滤类型
            tags: 过滤标签
            project: 过滤项目
            status: 过滤状态

        Returns:
            匹配的记忆列表
        """
        results = []
        query_lower = query.lower() if query else ""

        for mem in self._scan_all():
            # 类型过滤
            if mem_type and mem.get("type") != mem_type:
                continue
            # 状态过滤
            if status and mem.get("status") != status:
                continue
            # 项目过滤
            if project and mem.get("project") != project:
                continue
            # 标签过滤
            if tags:
                mem_tags = mem.get("tags", [])
                if not any(t in mem_tags for t in tags):
                    continue
            # 关键词搜索
            if query_lower:
                searchable = " ".join([
                    mem.get("title", ""),
                    mem.get("content", ""),
                    " ".join(mem.get("tags", [])),
                ]).lower()
                if query_lower not in searchable:
                    continue

            results.append(mem)

        # 按日期倒序
        results.sort(key=lambda x: x.get("date", ""), reverse=True)
        return results

    def list(self, mem_type: Optional[str] = None,
             status: Optional[str] = None,
             limit: int = 50) -> List[Dict[str, Any]]:
        """列出记忆

        Args:
            mem_type: 过滤类型
            status: 过滤状态
            limit: 最大返回数

        Returns:
            记忆列表
        """
        results = []
        for mem in self._scan_all():
            if mem_type and mem.get("type") != mem_type:
                continue
            if status and mem.get("status") != status:
                continue
            results.append(mem)
            if len(results) >= limit:
                break

        results.sort(key=lambda x: x.get("date", ""), reverse=True)
        return results

    def update_status(self, mem_id: str, status: str) -> Optional[Dict[str, Any]]:
        """更新记忆状态"""
        validate_status(status)
        for mem in self._scan_all():
            if mem.get("id") == mem_id:
                mem["status"] = status
                # 更新文件
                file_path = mem.get("file")
                if file_path and Path(file_path).exists():
                    content = Path(file_path).read_text(encoding='utf-8')
                    content = re.sub(
                        r'^status: .*$',
                        f'status: {status}',
                        content,
                        flags=re.MULTILINE
                    )
                    Path(file_path).write_text(content, encoding='utf-8')
                return mem
        return None

    def delete(self, mem_id: str) -> bool:
        """删除记忆"""
        for mem in self._scan_all():
            if mem.get("id") == mem_id:
                file_path = mem.get("file")
                if file_path and Path(file_path).exists():
                    Path(file_path).unlink()
                self._update_index()
                return True
        return False

    def compact(self) -> Dict[str, Any]:
        """压缩旧记忆

        将 30 天前的 active 记忆标记为 archived
        """
        cutoff = datetime.now()
        count = 0
        for mem in self._scan_all():
            date_str = mem.get("date", "")
            if mem.get("status") == "active" and date_str:
                try:
                    mem_date = datetime.strptime(date_str, "%Y-%m-%d")
                    if (cutoff - mem_date).days > 30:
                        self.update_status(mem["id"], "archived")
                        count += 1
                except:
                    pass

        self._update_index()
        return {"archived": count, "message": f"已归档 {count} 条旧记忆"}

    def stats(self) -> Dict[str, Any]:
        """记忆统计"""
        all_mems = self._scan_all()
        by_type = {}
        by_status = {}
        by_project = {}

        for mem in all_mems:
            t = mem.get("type", "unknown")
            s = mem.get("status", "unknown")
            p = mem.get("project", "unknown")
            by_type[t] = by_type.get(t, 0) + 1
            by_status[s] = by_status.get(s, 0) + 1
            by_project[p] = by_project.get(p, 0) + 1

        return {
            "total": len(all_mems),
            "by_type": by_type,
            "by_status": by_status,
            "by_project": by_project,
        }

    # ==================== 内部方法 ====================

    def _scan_all(self) -> List[Dict[str, Any]]:
        """扫描所有记忆文件"""
        results = []
        if not self.memory_dir.exists():
            return results

        for md_file in self.memory_dir.rglob("*.md"):
            if md_file.name == "MEMORY.md":
                continue
            try:
                mem = self._parse_memory_file(md_file)
                if mem:
                    results.append(mem)
            except:
                pass
        return results

    def _parse_memory_file(self, file_path: Path) -> Optional[Dict[str, Any]]:
        """解析记忆文件"""
        try:
            content = file_path.read_text(encoding='utf-8')
        except:
            return None

        # 解析 frontmatter
        match = re.match(r'^---\n(.*?)\n---\n(.*)', content, re.DOTALL)
        if not match:
            return None

        fm_text = match.group(1)
        body = match.group(2).strip()

        mem = {"file": str(file_path), "content": body}

        for line in fm_text.split("\n"):
            if ":" in line:
                key, _, value = line.partition(":")
                key = key.strip()
                value = value.strip()
                if key == "tags":
                    # 解析 [tag1, tag2]
                    tags = re.findall(r'\[([^\]]*)\]', value)
                    if tags:
                        mem[key] = [t.strip() for t in tags[0].split(",") if t.strip()]
                    else:
                        mem[key] = []
                else:
                    mem[key] = value

        return mem

    def _update_index(self):
        """更新 MEMORY.md 索引"""
        all_mems = self._scan_all()
        all_mems.sort(key=lambda x: x.get("date", ""), reverse=True)

        lines = [
            "# 记忆索引",
            "",
            f"最后更新: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            f"总计: {len(all_mems)} 条",
            "",
        ]

        # 按类型分组
        for mem_type in MEMORY_TYPES:
            type_mems = [m for m in all_mems if m.get("type") == mem_type]
            if type_mems:
                lines.append(f"## {self._type_label(mem_type)} ({len(type_mems)})")
                lines.append("")
                for mem in type_mems[:20]:
                    status_icon = {"active": "[*]", "archived": "[a]", "deprecated": "[x]"}.get(mem.get("status", ""), "[?]")
                    lines.append(f"- {status_icon} `{mem.get('id', '?')}` {mem.get('title', '?')} ({mem.get('date', '?')})")
                lines.append("")

        self.index_file.write_text("\n".join(lines), encoding='utf-8')

    def _type_label(self, mem_type: str) -> str:
        labels = {
            "decision": "架构决策",
            "lesson": "经验教训",
            "context": "项目上下文",
            "preference": "用户偏好",
            "feedback": "反馈记录",
        }
        return labels.get(mem_type, mem_type)

    def _slug(self, text: str) -> str:
        """将标题转为文件名安全的字符串"""
        text = re.sub(r'[^\w\u4e00-\u9fff\s-]', '', text)
        text = text.replace(" ", "_").replace("-", "_")
        return text[:50] if len(text) > 50 else text


# ==================== CLI 函数 ====================

def memory_add(mem_type: str, title: str, content: str,
               tags: Optional[str] = None, severity: Optional[str] = None):
    """CLI: 添加记忆"""
    ms = MemorySystem()
    tag_list = [t.strip() for t in tags.split(",")] if tags else []
    result = ms.add(mem_type, title, content, tags=tag_list, severity=severity)
    print(f"[OK] 记忆已添加: {result['id']}")
    print(f"  类型: {result['type']}")
    print(f"  标题: {result['title']}")
    print(f"  文件: {result['file']}")


def memory_search(query: str, mem_type: Optional[str] = None,
                  status: Optional[str] = None):
    """CLI: 搜索记忆"""
    ms = MemorySystem()
    results = ms.search(query, mem_type=mem_type, status=status)
    if not results:
        print("[INFO] 未找到匹配的记忆")
        return
    print(f"找到 {len(results)} 条记忆:")
    for mem in results:
        icon = {"active": "[*]", "archived": "[a]", "deprecated": "[x]"}.get(mem.get("status", ""), "[?]")
        print(f"  {icon} `{mem.get('id', '?')}` [{mem.get('type', '?')}] {mem.get('title', '?')} ({mem.get('date', '?')})")


def memory_list(mem_type: Optional[str] = None, status: Optional[str] = None, limit: int = 20):
    """CLI: 列出记忆"""
    ms = MemorySystem()
    results = ms.list(mem_type=mem_type, status=status, limit=limit)
    if not results:
        print("[INFO] 没有记忆")
        return
    print(f"记忆列表 ({len(results)} 条):")
    for mem in results:
        icon = {"active": "[*]", "archived": "[a]", "deprecated": "[x]"}.get(mem.get("status", ""), "[?]")
        print(f"  {icon} `{mem.get('id', '?')}` [{mem.get('type', '?')}] {mem.get('title', '?')} ({mem.get('date', '?')})")


def memory_archive(mem_id: str):
    """CLI: 归档记忆"""
    ms = MemorySystem()
    result = ms.update_status(mem_id, "archived")
    if result:
        print(f"[OK] 已归档: {mem_id}")
    else:
        print(f"[ERROR] 未找到记忆: {mem_id}")


def memory_compact():
    """CLI: 压缩旧记忆"""
    ms = MemorySystem()
    result = ms.compact()
    print(f"[OK] {result['message']}")


def memory_stats():
    """CLI: 记忆统计"""
    ms = MemorySystem()
    stats = ms.stats()
    print("记忆统计:")
    print(f"  总计: {stats['total']}")
    print(f"  按类型: {stats['by_type']}")
    print(f"  按状态: {stats['by_status']}")
    if stats['by_project']:
        print(f"  按项目: {stats['by_project']}")

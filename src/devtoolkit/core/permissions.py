# -*- coding: utf-8 -*-
"""DevToolkit Permission Engine — 权限规则引擎
从 Claude Code Permission System 移植
"""
import os
import json
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional

# 动态推断项目根目录: devtoolkit/src/devtoolkit/core/../../../../ = 项目根
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent.parent
PERM_DIR = PROJECT_ROOT / ".devtoolkit" / "permissions"
PERM_FILE = PERM_DIR / "permissions.json"


class PermissionEngine:
    """权限规则引擎"""

    def __init__(self, project_root: Optional[Path] = None):
        self.project_root = project_root or PROJECT_ROOT
        self.perm_dir = self.project_root / ".devtoolkit" / "permissions"
        self.perm_file = self.perm_dir / "permissions.json"
        self.perm_dir.mkdir(parents=True, exist_ok=True)
        self._load_rules()

    def _load_rules(self):
        """加载权限规则"""
        if self.perm_file.exists():
            try:
                with open(self.perm_file, 'r', encoding='utf-8') as f:
                    self.rules = json.load(f)
            except:
                self.rules = {"alwaysAllow": [], "alwaysDeny": [], "alwaysAsk": []}
        else:
            self.rules = {"alwaysAllow": [], "alwaysDeny": [], "alwaysAsk": []}
            # 默认规则
            self.rules["alwaysAllow"] = [
                {"pattern": "Read(*)", "source": "default"},
                {"pattern": "Bash(git*)", "source": "default"},
                {"pattern": "Bash(ls*)", "source": "default"},
                {"pattern": "Bash(cat*)", "source": "default"},
                {"pattern": "Bash(echo*)", "source": "default"},
            ]
            self.rules["alwaysDeny"] = [
                {"pattern": "Bash(rm -rf /*)", "source": "default"},
                {"pattern": "Bash(sudo*)", "source": "default"},
                {"pattern": "Write(/etc/*)", "source": "default"},
            ]
            self._save_rules()

    def _save_rules(self):
        """保存权限规则"""
        with open(self.perm_file, 'w', encoding='utf-8') as f:
            json.dump(self.rules, f, ensure_ascii=False, indent=2)

    def check(self, tool: str, action: str) -> Dict[str, Any]:
        """检查权限

        Args:
            tool: 工具名称 (Bash/Read/Write/Edit/Delete)
            action: 操作内容

        Returns:
            { "decision": "allow" | "deny" | "ask", "reason": str }
        """
        query = f"{tool}({action})"

        # 1. 检查 alwaysAllow
        for rule in self.rules.get("alwaysAllow", []):
            if self._match_pattern(rule["pattern"], query):
                return {"decision": "allow", "reason": f"匹配允许规则: {rule['pattern']}"}

        # 2. 检查 alwaysDeny
        for rule in self.rules.get("alwaysDeny", []):
            if self._match_pattern(rule["pattern"], query):
                return {"decision": "deny", "reason": f"匹配拒绝规则: {rule['pattern']}"}

        # 3. 检查 alwaysAsk
        for rule in self.rules.get("alwaysAsk", []):
            if self._match_pattern(rule["pattern"], query):
                return {"decision": "ask", "reason": f"匹配询问规则: {rule['pattern']}"}

        # 4. 默认行为
        return {"decision": "ask", "reason": "无匹配规则，默认询问"}

    def add_rule(self, behavior: str, pattern: str, source: str = "custom") -> Dict[str, Any]:
        """添加权限规则

        Args:
            behavior: allow / deny / ask
            pattern: 通配符模式
            source: 规则来源

        Returns:
            规则字典
        """
        key_map = {"allow": "alwaysAllow", "deny": "alwaysDeny", "ask": "alwaysAsk"}
        key = key_map.get(behavior)
        if not key:
            return {"error": f"无效行为: {behavior}，可选: allow/deny/ask"}

        rule = {
            "pattern": pattern,
            "source": source,
            "addedAt": datetime.now().isoformat(),
        }
        self.rules[key].append(rule)
        self._save_rules()
        return rule

    def remove_rule(self, pattern: str) -> bool:
        """删除规则"""
        for key in ["alwaysAllow", "alwaysDeny", "alwaysAsk"]:
            for i, rule in enumerate(self.rules.get(key, [])):
                if rule["pattern"] == pattern:
                    self.rules[key].pop(i)
                    self._save_rules()
                    return True
        return False

    def list_rules(self, behavior: Optional[str] = None) -> Dict[str, List[Dict]]:
        """列出规则"""
        if behavior:
            key_map = {"allow": "alwaysAllow", "deny": "alwaysDeny", "ask": "alwaysAsk"}
            key = key_map.get(behavior)
            if key:
                return {key: self.rules.get(key, [])}
        return self.rules

    def _match_pattern(self, pattern: str, query: str) -> bool:
        """通配符模式匹配"""
        # 转义特殊字符，* 转为 .*
        escaped = re.escape(pattern).replace(r'\*', '.*')
        regex = re.compile('^' + escaped + '$', re.IGNORECASE)
        return bool(regex.match(query))


# ==================== CLI 函数 ====================

def perm_check(tool: str, action: str):
    """CLI: 检查权限"""
    engine = PermissionEngine()
    result = engine.check(tool, action)
    icons = {"allow": "[ALLOW]", "deny": "[DENY]", "ask": "[ASK]"}
    icon = icons.get(result["decision"], "[?]")
    print(f"{icon} {tool}({action})")
    print(f"  原因: {result['reason']}")


def perm_add(behavior: str, pattern: str, source: str = "custom"):
    """CLI: 添加规则"""
    engine = PermissionEngine()
    result = engine.add_rule(behavior, pattern, source)
    if "error" in result:
        print(f"[ERROR] {result['error']}")
    else:
        print(f"[OK] 已添加规则: {behavior} -> {pattern}")


def perm_remove(pattern: str):
    """CLI: 删除规则"""
    engine = PermissionEngine()
    if engine.remove_rule(pattern):
        print(f"[OK] 已删除规则: {pattern}")
    else:
        print(f"[ERROR] 未找到规则: {pattern}")


def perm_list(behavior: Optional[str] = None):
    """CLI: 列出规则"""
    engine = PermissionEngine()
    rules = engine.list_rules(behavior)
    labels = {"alwaysAllow": "允许规则", "alwaysDeny": "拒绝规则", "alwaysAsk": "询问规则"}
    for key, label in labels.items():
        rule_list = rules.get(key, [])
        if rule_list:
            print(f"\n{label} ({len(rule_list)}):")
            for r in rule_list:
                print(f"  - {r['pattern']} ({r.get('source', '?')})")

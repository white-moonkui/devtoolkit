# -*- coding: utf-8 -*-
"""DevToolkit Session Capture — 会话捕获
从 Claude Code /skillify 移植
将工作过程转化为可复用技能
"""
import os
import re
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional

PROJECT_ROOT = Path.cwd()
CAPTURE_DIR = PROJECT_ROOT / ".devtoolkit" / "captures"


class SessionCapture:
    """会话捕获系统"""

    def __init__(self, project_root: Optional[Path] = None):
        self.project_root = project_root or PROJECT_ROOT
        self.capture_dir = self.project_root / ".devtoolkit" / "captures"
        self.capture_dir.mkdir(parents=True, exist_ok=True)

    def _slug(self, text: str) -> str:
        text = re.sub(r'[^\w\u4e00-\u9fff\s-]', '', text)
        return text.replace(" ", "_").replace("-", "_")[:50]

    def capture_process(self, session_log: str, skill_name: str,
                        description: str, when_to_use: str) -> Dict[str, Any]:
        """从会话日志捕获技能

        Args:
            session_log: 会话日志文件路径或内容
            skill_name: 技能名称
            description: 技能描述
            when_to_use: 触发条件

        Returns:
            技能信息
        """
        # 解析会话日志
        if os.path.exists(session_log):
            with open(session_log, 'r', encoding='utf-8') as f:
                content = f.read()
        else:
            content = session_log

        steps = self._extract_steps(content)
        skill_content = self._generate_skill_md(skill_name, description, when_to_use, steps)

        # 保存为技能
        from devtoolkit.core.skills import SkillLoader
        loader = SkillLoader(self.project_root)
        result = loader.create(skill_name, description, when_to_use, skill_content)

        return {
            "skill": result,
            "steps_extracted": len(steps),
            "steps": steps[:5],
        }

    def _extract_steps(self, content: str) -> List[Dict[str, str]]:
        """从会话内容提取步骤"""
        steps = []

        # 模式 1: 编号步骤 (1. xxx, 2. xxx)
        for m in re.finditer(r'(?:^|\n)\s*(\d+)[.、)\s]+([^\n]+)', content):
            steps.append({
                "number": int(m.group(1)),
                "description": m.group(2).strip(),
            })

        # 模式 2: 代码块中的命令
        code_blocks = re.findall(r'```(?:bash|sh|cmd)?\n(.*?)```', content, re.DOTALL)
        for block in code_blocks:
            for line in block.strip().split("\n"):
                line = line.strip()
                if line and not line.startswith("#"):
                    steps.append({
                        "number": len(steps) + 1,
                        "description": f"执行: {line[:100]}",
                        "command": line,
                    })

        # 模式 3: 标题作为步骤
        for m in re.finditer(r'^#{1,3}\s+(.+)$', content, re.MULTILINE):
            steps.append({
                "number": len(steps) + 1,
                "description": m.group(1).strip(),
            })

        # 去重
        seen = set()
        unique_steps = []
        for s in steps:
            key = s["description"][:50]
            if key not in seen:
                seen.add(key)
                unique_steps.append(s)

        return unique_steps

    def _generate_skill_md(self, name: str, description: str,
                           when_to_use: str, steps: List[Dict]) -> str:
        """生成 SKILL.md 内容"""
        lines = [
            f"# {name}",
            "",
            f"{description}",
            "",
            "## 执行步骤",
            "",
        ]

        for step in steps:
            lines.append(f"### 步骤 {step['number']}: {step['description']}")
            if "command" in step:
                lines.append(f"```bash")
                lines.append(step["command"])
                lines.append(f"```")
            lines.append("")

        lines.extend([
            "## 注意事项",
            "- 根据实际情况调整参数",
            "- 确保环境配置正确",
        ])

        return "\n".join(lines)

    def interactive_capture(self, goal: str) -> Dict[str, Any]:
        """交互式会话捕获

        通过问答方式捕获工作过程
        """
        print(f"\n=== 会话捕获: {goal} ===\n")
        print("请描述你完成这个任务的步骤 (每行一个步骤，空行结束):")

        steps = []
        step_num = 1
        while True:
            try:
                line = input(f"步骤 {step_num}: ")
            except (EOFError, KeyboardInterrupt):
                break
            if not line.strip():
                break
            steps.append({"number": step_num, "description": line.strip()})
            step_num += 1

        if not steps:
            return {"error": "未输入任何步骤"}

        skill_name = self._slug(goal)
        skill_content = self._generate_skill_md(goal, goal, f"当需要{goal}时", steps)

        from devtoolkit.core.skills import SkillLoader
        loader = SkillLoader(self.project_root)
        result = loader.create(skill_name, goal, f"当需要{goal}时", skill_content)

        return {
            "skill": result,
            "steps_captured": len(steps),
        }


# ==================== CLI 函数 ====================

def capture_from_file(session_file: str, name: str, description: str, when_to_use: str):
    """CLI: 从文件捕获"""
    sc = SessionCapture()
    result = sc.capture_process(session_file, name, description, when_to_use)
    if "error" in result:
        print(f"[ERROR] {result['error']}")
    else:
        print(f"[OK] 已捕获 {result['steps_extracted']} 个步骤")
        print(f"  技能: {result['skill']['name']}")
        print(f"  文件: {result['skill']['path']}")


def capture_interactive(goal: str):
    """CLI: 交互式捕获"""
    sc = SessionCapture()
    result = sc.interactive_capture(goal)
    if "error" in result:
        print(f"[ERROR] {result['error']}")
    else:
        print(f"\n[OK] 已捕获 {result['steps_captured']} 个步骤")
        print(f"  技能: {result['skill']['name']}")

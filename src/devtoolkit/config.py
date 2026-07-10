# -*- coding: utf-8 -*-
"""DevToolkit Config — 统一配置"""
import os
import json
from pathlib import Path
from typing import Dict, Any, Optional

# 动态推断项目根目录: devtoolkit/src/devtoolkit/../../../ = 项目根
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
CONFIG_FILE = PROJECT_ROOT / ".devtoolkit" / "config.json"

DEFAULTS = {
    "ai": {
        "provider": "auto",  # auto/openai/deepseek/ollama/local
        "model": "",
        "api_key": "",
        "base_url": "",
    },
    "memory": {
        "enabled": True,
        "max_memories": 200,
        "compact_after_days": 30,
    },
    "test": {
        "default_framework": "auto",
        "coverage_threshold": 80,
        "parallel_workers": 4,
    },
    "review": {
        "default_dimensions": ["reuse", "quality", "efficiency"],
        "max_files": 20,
    },
    "permissions": {
        "strict_mode": False,
    },
}


class DevToolkitConfig:
    """统一配置管理"""

    def __init__(self, project_root: Optional[Path] = None):
        self.project_root = project_root or PROJECT_ROOT
        self.config_file = self.project_root / ".devtoolkit" / "config.json"
        self.config = self._load()

    def _load(self) -> Dict[str, Any]:
        """加载配置"""
        config = dict(DEFAULTS)
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    user_config = json.load(f)
                # 深度合并
                self._merge(config, user_config)
            except:
                pass
        # 环境变量覆盖
        self._apply_env_overrides(config)
        return config

    def _merge(self, base: Dict, override: Dict):
        """深度合并"""
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._merge(base[key], value)
            else:
                base[key] = value

    def _apply_env_overrides(self, config: Dict):
        """环境变量覆盖"""
        if os.environ.get("OPENAI_API_KEY"):
            config["ai"]["provider"] = "openai"
            config["ai"]["api_key"] = os.environ["OPENAI_API_KEY"]
        if os.environ.get("DEEPSEEK_API_KEY"):
            config["ai"]["provider"] = "deepseek"
            config["ai"]["api_key"] = os.environ["DEEPSEEK_API_KEY"]
        if os.environ.get("OLLAMA_BASE_URL"):
            config["ai"]["provider"] = "ollama"
            config["ai"]["base_url"] = os.environ["OLLAMA_BASE_URL"]

    def get(self, *keys: str, default=None) -> Any:
        """获取配置值"""
        current = self.config
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return default
        return current

    def set(self, *keys: str, value: Any):
        """设置配置值"""
        current = self.config
        for key in keys[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]
        current[keys[-1]] = value
        self._save()

    def _save(self):
        """保存配置"""
        self.config_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(self.config, f, ensure_ascii=False, indent=2)

    def reset(self):
        """重置为默认配置"""
        self.config = dict(DEFAULTS)
        self._apply_env_overrides(self.config)
        self._save()

    def show(self) -> str:
        """显示配置"""
        lines = ["DevToolkit 配置:", ""]
        self._print_config(lines, self.config, indent=0)
        return "\n".join(lines)

    def _print_config(self, lines, config, indent=0):
        prefix = "  " * indent
        for key, value in config.items():
            if isinstance(value, dict):
                lines.append(f"{prefix}{key}:")
                self._print_config(lines, value, indent + 1)
            else:
                # 隐藏 API 密钥
                display = "***" + str(value)[-4:] if "key" in key.lower() and value else value
                lines.append(f"{prefix}{key}: {display}")


# ==================== CLI 函数 ====================

def config_show():
    """CLI: 显示配置"""
    cfg = DevToolkitConfig()
    print(cfg.show())


def config_set(key_path: str, value: str):
    """CLI: 设置配置"""
    cfg = DevToolkitConfig()
    keys = key_path.split(".")
    # 尝试类型转换
    if value.lower() == "true":
        value = True
    elif value.lower() == "false":
        value = False
    elif value.isdigit():
        value = int(value)
    cfg.set(*keys, value=value)
    print(f"[OK] {key_path} = {value}")


def config_reset():
    """CLI: 重置配置"""
    cfg = DevToolkitConfig()
    cfg.reset()
    print("[OK] 配置已重置为默认值")

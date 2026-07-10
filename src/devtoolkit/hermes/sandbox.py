# -*- coding: utf-8 -*-
"""DevToolkit Hermes Sandbox — Docker沙箱执行

整合自sisyphus-modules的Docker沙箱：
- 隔离执行
- 资源限制
- 双模式（安全/性能）
- 自动清理
"""

import json
import subprocess
import time
from pathlib import Path
from typing import Dict, Optional
from enum import Enum

# ==================== 配置 ====================
# 动态推断项目根目录: devtoolkit/src/devtoolkit/hermes/../../../../ = 项目根
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent.parent
DEFAULT_IMAGE = "sisyphus/sandbox:latest"
DEFAULT_LIMITS = {"cpus": "1", "memory": "512m", "disk_size": "50m", "pids": 100}


# ==================== 数据类 ====================

class ExecutionMode(Enum):
    """执行模式"""
    SAFE = "safe"
    PERFORMANCE = "performance"


class ExecutionResult:
    """执行结果"""
    def __init__(self, success: bool, stdout: str, stderr: str, 
                 exit_code: int, duration: float, error: str = ""):
        self.success = success
        self.stdout = stdout
        self.stderr = stderr
        self.exit_code = exit_code
        self.duration = duration
        self.error = error
    
    def to_dict(self) -> Dict:
        return {
            "success": self.success,
            "stdout": self.stdout[:500] if self.stdout else "",
            "stderr": self.stderr[:500] if self.stderr else "",
            "exit_code": self.exit_code,
            "duration": self.duration,
            "error": self.error
        }


class ExecutionConfig:
    """执行配置"""
    def __init__(self, mode: ExecutionMode = ExecutionMode.SAFE,
                 image: str = DEFAULT_IMAGE, cpus: str = "1",
                 memory: str = "512m", network_allowed: bool = False,
                 timeout: int = 60):
        self.mode = mode
        self.image = image
        self.cpus = cpus
        self.memory = memory
        self.network_allowed = network_allowed
        self.timeout = timeout


# ==================== 沙箱核心 ====================

class DockerSandbox:
    """Docker沙箱执行器"""
    
    def __init__(self, image: str = None):
        self.image = image or DEFAULT_IMAGE
        self._ensure_image()
    
    def _ensure_image(self):
        """确保镜像存在"""
        try:
            result = subprocess.run(
                ["docker", "image", "inspect", self.image],
                capture_output=True,
                timeout=5
            )
            if result.returncode != 0:
                self._build_default_image()
        except FileNotFoundError:
            self.image = None
    
    def _build_default_image(self):
        """构建默认沙箱镜像"""
        dockerfile = """
FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends \\
    git curl wget vim procps \\
    && rm -rf /var/lib/apt/lists/*
RUN mkdir -p /workspace
WORKDIR /workspace
ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8
CMD ["python", "-i"]
"""
        try:
            with open("/tmp/Dockerfile", 'w', encoding='utf-8') as f:
                f.write(dockerfile)
            subprocess.run(
                ["docker", "build", "-t", self.image, "-f", "/tmp/Dockerfile", "."],
                capture_output=True,
                timeout=300
            )
        except Exception:
            pass
    
    def _build_command(self, config: ExecutionConfig) -> list:
        """构建docker run命令"""
        cmd = ["docker", "run", "--rm"]
        cmd.extend(["--cpus", config.cpus])
        cmd.extend(["--memory", config.memory])
        if not config.network_allowed:
            cmd.append("--network=none")
        cmd.extend(["--stop-timeout", str(config.timeout)])
        cmd.extend(["--entrypoint", "/bin/sh"])
        cmd.append(self.image)
        return cmd
    
    def execute(self, commands: str, config: ExecutionConfig = None,
                env_vars: Dict[str, str] = None) -> ExecutionResult:
        """执行命令"""
        if config is None:
            config = ExecutionConfig()
        
        if config.mode == ExecutionMode.PERFORMANCE:
            return self._execute_direct(commands, config)
        
        return self._execute_sandbox(commands, config, env_vars)
    
    def _execute_direct(self, commands: str, config: ExecutionConfig) -> ExecutionResult:
        """直接执行"""
        start = time.time()
        try:
            result = subprocess.run(
                commands,
                shell=True,
                capture_output=True,
                text=True,
                timeout=config.timeout
            )
            duration = time.time() - start
            return ExecutionResult(
                success=result.returncode == 0,
                stdout=result.stdout,
                stderr=result.stderr,
                exit_code=result.returncode,
                duration=duration
            )
        except subprocess.TimeoutExpired:
            return ExecutionResult(
                success=False,
                stdout="",
                stderr=f"Timeout after {config.timeout}s",
                exit_code=-1,
                duration=config.timeout,
                error="timeout"
            )
        except Exception as e:
            return ExecutionResult(
                success=False,
                stdout="",
                stderr=str(e),
                exit_code=-1,
                duration=0,
                error=str(e)
            )
    
    def _execute_sandbox(self, commands: str, config: ExecutionConfig,
                         env_vars: Dict[str, str] = None) -> ExecutionResult:
        """沙箱执行"""
        start = time.time()
        
        if not self.image:
            return self._execute_direct(commands, config)
        
        cmd = self._build_command(config)
        
        if env_vars:
            for k, v in env_vars.items():
                cmd.extend(["-e", f"{k}={v}"])
        
        cmd.extend(["-c", commands])
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=config.timeout + 10
            )
            duration = time.time() - start
            return ExecutionResult(
                success=result.returncode == 0,
                stdout=result.stdout,
                stderr=result.stderr,
                exit_code=result.returncode,
                duration=duration
            )
        except subprocess.TimeoutExpired:
            return ExecutionResult(
                success=False,
                stdout="",
                stderr=f"Sandbox timeout",
                exit_code=-1,
                duration=config.timeout,
                error="timeout"
            )
        except FileNotFoundError:
            return self._execute_direct(commands, config)
        except Exception as e:
            return ExecutionResult(
                success=False,
                stdout="",
                stderr=str(e),
                exit_code=-1,
                duration=0,
                error=str(e)
            )
    
    def check_available(self) -> Dict[str, bool]:
        """检查沙箱可用性"""
        checks = {"docker_installed": False, "image_exists": False, "can_execute": False}
        
        try:
            result = subprocess.run(["docker", "--version"], capture_output=True, timeout=5)
            checks["docker_installed"] = result.returncode == 0
        except:
            pass
        
        if checks["docker_installed"]:
            try:
                result = subprocess.run(
                    ["docker", "image", "inspect", self.image],
                    capture_output=True,
                    timeout=5
                )
                checks["image_exists"] = result.returncode == 0
            except:
                pass
        
        if checks["image_exists"]:
            try:
                result = self.execute("echo hello", ExecutionConfig())
                checks["can_execute"] = result.success
            except:
                pass
        
        return checks


# ==================== 全局实例 ====================
_default_sandbox = None

def get_sandbox(image: str = None) -> DockerSandbox:
    global _default_sandbox
    if _default_sandbox is None:
        _default_sandbox = DockerSandbox(image)
    return _default_sandbox


# ==================== CLI兼容函数 ====================

def execute_sandbox(commands: str, safe_mode: bool = True) -> ExecutionResult:
    """便捷执行"""
    sandbox = get_sandbox()
    config = ExecutionConfig(
        mode=ExecutionMode.SAFE if safe_mode else ExecutionMode.PERFORMANCE
    )
    return sandbox.execute(commands, config)

def check_sandbox_status() -> Dict[str, bool]:
    """检查状态"""
    return get_sandbox().check_available()


__all__ = [
    "ExecutionMode",
    "ExecutionResult", 
    "ExecutionConfig",
    "DockerSandbox",
    "get_sandbox",
    "execute_sandbox",
    "check_sandbox_status",
]
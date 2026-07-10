# -*- coding: utf-8 -*-
"""测试执行器 - Test Runner (增强版)
基于GitHub热门项目优化:
- Playwright/Cypress/Selenium E2E支持
- Jest/Vitest JS测试支持
- CI/CD集成 (GitHub Actions)
- 多框架并行执行
"""
import subprocess
import json
import os
from pathlib import Path
from typing import List, Optional, Dict, Any
import xml.etree.ElementTree as ET


class TestRunner:
    """自动化测试执行器 - 支持多框架"""
    
    def __init__(self, project_root: Optional[str] = None):
        self.project_root = Path(project_root) if project_root else Path.cwd()
        self.last_result: Optional[Dict[str, Any]] = None
    
    # ==================== Python测试 ====================
    
    def run_pytest(
        self,
        pattern: str = "test_*.py",
        verbose: bool = True,
        parallel: bool = False,
        capture: str = "no",
        coverage: bool = False,
        markers: Optional[List[str]] = None,
        kwargs: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """执行pytest测试"""
        cmd = ["pytest", pattern]
        
        if verbose:
            cmd.append("-v")
        
        if parallel:
            # 自动检测CPU核心数
            cmd.extend(["-n", "auto"])
        
        if capture != "no":
            cmd.append(f"--capture={capture}")
        
        if coverage:
            cmd.extend(["--cov", str(self.project_root)])
            cmd.extend(["--cov-report", "json", "--cov-report", "term"])
        
        if markers:
            for marker in markers:
                cmd.extend(["-m", marker])
        
        if kwargs:
            for k, v in kwargs.items():
                if isinstance(v, bool):
                    if v:
                        cmd.append(f"--{k}")
                else:
                    cmd.append(f"--{k}={v}")
        
        result = subprocess.run(
            cmd,
            cwd=self.project_root,
            capture_output=True,
            text=True
        )
        
        self.last_result = {
            "framework": "pytest",
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "cmd": " ".join(cmd)
        }
        
        return self.last_result
    
    def run_unittest(self, pattern: str = "test_*.py") -> Dict[str, Any]:
        """执行unittest测试"""
        cmd = ["python", "-m", "unittest", "discover", "-s", ".", "-p", pattern]
        
        result = subprocess.run(
            cmd,
            cwd=self.project_root,
            capture_output=True,
            text=True
        )
        
        self.last_result = {
            "framework": "unittest",
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr
        }
        
        return self.last_result
    
    # ==================== JavaScript/TypeScript测试 ====================
    
    def run_jest(
        self,
        pattern: str = "*.test.js",
        coverage: bool = False,
        watch: bool = False,
        verbose: bool = True
    ) -> Dict[str, Any]:
        """执行Jest测试 (参考: facebook/jest - 95k stars)"""
        cmd = ["npx", "jest"]
        
        if verbose:
            cmd.append("--verbose")
        
        if coverage:
            cmd.append("--coverage")
        
        if watch:
            cmd.append("--watch")
        
        cmd.append(pattern)
        
        result = subprocess.run(
            cmd,
            cwd=self.project_root,
            capture_output=True,
            text=True
        )
        
        self.last_result = {
            "framework": "jest",
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr
        }
        
        return self.last_result
    
    def run_vitest(
        self,
        pattern: str = "*.test.ts",
        coverage: bool = False,
        run: bool = True
    ) -> Dict[str, Any]:
        """执行Vitest测试"""
        cmd = ["npx", "vitest"]
        
        if run:
            cmd.append("run")
        
        if coverage:
            cmd.extend(["--coverage", "v8"])
        
        result = subprocess.run(
            cmd,
            cwd=self.project_root,
            capture_output=True,
            text=True
        )
        
        self.last_result = {
            "framework": "vitest",
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr
        }
        
        return self.last_result
    
    # ==================== E2E测试 ====================
    
    def run_playwright(
        self,
        pattern: str = "*.spec.ts",
        headed: bool = False,
        workers: int = 1,
        grep: Optional[str] = None
    ) -> Dict[str, Any]:
        """执行Playwright测试 (参考: microsoft/playwright - 95k stars)"""
        cmd = ["npx", "playwright", "test"]
        
        if not headed:
            cmd.append("--headed=false")
        
        cmd.extend(["--workers", str(workers)])
        
        if grep:
            cmd.extend(["--grep", grep])
        
        cmd.append(pattern)
        
        result = subprocess.run(
            cmd,
            cwd=self.project_root,
            capture_output=True,
            text=True
        )
        
        self.last_result = {
            "framework": "playwright",
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr
        }
        
        return self.last_result
    
    def run_cypress(
        self,
        spec: Optional[str] = None,
        headed: bool = False,
        record: bool = False,
        key: Optional[str] = None
    ) -> Dict[str, Any]:
        """执行Cypress测试 (参考: cypress-io/cypress - 49k stars)"""
        cmd = ["npx", "cypress", "run"]
        
        if headed:
            cmd.append("--headed")
        
        if spec:
            cmd.extend(["--spec", spec])
        
        if record:
            cmd.append("--record")
            if key:
                cmd.extend(["--key", key])
        
        result = subprocess.run(
            cmd,
            cwd=self.project_root,
            capture_output=True,
            text=True
        )
        
        self.last_result = {
            "framework": "cypress",
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr
        }
        
        return self.last_result
    
    def run_selenium(
        self,
        test_file: Optional[str] = None,
        browser: str = "chrome"
    ) -> Dict[str, Any]:
        """执行Selenium测试 (参考: SeleniumHQ/selenium - 34k stars)"""
        # Selenium通常通过pytest运行
        cmd = ["pytest"]
        
        if test_file:
            cmd.append(test_file)
        
        cmd.extend(["--browser", browser])
        
        result = subprocess.run(
            cmd,
            cwd=self.project_root,
            capture_output=True,
            text=True
        )
        
        self.last_result = {
            "framework": "selenium",
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr
        }
        
        return self.last_result
    
    # ==================== 统一执行入口 ====================
    
    def run(
        self,
        framework: str = "auto",
        pattern: str = "test_*.py",
        **kwargs
    ) -> Dict[str, Any]:
        """统一测试执行入口
        
        Args:
            framework: auto/pytest/jest/playwright/cypress
            pattern: 测试文件模式
            **kwargs: 其他参数
        """
        # 自动检测框架
        if framework == "auto":
            framework = self.detect_framework()
        
        if framework == "pytest":
            return self.run_pytest(pattern, **kwargs)
        elif framework == "unittest":
            return self.run_unittest(pattern)
        elif framework == "jest":
            return self.run_jest(pattern, **kwargs)
        elif framework == "vitest":
            return self.run_vitest(pattern, **kwargs)
        elif framework == "playwright":
            return self.run_playwright(pattern, **kwargs)
        elif framework == "cypress":
            return self.run_cypress(**kwargs)
        elif framework == "selenium":
            return self.run_selenium(pattern, **kwargs)
        else:
            return {"error": f"Unknown framework: {framework}"}
    
    def detect_framework(self) -> str:
        """自动检测测试框架"""
        # 检查package.json
        pkg_file = self.project_root / "package.json"
        if pkg_file.exists():
            with open(pkg_file, 'r', encoding='utf-8') as f:
                pkg = json.load(f)
                deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
                
                if "playwright" in deps:
                    return "playwright"
                elif "cypress" in deps:
                    return "cypress"
                elif "jest" in deps:
                    return "jest"
                elif "vitest" in deps:
                    return "vitest"
        
        # 检查Python测试
        if (self.project_root / "pytest.ini").exists() or (self.project_root / "setup.cfg").exists():
            return "pytest"
        
        # 默认pytest
        return "pytest"
    
    # ==================== 覆盖率 ====================
    
    def get_coverage_report(self, json_path: Optional[str] = None) -> Dict[str, Any]:
        """获取覆盖率报告"""
        if json_path is None:
            json_path = str(self.project_root / "coverage.json")
        
        if not os.path.exists(json_path):
            return {"error": "Coverage report not found"}
        
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                coverage_data = json.load(f)
            
            totals = coverage_data.get("totals", {})
            return {
                "lines_covered": totals.get("num_lines_covered", 0),
                "lines_total": totals.get("num_lines", 0),
                "line_rate": totals.get("percent_covered", 0),
                "branches_covered": totals.get("num_branches_covered", 0),
                "branches_total": totals.get("num_branches", 0),
                "branch_rate": totals.get("percent_branches_covered", 0),
                "files": list(coverage_data.get("files", {}).keys())
            }
        except Exception as e:
            return {"error": str(e)}
    
    def get_js_coverage(self) -> Dict[str, Any]:
        """获取JS覆盖率 (nyc/Istanbul)"""
        coverage_file = self.project_root / "coverage" / "coverage-summary.json"
        
        if not coverage_file.exists():
            # 尝试其他位置
            coverage_file = self.project_root / "coverage" / "lcov-report" / "index.html"
            if not coverage_file.exists():
                return {"error": "JS coverage report not found"}
        
        # 读取JSON格式
        json_file = self.project_root / "coverage" / "coverage-summary.json"
        if json_file.exists():
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            total = data.get("total", {})
            return {
                "lines": total.get("lines", {}),
                "statements": total.get("statements", {}),
                "functions": total.get("functions", {}),
                "branches": total.get("branches", {})
            }
        
        return {"error": "Unable to parse coverage"}
    
    # ==================== 测试结果解析 ====================
    
    def filter_tests(self, keyword: str) -> List[str]:
        """过滤测试用例"""
        if not self.last_result:
            return []
        
        stdout = self.last_result.get("stdout", "")
        lines = stdout.split("\n")
        
        filtered = []
        for line in lines:
            if keyword.lower() in line.lower() and ("::" in line or "test_" in line or "✓" in line or "✗" in line):
                filtered.append(line.strip())
        
        return filtered
    
    def get_failed_tests(self) -> List[str]:
        """获取失败的测试列表"""
        if not self.last_result:
            return []
        
        stdout = self.last_result.get("stdout", "")
        lines = stdout.split("\n")
        
        failed = []
        for line in lines:
            if any(x in line for x in ["FAILED", "✗", "FAIL", "Error:", "AssertionError"]):
                failed.append(line.strip())
        
        return failed
    
    def parse_junit_xml(self, xml_path: str) -> Dict[str, Any]:
        """解析JUnit XML报告"""
        if not os.path.exists(xml_path):
            return {"error": "JUnit XML not found"}
        
        try:
            tree = ET.parse(xml_path)
            root = tree.getroot()
            
            testsuite = root.attrib
            return {
                "name": testsuite.get("name", ""),
                "tests": int(testsuite.get("tests", 0)),
                "failures": int(testsuite.get("failures", 0)),
                "errors": int(testsuite.get("errors", 0)),
                "skipped": int(testsuite.get("skipped", 0)),
                "time": float(testsuite.get("time", 0))
            }
        except Exception as e:
            return {"error": str(e)}
    
    # ==================== CI/CD集成 ====================
    
    def generate_github_actions_workflow(self) -> str:
        """生成GitHub Actions工作流 (参考: GitHub Actions官方文档)"""
        framework = self.detect_framework()
        
        if framework == "pytest":
            return self._generate_pytest_workflow()
        elif framework == "jest":
            return self._generate_jest_workflow()
        elif framework == "playwright":
            return self._generate_playwright_workflow()
        elif framework == "cypress":
            return self._generate_cypress_workflow()
        else:
            return self._generate_pytest_workflow()
    
    def _generate_pytest_workflow(self) -> str:
        return """name: Python Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          pip install pytest pytest-cov pytest-xdist
      - name: Run tests
        run: pytest --cov=. --cov-report=xml
      - name: Upload coverage
        uses: codecov/codecov-action@v4
"""
    
    def _generate_jest_workflow(self) -> str:
        return """name: JavaScript Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Use Node.js
        uses: actions/setup-node@v4
        with:
          node-version: '20'
      - name: Install dependencies
        run: npm ci
      - name: Run tests
        run: npm test -- --coverage
      - name: Upload coverage
        uses: codecov/codecov-action@v4
"""
    
    def _generate_playwright_workflow(self) -> str:
        return """name: Playwright Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: '20'
      - name: Install dependencies
        run: npm ci
      - name: Install Playwright Browsers
        run: npx playwright install --with-deps
      - name: Run Playwright tests
        run: npx playwright test
"""
    
    def _generate_cypress_workflow(self) -> str:
        return """name: Cypress Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    container:
      image: cypress/browsers:latest
    steps:
      - uses: actions/checkout@v4
      - name: Install dependencies
        run: npm ci
      - name: Run Cypress tests
        uses: cypress-io/github-action@v6
        with:
          browser: chrome
"""


# CLI函数
def run_tests(
    pattern: str = "test_*.py",
    framework: str = "auto",
    parallel: bool = False,
    coverage: bool = False,
    verbose: bool = True,
    ci: bool = False,
    auto_record: bool = True  # 新增: 自动记录失败测试
):
    """CLI测试执行"""
    runner = TestRunner()
    
    print(f"检测框架: {runner.detect_framework()}")
    print(f"执行模式: {framework if framework != 'auto' else 'auto (将自动检测)'}")
    print("-" * 40)
    
    result = runner.run(
        framework=framework if framework != "auto" else "auto",
        pattern=pattern,
        parallel=parallel,
        coverage=coverage,
        verbose=verbose
    )
    
    if "error" in result:
        print(f"错误: {result['error']}")
        return
    
    print(result.get("stdout", ""))
    if result.get("stderr"):
        print("STDERR:", result["stderr"])
    
    if result["returncode"] == 0:
        print("\n✅ 所有测试通过!")
    else:
        print(f"\n❌ 测试失败 (退出码: {result['returncode']})")
        failed = runner.get_failed_tests()
        if failed:
            print("\n失败测试:")
            for f in failed[:10]:
                print(f"  - {f}")
        
        # 自动记录失败测试
        if auto_record:
            print("\n📝 自动记录失败测试...")
            try:
                from devtoolkit.test_evolution import TestEvolution
                evolution = TestEvolution()
                
                for test_name in failed[:20]:  # 最多记录20个
                    # 解析测试名
                    test_name_clean = test_name.split("::")[-1].strip() if "::" in test_name else test_name.strip()
                    if test_name_clean:
                        evolution.record_failure(
                            test_name=test_name_clean,
                            error_message="测试执行失败",
                            error_type="test_failure",
                            stack_trace=result.get("stderr", "")[:500]
                        )
                print("✅ 失败测试已记录到Evolution系统")
            except Exception as e:
                print(f"⚠️  自动记录失败: {e}")
def run_tests(
    pattern: str = "test_*.py",
    framework: str = "auto",
    parallel: bool = False,
    coverage: bool = False,
    verbose: bool = True,
    ci: bool = False
):
    """CLI测试执行"""
    runner = TestRunner()
    
    print(f"检测框架: {runner.detect_framework()}")
    print(f"执行模式: {framework if framework != 'auto' else 'auto (将自动检测)'}")
    print("-" * 40)
    
    result = runner.run(
        framework=framework if framework != "auto" else "auto",
        pattern=pattern,
        parallel=parallel,
        coverage=coverage,
        verbose=verbose
    )
    
    if "error" in result:
        print(f"错误: {result['error']}")
        return
    
    print(result.get("stdout", ""))
    if result.get("stderr"):
        print("STDERR:", result["stderr"])
    
    if result["returncode"] == 0:
        print("\n✅ 所有测试通过!")
    else:
        print(f"\n❌ 测试失败 (退出码: {result['returncode']})")
        failed = runner.get_failed_tests()
        if failed:
            print("\n失败测试:")
            for f in failed[:10]:
                print(f"  - {f}")
    
    if coverage and result["returncode"] == 0:
        if result.get("framework") in ["pytest"]:
            cov = runner.get_coverage_report()
            if "error" not in cov:
                print(f"\n覆盖率: {cov['line_rate']:.1f}% ({cov['lines_covered']}/{cov['lines_total']} 行)")
        elif result.get("framework") in ["jest", "playwright"]:
            cov = runner.get_js_coverage()
            if "error" not in cov:
                lines = cov.get("lines", {})
                print(f"\n覆盖率: {lines.get('pct', 0)}%")
    
    if ci:
        print("\n生成GitHub Actions工作流...")
        workflow = runner.generate_github_actions_workflow()
        print(workflow)
        # 可以保存到文件
    
    return result


# ============================================================
# 错误恢复引擎 (从 Claude Code query.ts recovery paths 移植)
# ============================================================

class RecoveryEngine:
    """错误恢复引擎

    测试/AI 失败时的自动恢复路径:
    1. 上下文不足 → 压缩 → 重试
    2. 输出截断 → 增加限制 → 重试
    3. 服务不可用 → 重试 (3次) → 降级到本地规则
    4. 模型降级 → 高级 → 中级 → 基础 → 本地规则
    """

    def __init__(self, max_retries=3, retry_delay=5):
        self.max_retries = max_retries
        self.retry_delay = retry_delay  # seconds

    def execute_with_recovery(self, fn, context=None):
        """带恢复机制的执行

        Args:
            fn: 要执行的函数 (接受 context 参数)
            context: 上下文信息

        Returns:
            执行结果
        """
        context = context or {}
        last_error = None

        for attempt in range(1, self.max_retries + 1):
            try:
                return fn(context)
            except Exception as error:
                last_error = error
                recovery = self._get_recovery_path(error, attempt)

                if recovery["action"] == "retry":
                    print(f"  [Recovery] 第 {attempt} 次失败: {recovery['reason']}")
                    print(f"  [Recovery] {recovery['delay']}s 后重试...")
                    import time
                    time.sleep(recovery["delay"])
                    if recovery.get("transform"):
                        recovery["transform"](context)
                    continue

                if recovery["action"] == "degrade":
                    print(f"  [Recovery] 降级到 {recovery['target']}")
                    return recovery["fallback"](context)

                if recovery["action"] == "abort":
                    print(f"  [Recovery] 无法恢复: {recovery['reason']}")
                    raise error

        # 所有重试失败
        print(f"  [Recovery] 所有重试失败，最后错误: {last_error}")
        raise last_error

    def _get_recovery_path(self, error, attempt):
        """获取恢复路径"""
        msg = str(error).lower()

        # 上下文不足
        if "context" in msg or "token" in msg or "too long" in msg:
            return {
                "action": "retry",
                "reason": "上下文不足，执行压缩",
                "delay": 1,
                "transform": lambda ctx: ctx.update({"compact": True, "max_history": max(1, ctx.get("max_history", 5) - 1)}),
            }

        # 输出截断
        if "max_output" in msg or "truncated" in msg or "too long" in msg:
            return {
                "action": "retry",
                "reason": "输出被截断，增加限制",
                "delay": 2,
                "transform": lambda ctx: ctx.update({"split_task": True}),
            }

        # 服务不可用 / 超时
        if "unavailable" in msg or "timeout" in msg or "connection" in msg:
            if attempt < self.max_retries:
                return {
                    "action": "retry",
                    "reason": "服务不可用",
                    "delay": self.retry_delay * attempt,
                }
            return {
                "action": "degrade",
                "target": "本地规则引擎",
                "fallback": lambda ctx: {"status": "degraded", "message": "服务不可用，使用本地规则"},
            }

        # 未知错误
        if attempt < self.max_retries:
            return {
                "action": "retry",
                "reason": str(error)[:100],
                "delay": self.retry_delay,
            }
        return {
            "action": "abort",
            "reason": str(error)[:100],
        }


def run_with_recovery(test_fn, context=None, max_retries=3):
    """CLI: 带恢复机制运行测试"""
    engine = RecoveryEngine(max_retries=max_retries)
    try:
        result = engine.execute_with_recovery(test_fn, context)
        print("[OK] 执行成功")
        return result
    except Exception as e:
        print(f"[ERROR] 执行失败: {e}")
        return None

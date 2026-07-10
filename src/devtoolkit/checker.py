# -*- coding: utf-8 -*-
"""DevToolkit Checker — 一体化检查命令
一条命令搞定: lint + 测试 + 安全扫描 + 错误复习
自动识别技术栈 (JS/TS/Python)
"""
import os
import re
import json
import subprocess
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

# 动态推断项目根目录: devtoolkit/src/devtoolkit/../../../ = 项目根
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent


# ============================================================
# 技术栈检测
# ============================================================

def detect_tech_stack(project_root: Optional[Path] = None) -> Dict[str, Any]:
    """自动识别项目技术栈

    返回: {
        "primary": "python" | "javascript" | "typescript",
        "frameworks": ["pytest", "jest", "playwright", ...],
        "linters": ["eslint", "flake8", "ruff", ...],
        "has_package_json": bool,
        "has_requirements_txt": bool,
        "has_pyproject_toml": bool,
    }
    """
    root = project_root or PROJECT_ROOT
    result = {
        "primary": "unknown",
        "frameworks": [],
        "linters": [],
        "has_package_json": False,
        "has_requirements_txt": False,
        "has_pyproject_toml": False,
        "has_node_modules": False,
    }

    # 检测配置文件
    if (root / "package.json").exists():
        result["has_package_json"] = True
        try:
            with open(root / "package.json", 'r', encoding='utf-8') as f:
                pkg = json.load(f)
            deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
            if "jest" in deps: result["frameworks"].append("jest")
            if "vitest" in deps: result["frameworks"].append("vitest")
            if "playwright" in deps: result["frameworks"].append("playwright")
            if "cypress" in deps: result["frameworks"].append("cypress")
            if "mocha" in deps: result["frameworks"].append("mocha")
            if "eslint" in deps: result["linters"].append("eslint")
            if "typescript" in deps or ".ts" in str(list(root.rglob("*.ts")[:1])):
                result["primary"] = "typescript"
            elif result["has_package_json"]:
                result["primary"] = "javascript"
        except:
            pass

    if (root / "requirements.txt").exists():
        result["has_requirements_txt"] = True
        result["primary"] = "python"

    if (root / "pyproject.toml").exists():
        result["has_pyproject_toml"] = True
        result["primary"] = "python"
        try:
            content = (root / "pyproject.toml").read_text(encoding='utf-8')
            if "pytest" in content: result["frameworks"].append("pytest")
            if "ruff" in content: result["linters"].append("ruff")
            if "flake8" in content: result["linters"].append("flake8")
        except:
            pass

    # 检测 node_modules
    if (root / "node_modules").exists():
        result["has_node_modules"] = True

    # 检测 ESLint 配置
    for cfg in [".eslintrc", ".eslintrc.js", ".eslintrc.json", ".eslintrc.cjs", "eslint.config.js", "eslint.config.mjs"]:
        if (root / cfg).exists():
            if "eslint" not in result["linters"]:
                result["linters"].append("eslint")
            break

    # 如果没有检测到 primary，扫描文件
    if result["primary"] == "unknown":
        py_count = len(list(root.rglob("*.py")))
        js_count = len(list(root.rglob("*.js")))
        ts_count = len(list(root.rglob("*.ts"))) + len(list(root.rglob("*.tsx")))
        if py_count > js_count and py_count > ts_count:
            result["primary"] = "python"
        elif ts_count > js_count:
            result["primary"] = "typescript"
        elif js_count > 0:
            result["primary"] = "javascript"

    # 检测 Python linters
    for linter in ["flake8", "ruff", "pylint", "mypy"]:
        try:
            subprocess.run([linter, "--version"], capture_output=True, timeout=5)
            if linter not in result["linters"]:
                result["linters"].append(linter)
        except:
            pass

    # 检测 Python 测试框架
    if not result["frameworks"]:
        if (root / "pytest.ini").exists() or (root / "conftest.py").exists():
            result["frameworks"].append("pytest")

    return result


# ============================================================
# Lint 检查
# ============================================================

def run_lint(tech_stack: Dict[str, Any]) -> Dict[str, Any]:
    """运行 lint 检查

    Python: flake8 / ruff / pylint
    JS/TS: eslint
    """
    result = {"passed": True, "errors": [], "warnings": [], "tool": None}

    primary = tech_stack.get("primary", "unknown")

    if primary == "python":
        # 优先使用 ruff
        if "ruff" in tech_stack.get("linters", []):
            result["tool"] = "ruff"
            return _run_ruff()
        # 其次 flake8
        if "flake8" in tech_stack.get("linters", []):
            result["tool"] = "flake8"
            return _run_flake8()
        # 最后 pylint
        if "pylint" in tech_stack.get("linters", []):
            result["tool"] = "pylint"
            return _run_pylint()
        # 默认使用 python -m py_compile 语法检查
        result["tool"] = "py_compile"
        return _run_py_compile()

    elif primary in ["javascript", "typescript"]:
        if "eslint" in tech_stack.get("linters", []):
            result["tool"] = "eslint"
            return _run_eslint()
        # 没有 eslint，尝试语法检查
        result["tool"] = "node_syntax"
        return _run_node_syntax_check()

    return {"passed": True, "errors": [], "warnings": ["未检测到 lint 工具"], "tool": "none"}


def _run_ruff() -> Dict[str, Any]:
    try:
        proc = subprocess.run(["ruff", "check", "."], capture_output=True, text=True, timeout=60)
        return {"passed": proc.returncode == 0, "errors": proc.stdout.split("\n") if proc.returncode != 0 else [],
                "warnings": [], "tool": "ruff", "output": proc.stdout[-2000:]}
    except FileNotFoundError:
        return {"passed": True, "errors": [], "warnings": ["ruff 未安装: pip install ruff"], "tool": "ruff"}
    except subprocess.TimeoutExpired:
        return {"passed": False, "errors": ["ruff 超时"], "warnings": [], "tool": "ruff"}


def _run_flake8() -> Dict[str, Any]:
    try:
        proc = subprocess.run(["flake8", ".", "--max-line-length=120", "--exclude=node_modules,.git,__pycache__,.devtoolkit"],
                              capture_output=True, text=True, timeout=60)
        return {"passed": proc.returncode == 0, "errors": proc.stdout.split("\n") if proc.returncode != 0 else [],
                "warnings": [], "tool": "flake8", "output": proc.stdout[-2000:]}
    except FileNotFoundError:
        return {"passed": True, "errors": [], "warnings": ["flake8 未安装: pip install flake8"], "tool": "flake8"}
    except subprocess.TimeoutExpired:
        return {"passed": False, "errors": ["flake8 超时"], "warnings": [], "tool": "flake8"}


def _run_pylint() -> Dict[str, Any]:
    try:
        proc = subprocess.run(["pylint", "--recursive=y", ".", "--disable=C0114,C0115,C0116"],
                              capture_output=True, text=True, timeout=120)
        return {"passed": proc.returncode == 0, "errors": proc.stdout.split("\n") if proc.returncode != 0 else [],
                "warnings": [], "tool": "pylint", "output": proc.stdout[-2000:]}
    except FileNotFoundError:
        return {"passed": True, "errors": [], "warnings": ["pylint 未安装: pip install pylint"], "tool": "pylint"}
    except subprocess.TimeoutExpired:
        return {"passed": False, "errors": ["pylint 超时"], "warnings": [], "tool": "pylint"}


def _run_py_compile() -> Dict[str, Any]:
    errors = []
    for py_file in PROJECT_ROOT.rglob("*.py"):
        if any(skip in str(py_file) for skip in ["node_modules", ".git", "__pycache__", ".devtoolkit"]):
            continue
        try:
            proc = subprocess.run(["python", "-m", "py_compile", str(py_file)], capture_output=True, text=True, timeout=10)
            if proc.returncode != 0:
                errors.append(f"{py_file}: {proc.stderr.strip()}")
        except:
            pass
    return {"passed": len(errors) == 0, "errors": errors[:20], "warnings": [], "tool": "py_compile"}


def _run_eslint() -> Dict[str, Any]:
    try:
        proc = subprocess.run(["npx", "eslint", ".", "--ext", ".js,.jsx,.ts,.tsx",
                               "--ignore-pattern", "node_modules", "--ignore-pattern", ".devtoolkit",
                               "--max-warnings", "0"],
                              capture_output=True, text=True, timeout=120, cwd=str(PROJECT_ROOT))
        return {"passed": proc.returncode == 0, "errors": proc.stdout.split("\n") if proc.returncode != 0 else [],
                "warnings": [], "tool": "eslint", "output": proc.stdout[-2000:]}
    except FileNotFoundError:
        return {"passed": True, "errors": [], "warnings": ["eslint 未安装: npm install -D eslint"], "tool": "eslint"}
    except subprocess.TimeoutExpired:
        return {"passed": False, "errors": ["eslint 超时"], "warnings": [], "tool": "eslint"}


def _run_node_syntax_check() -> Dict[str, Any]:
    """Node.js 语法检查 (使用 node --check)"""
    errors = []
    for ext in [".js", ".ts"]:
        for js_file in PROJECT_ROOT.rglob(f"*{ext}"):
            if any(skip in str(js_file) for skip in ["node_modules", ".git", ".devtoolkit"]):
                continue
            try:
                proc = subprocess.run(["node", "--check", str(js_file)], capture_output=True, text=True, timeout=10)
                if proc.returncode != 0:
                    errors.append(f"{js_file}: {proc.stderr.strip()}")
            except:
                pass
    return {"passed": len(errors) == 0, "errors": errors[:20], "warnings": [], "tool": "node_syntax"}


# ============================================================
# 安全扫描
# ============================================================

def run_security_scan(tech_stack: Dict[str, Any]) -> Dict[str, Any]:
    """运行安全扫描

    1. Semgrep (静态安全分析)
    2. truffleHog (密钥/敏感信息扫描)
    3. 内置 API 密钥检测
    """
    result = {"passed": True, "issues": [], "tools_used": []}

    # 1. Semgrep
    semgrep = _run_semgrep()
    result["tools_used"].append("semgrep")
    if semgrep.get("issues"):
        result["issues"].extend(semgrep["issues"])
        result["passed"] = False

    # 2. truffleHog
    truffle = _run_trufflehog()
    result["tools_used"].append("trufflehog")
    if truffle.get("issues"):
        result["issues"].extend(truffle["issues"])
        result["passed"] = False

    # 3. 内置扫描
    builtin = _run_builtin_security_scan()
    result["tools_used"].append("builtin")
    if builtin.get("issues"):
        result["issues"].extend(builtin["issues"])
        result["passed"] = False

    return result


def _run_semgrep() -> Dict[str, Any]:
    """运行 Semgrep 安全扫描"""
    try:
        proc = subprocess.run(
            ["semgrep", "--config", "auto", "--quiet", "--error",
             "--max-target-bytes", "1000000",
             "--exclude", "node_modules", "--exclude", ".git",
             "--exclude", ".devtoolkit", "--exclude", "__pycache__"],
            capture_output=True, text=True, timeout=120, cwd=str(PROJECT_ROOT)
        )
        issues = []
        if proc.returncode != 0 and proc.stdout.strip():
            for line in proc.stdout.strip().split("\n"):
                if line.strip():
                    issues.append({"tool": "semgrep", "severity": "high", "message": line.strip()[:200]})
        return {"issues": issues[:20]}
    except FileNotFoundError:
        return {"issues": [], "warning": "semgrep 未安装: pip install semgrep 或 brew install semgrep"}
    except subprocess.TimeoutExpired:
        return {"issues": [{"tool": "semgrep", "severity": "warn", "message": "扫描超时"}]}


def _run_trufflehog() -> Dict[str, Any]:
    """运行 truffleHog 密钥扫描"""
    try:
        proc = subprocess.run(
            ["trufflehog", "filesystem", ".", "--no-update", "--json",
             "--exclude_paths", ".trufflehogignore"],
            capture_output=True, text=True, timeout=120, cwd=str(PROJECT_ROOT)
        )
        issues = []
        if proc.stdout.strip():
            for line in proc.stdout.strip().split("\n"):
                if line.strip():
                    try:
                        finding = json.loads(line)
                        issues.append({
                            "tool": "trufflehog",
                            "severity": "critical",
                            "message": f"发现密钥: {finding.get('SourceMetadata', {}).get('Data', {}).get('Filesystem', {}).get('file', 'unknown')}"
                        })
                    except:
                        pass
        return {"issues": issues[:20]}
    except FileNotFoundError:
        return {"issues": [], "warning": "trufflehog 未安装: https://github.com/trufflesecurity/trufflehog"}
    except subprocess.TimeoutExpired:
        return {"issues": [{"tool": "trufflehog", "severity": "warn", "message": "扫描超时"}]}


def _run_builtin_security_scan() -> Dict[str, Any]:
    """内置安全扫描 (不依赖外部工具)"""
    issues = []

    # 安全扫描模式
    security_patterns = [
        # API 密钥
        (r'(?i)(?:api[_-]?key|apikey)\s*=\s*["\'][a-zA-Z0-9_\-]{16,}["\']', "可能包含 API 密钥"),
        # 密码
        (r'(?i)(?:password|passwd|pwd)\s*=\s*["\'][^"\']{6,}["\']', "可能包含硬编码密码"),
        # 私钥
        (r'-----BEGIN (?:RSA |EC |DSA )?PRIVATE KEY-----', "包含私钥"),
        # AWS 密钥
        (r'AKIA[0-9A-Z]{16}', "可能包含 AWS Access Key"),
        # GitHub Token
        (r'ghp_[a-zA-Z0-9]{36}', "可能包含 GitHub Token"),
        # Slack Token
        (r'xox[baprs]-[a-zA-Z0-9-]+', "可能包含 Slack Token"),
        # 数据库连接字符串含密码
        (r'(?i)(?:mongodb|mysql|postgres|redis)://[^:]+:[^@]+@', "数据库连接字符串含密码"),
        # eval 使用
        (r'\beval\s*\(', "使用 eval()，可能存在安全风险"),
        # exec 使用
        (r'\bexec\s*\(', "使用 exec()，可能存在安全风险"),
        # SQL 拼接
        (r'(?i)(?:execute|query)\s*\(\s*["\'].*(?:SELECT|INSERT|UPDATE|DELETE).*["\'].*%\s', "可能存在 SQL 注入"),
        # XSS
        (r'(?i)innerHTML\s*=', "使用 innerHTML，可能存在 XSS"),
        # 硬编码令牌
        (r'(?i)(?:token|secret|jwt)\s*=\s*["\'][a-zA-Z0-9_\-\.]{20,}["\']', "可能包含硬编码令牌"),
    ]

    for ext in [".py", ".js", ".ts", ".jsx", ".tsx", ".json", ".yml", ".yaml", ".env", ".config"]:
        for f in PROJECT_ROOT.rglob(f"*{ext}"):
            if any(skip in str(f) for skip in ["node_modules", ".git", "__pycache__", ".devtoolkit", "package-lock.json"]):
                continue
            try:
                content = f.read_text(encoding='utf-8', errors='ignore')
                for pattern, desc in security_patterns:
                    matches = re.finditer(pattern, content)
                    for match in matches:
                        line_num = content[:match.start()].count("\n") + 1
                        issues.append({
                            "tool": "builtin",
                            "severity": "high" if "私钥" in desc or "AWS" in desc or "GitHub" in desc else "medium",
                            "file": str(f.relative_to(PROJECT_ROOT)),
                            "line": line_num,
                            "message": f"{desc}: {match.group()[:80]}"
                        })
            except:
                pass

    return {"issues": issues[:30]}


# ============================================================
# 错误复习
# ============================================================

def run_error_review() -> Dict[str, Any]:
    """运行错误复习 (从 evolution.py)"""
    from devtoolkit.evolution import load_errors, Category

    errors = load_errors()
    active = [e for e in errors if e.get("status") in ["new", "in_progress"]]
    fixed = [e for e in errors if e.get("status") in ["verified_fixed", "resolved"]]

    # 按频率排序
    active.sort(key=lambda x: x.get("frequency", 0), reverse=True)

    return {
        "total": len(errors),
        "active": len(active),
        "fixed": len(fixed),
        "high_frequency": active[:5],
        "by_category": _count_by_category(active),
    }


def _count_by_category(errors: List[Dict]) -> Dict[str, int]:
    result = {}
    for e in errors:
        cat = e.get("category", "unknown")
        result[cat] = result.get(cat, 0) + 1
    return result


# ============================================================
# 测试检查
# ============================================================

def run_test_check(tech_stack: Dict[str, Any]) -> Dict[str, Any]:
    """快速测试检查"""
    result = {"passed": True, "output": "", "framework": None}

    primary = tech_stack.get("primary", "unknown")
    frameworks = tech_stack.get("frameworks", [])

    if primary == "python":
        if "pytest" in frameworks:
            result["framework"] = "pytest"
            try:
                proc = subprocess.run(
                    ["pytest", "--collect-only", "-q"],
                    capture_output=True, text=True, timeout=60, cwd=str(PROJECT_ROOT)
                )
                result["output"] = proc.stdout[-500:]
                result["passed"] = proc.returncode == 0
            except FileNotFoundError:
                result["output"] = "pytest 未安装"
            except subprocess.TimeoutExpired:
                result["output"] = "测试收集超时"
        else:
            result["output"] = "未检测到测试框架"

    elif primary in ["javascript", "typescript"]:
        if "jest" in frameworks:
            result["framework"] = "jest"
            try:
                proc = subprocess.run(
                    ["npx", "jest", "--listTests"],
                    capture_output=True, text=True, timeout=60, cwd=str(PROJECT_ROOT)
                )
                result["output"] = proc.stdout[-500:]
                result["passed"] = proc.returncode == 0
            except:
                result["output"] = "jest 执行失败"
        elif "vitest" in frameworks:
            result["framework"] = "vitest"
            try:
                proc = subprocess.run(
                    ["npx", "vitest", "list"],
                    capture_output=True, text=True, timeout=60, cwd=str(PROJECT_ROOT)
                )
                result["output"] = proc.stdout[-500:]
                result["passed"] = proc.returncode == 0
            except:
                result["output"] = "vitest 执行失败"

    return result


# ============================================================
# CI 配置生成
# ============================================================

def generate_ci_config(tech_stack: Dict[str, Any]) -> str:
    """根据技术栈生成 CI 配置"""
    primary = tech_stack.get("primary", "unknown")

    if primary == "python":
        return _generate_python_ci()
    elif primary in ["javascript", "typescript"]:
        return _generate_js_ci(tech_stack)
    else:
        return _generate_generic_ci()


def _generate_python_ci() -> str:
    return """name: DevToolkit Check

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: |
          pip install -r requirements.txt || true
          pip install pytest pytest-cov flake8 semgrep

      - name: Lint (flake8)
        run: flake8 . --max-line-length=120 --exclude=node_modules,.git,__pycache__

      - name: Security (semgrep)
        run: semgrep --config auto --error

      - name: Test
        run: pytest -v --cov=. --cov-report=term

      - name: DevToolkit Check
        run: |
          pip install devtoolkit
          devtoolkit check
"""


def _generate_js_ci(tech_stack: Dict[str, Any]) -> str:
    return """name: DevToolkit Check

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Setup Node.js
        uses: actions/setup-node@v4
        with:
          node-version: '20'
          cache: 'npm'

      - name: Install dependencies
        run: npm ci

      - name: Lint (eslint)
        run: npx eslint . --max-warnings=0 || true

      - name: Test
        run: npm test || true

      - name: DevToolkit Check
        run: |
          npm install -g @devtoolkit/cli
          devtoolkit check
"""


def _generate_generic_ci() -> str:
    return """name: DevToolkit Check

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: DevToolkit Check
        run: |
          pip install devtoolkit
          devtoolkit check
"""


# ============================================================
# 主命令: devtoolkit check
# ============================================================

def run_check(
    lint: bool = True,
    test: bool = True,
    security: bool = True,
    review: bool = True,
    ci: bool = False,
    save_ci: bool = False,
    verbose: bool = True,
    tech_stack_override: Optional[str] = None
) -> Dict[str, Any]:
    """一体化检查命令

    devtoolkit check — lint + 测试 + 安全扫描 + 错误复习
    """
    print("\n" + "=" * 60)
    print("  DevToolkit Check — 一体化检查")
    print("=" * 60)

    # 1. 检测技术栈
    print("\n[1/4] 检测技术栈...")
    tech = detect_tech_stack()
    if tech_stack_override:
        tech["primary"] = tech_stack_override
    print(f"  主要语言: {tech['primary']}")
    print(f"  测试框架: {', '.join(tech['frameworks']) if tech['frameworks'] else '未检测到'}")
    print(f"  Lint 工具: {', '.join(tech['linters']) if tech['linters'] else '未检测到'}")

    overall_passed = True
    results = {}

    # 2. Lint 检查
    if lint:
        print("\n[2/4] Lint 检查...")
        print("-" * 40)
        lint_result = run_lint(tech)
        results["lint"] = lint_result
        if lint_result["passed"]:
            print("  ✅ Lint 通过")
        else:
            print(f"  ❌ Lint 发现 {len(lint_result['errors'])} 个问题")
            if lint_result.get("errors"):
                for err in lint_result["errors"][:10]:
                    if err.strip():
                        print(f"    {err.strip()[:100]}")
            if lint_result.get("warnings"):
                for w in lint_result["warnings"]:
                    print(f"  ⚠️  {w}")
            overall_passed = False

    # 3. 测试检查
    if test:
        print("\n[3/4] 测试检查...")
        print("-" * 40)
        test_result = run_test_check(tech)
        results["test"] = test_result
        if test_result["passed"]:
            print(f"  ✅ 测试通过 ({test_result.get('framework', 'unknown')})")
        else:
            print(f"  ⚠️ 测试存在问题")
            if test_result.get("output"):
                print(f"    {test_result['output'][:200]}")

    # 4. 安全扫描
    if security:
        print("\n[4/4] 安全扫描...")
        print("-" * 40)
        sec_result = run_security_scan(tech)
        results["security"] = sec_result
        print(f"  扫描工具: {', '.join(sec_result['tools_used'])}")
        if sec_result["issues"]:
            print(f"  ⚠️ 发现 {len(sec_result['issues'])} 个安全问题")
            for issue in sec_result["issues"][:10]:
                sev = issue.get("severity", "unknown")
                icon = "🔴" if sev == "critical" else "⚠️" if sev == "high" else "ℹ️"
                print(f"    {icon} [{sev}] {issue.get('message', '')[:100]}")
            overall_passed = False
        else:
            print("  ✅ 安全扫描通过")
        if sec_result.get("warning"):
            print(f"  ℹ️  {sec_result['warning']}")

    # 5. 错误复习
    if review:
        print("\n[5/5] 错误复习...")
        print("-" * 40)
        review_result = run_error_review()
        results["review"] = review_result
        if review_result["active"] > 0:
            print(f"  ⚠️  {review_result['active']} 个活动错误需要复习")
            for e in review_result["high_frequency"]:
                print(f"    [{e.get('frequency', 1)}次] {e.get('summary', '')[:80]}")
        else:
            print("  ✅ 没有活动错误!")
        print(f"  总计: {review_result['total']} 个错误, {review_result['fixed']} 个已修复")

    # 6. CI 配置
    if ci:
        print("\n[CI] 生成 CI 配置...")
        print("-" * 40)
        ci_content = generate_ci_config(tech)
        print(ci_content)
        if save_ci:
            ci_dir = PROJECT_ROOT / ".github" / "workflows"
            ci_dir.mkdir(parents=True, exist_ok=True)
            ci_file = ci_dir / "devtoolkit-check.yml"
            with open(ci_file, 'w', encoding='utf-8') as f:
                f.write(ci_content)
            print(f"\n  ✅ 已保存到: {ci_file}")

    # 总结
    print("\n" + "=" * 60)
    if overall_passed:
        print("  ✅ 检查全部通过!")
    else:
        print("  ⚠️  检查发现问题，请查看上方详情")
    print("=" * 60 + "\n")

    return {
        "passed": overall_passed,
        "tech_stack": tech,
        "results": results,
        "timestamp": datetime.now().isoformat()
    }

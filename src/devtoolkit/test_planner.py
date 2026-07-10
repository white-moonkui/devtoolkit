# -*- coding: utf-8 -*-
"""测试规划器 - Test Planner"""
import os
import json
import subprocess
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime


class TestPlanner:
    def __init__(self, project_root: Optional[str] = None):
        self.project_root = Path(project_root) if project_root else Path.cwd()
        self.plan_file = self.project_root / ".devtoolkit" / "test_plan.json"
        self.workflow_dir = self.project_root / ".github" / "workflows"
        self._load_plan()
    
    def _load_plan(self):
        if self.plan_file.exists():
            with open(self.plan_file, 'r', encoding='utf-8') as f:
                self.plan = json.load(f)
        else:
            self.plan = {"created": datetime.now().isoformat(), "tests": [], "history": []}
    
    def _save_plan(self):
        self.plan_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.plan_file, 'w', encoding='utf-8') as f:
            json.dump(self.plan, f, ensure_ascii=False, indent=2)
    
    def generate_plan(self, include_unit: bool = True, include_integration: bool = True, 
                      include_e2e: bool = False, risk_based: bool = True) -> Dict[str, Any]:
        tests = []
        test_dir = self.project_root / "tests"
        if not test_dir.exists():
            test_dir = self.project_root
        
        for test_file in test_dir.rglob("test_*.py"):
            rel_path = str(test_file.relative_to(self.project_root))
            test_type = "unit"
            if "integration" in test_file.name:
                test_type = "integration"
            elif "e2e" in test_file.name:
                test_type = "e2e"
            
            priority = self._calculate_priority(test_file, risk_based)
            tests.append({
                "file": rel_path, "type": test_type, "priority": priority,
                "status": "pending", "estimated_time": self._estimate_time(test_file)
            })
        
        tests.sort(key=lambda x: x["priority"], reverse=True)
        self.plan["tests"] = tests
        self.plan["generated"] = datetime.now().isoformat()
        self._save_plan()
        
        return {"total": len(tests), "by_type": self._count_by_type(tests),
                "by_priority": self._count_by_priority(tests),
                "estimated_total_time": sum(t.get("estimated_time", 0) for t in tests),
                "tests": tests[:20]}
    
    def _calculate_priority(self, test_file: Path, risk_based: bool) -> int:
        priority = 50
        if "test_core" in test_file.name or "test_main" in test_file.name:
            priority += 20
        if "test_api" in test_file.name:
            priority += 15
        if "test_auth" in test_file.name or "test_security" in test_file.name:
            priority += 25
        if "core" in str(test_file) or "app" in str(test_file):
            priority += 15
        try:
            size = test_file.stat().st_size
            if size > 5000:
                priority += 10
        except:
            pass
        if risk_based:
            risk_keywords = ["payment", "auth", "login", "security", "data"]
            if any(kw in str(test_file).lower() for kw in risk_keywords):
                priority += 20
        return min(priority, 100)
    
    def _estimate_time(self, test_file: Path) -> int:
        try:
            size = test_file.stat().st_size
            return max(1, size // 1000)
        except:
            return 5
    
    def _count_by_type(self, tests: List[Dict]) -> Dict[str, int]:
        result = {}
        for t in tests:
            test_type = t.get("type", "unknown")
            result[test_type] = result.get(test_type, 0) + 1
        return result
    
    def _count_by_priority(self, tests: List[Dict]) -> Dict[str, int]:
        return {"high": len([t for t in tests if t.get("priority", 0) >= 70]),
                "medium": len([t for t in tests if 40 <= t.get("priority", 0) < 70]),
                "low": len([t for t in tests if t.get("priority", 0) < 40])}
    
    def plan_for_changes(self, changed_files: List[str]) -> Dict[str, Any]:
        affected_tests = []
        for changed in changed_files:
            changed_path = Path(changed)
            test_file = self.project_root / "tests" / f"test_{changed_path.stem}.py"
            if test_file.exists():
                affected_tests.append({"changed": changed, "test": str(test_file.relative_to(self.project_root)), "reason": "同名测试"})
            if (self.project_root / "tests" / "test_integration.py").exists():
                affected_tests.append({"changed": changed, "test": "tests/test_integration.py", "reason": "集成测试"})
        
        self.plan["last_change_plan"] = {"changed_files": changed_files, "affected_tests": affected_tests, "timestamp": datetime.now().isoformat()}
        self._save_plan()
        return {"changed_files": len(changed_files), "affected_tests": len(affected_tests), "tests": affected_tests, "recommendation": f"需要运行 {len(affected_tests)} 个相关测试"}
    
    def select_regression_tests(self, threshold: float = 0.8) -> List[str]:
        history_file = self.project_root / ".devtoolkit" / "test_history.json"
        if not history_file.exists():
            return [t["file"] for t in self.plan.get("tests", [])]
        with open(history_file, 'r', encoding='utf-8') as f:
            history = json.load(f)
        regression = []
        for test_name, runs in history.items():
            if len(runs) < 2:
                continue
            failures = sum(1 for r in runs if r.get("result") == "fail")
            failure_rate = failures / len(runs)
            if failure_rate > (1 - threshold):
                regression.append(test_name)
        high_priority = [t["file"] for t in self.plan.get("tests", []) if t.get("priority", 0) >= 70]
        return list(set(regression + high_priority))
    
    def get_test_blindspots(self) -> Dict[str, Any]:
        src_dirs = [self.project_root / "src", self.project_root / "app", self.project_root]
        source_files, tested_files = set(), set()
        
        for src_dir in src_dirs:
            if src_dir.exists():
                for py_file in src_dir.rglob("*.py"):
                    if "__pycache__" not in str(py_file):
                        source_files.add(py_file.stem)
        
        test_dir = self.project_root / "tests"
        if test_dir.exists():
            for test_file in test_dir.rglob("test_*.py"):
                for stem in source_files:
                    if stem in test_file.stem:
                        tested_files.add(stem)
        
        blindspots = source_files - tested_files
        blindspot_risk = []
        for bs in blindspots:
            for src_dir in src_dirs:
                if src_dir.exists():
                    for f in src_dir.rglob(f"{bs}.py"):
                        try:
                            size = f.stat().st_size
                            risk = "high" if size > 5000 else "medium" if size > 1000 else "low"
                            blindspot_risk.append({"file": f"{bs}.py", "risk": risk, "size": size})
                        except:
                            pass
        
        blindspot_risk.sort(key=lambda x: {"high": 0, "medium": 1, "low": 2}.get(x["risk"], 3))
        return {"total_source_files": len(source_files), "tested_files": len(tested_files),
                "coverage": round(len(tested_files) / len(source_files) * 100, 1) if source_files else 0,
                "blindspots": blindspot_risk[:20], "risk_summary": self._summarize_risk(blindspot_risk)}
    
    def _summarize_risk(self, blindspots: List[Dict]) -> str:
        high = sum(1 for b in blindspots if b["risk"] == "high")
        if high > 5:
            return f"⚠️ 高风险: {high}个高风险未测试文件"
        elif high > 0:
            return f"⚡ 中等风险: {high}个高风险文件"
        return "✅ 风险可控"
    
    def generate_github_actions_workflow(self, workflow_name: str = "test", python_version: str = "3.11",
                                         include_coverage: bool = True, include_mutation: bool = False,
                                         cache_deps: bool = True) -> str:
        framework = self._detect_test_framework()
        if framework == "pytest":
            return self._generate_pytest_workflow(workflow_name, python_version, include_coverage, include_mutation, cache_deps)
        elif framework == "jest":
            return self._generate_jest_workflow(workflow_name, include_coverage, cache_deps)
        elif framework == "playwright":
            return self._generate_playwright_workflow(workflow_name, cache_deps)
        return self._generate_pytest_workflow(workflow_name, python_version, include_coverage, include_mutation, cache_deps)
    
    def _detect_test_framework(self) -> str:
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
        if (self.project_root / "pytest.ini").exists():
            return "pytest"
        return "pytest"
    
    def _generate_pytest_workflow(self, name: str, python_version: str, include_coverage: bool, 
                                   include_mutation: bool, cache: bool) -> str:
        workflow = f"""name: {name.title()} Tests

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '{python_version}'
"""
        if cache:
            workflow += """      - name: Cache pip packages
        uses: actions/cache@v4
        with:
          path: ~/.cache/pip
          key: ${{ runner.os }}-pip-${{ hashFiles('**/requirements.txt') }}
          restore-keys: |
            ${{ runner.os }}-pip-
"""
        workflow += """      - name: Install dependencies
        run: |
          pip install pytest pytest-cov pytest-xdist
"""
        if include_mutation:
            workflow += """      - name: Run mutation tests
        run: |
          pip install mutmut
          mutmut run
"""
        workflow += """      - name: Run tests
        run: pytest -v -n auto
"""
        if include_coverage:
            workflow += """      - name: Run coverage
        run: pytest --cov=. --cov-report=xml --cov-report=term

      - name: Upload coverage
        uses: codecov/codecov-action@v4
        with:
          file: ./coverage.xml
"""
        return workflow
    
    def _generate_jest_workflow(self, name: str, include_coverage: bool, cache: bool) -> str:
        workflow = f"""name: {name.title()} Tests

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-node@v4
        with:
          node-version: '20'
"""
        if cache:
            workflow += """      - name: Cache node modules
        uses: actions/cache@v4
        with:
          path: ~/.npm
          key: ${{ runner.os }}-npm-${{ hashFiles('**/package-lock.json') }}
"""
        workflow += """      - name: Install dependencies
        run: npm ci

      - name: Run tests
        run: npm test
"""
        if include_coverage:
            workflow += """      - name: Test with coverage
        run: npm test -- --coverage

      - name: Upload coverage
        uses: codecov/codecov-action@v4
"""
        return workflow
    
    def _generate_playwright_workflow(self, name: str, cache: bool) -> str:
        workflow = f"""name: {name.title()} Tests

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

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
        return workflow
    
    def save_workflow(self, workflow_name: str = "test") -> Dict[str, Any]:
        self.workflow_dir.mkdir(parents=True, exist_ok=True)
        workflow_content = self.generate_github_actions_workflow(workflow_name)
        workflow_file = self.workflow_dir / f"{workflow_name}.yml"
        with open(workflow_file, 'w', encoding='utf-8') as f:
            f.write(workflow_content)
        return {"saved": str(workflow_file), "framework": self._detect_test_framework(), "content": workflow_content[:500] + "..."}
    
    def execute_plan(self, priority: str = "all", parallel: bool = False) -> Dict[str, Any]:
        tests_to_run = self.plan.get("tests", [])
        if priority == "high":
            tests_to_run = [t for t in tests_to_run if t.get("priority", 0) >= 70]
        elif priority == "medium":
            tests_to_run = [t for t in tests_to_run if 40 <= t.get("priority", 0) < 70]
        elif priority == "low":
            tests_to_run = [t for t in tests_to_run if t.get("priority", 0) < 40]
        
        test_files = [t.get("file") for t in tests_to_run]
        if not test_files:
            return {"error": "没有要执行的测试"}
        
        cmd = ["pytest"] + test_files
        if parallel:
            cmd.extend(["-n", "auto"])
        
        result = subprocess.run(cmd, cwd=self.project_root, capture_output=True, text=True)
        self.plan["last_run"] = {"timestamp": datetime.now().isoformat(), "tests_run": len(test_files), "returncode": result.returncode}
        self._save_plan()
        return {"tests_run": len(test_files), "passed": result.returncode == 0, "output": result.stdout[-500:]}


def plan_tests(changed: Optional[str] = None, regression: bool = False, blindspots: bool = False,
               execute: bool = False, ci: bool = False, save_ci: bool = False):
    planner = TestPlanner()
    
    if changed:
        changed_files = [f.strip() for f in changed.split(",")]
        result = planner.plan_for_changes(changed_files)
        print(f"📋 变更影响分析:")
        print(f"   变更文件: {result['changed_files']}")
        print(f"   影响测试: {result['affected_tests']}")
        for t in result['tests']:
            print(f"   - {t['test']} ({t['reason']})")
        print(f"\n   💡 {result['recommendation']}")
    
    elif regression:
        tests = planner.select_regression_tests()
        print(f"🔄 回归测试选择:")
        print(f"   推荐测试数: {len(tests)}")
        for t in tests[:10]:
            print(f"   - {t}")
    
    elif blindspots:
        result = planner.get_test_blindspots()
        print(f"🎯 测试盲点分析:")
        print(f"   源文件: {result['total_source_files']}")
        print(f"   已测试: {result['tested_files']}")
        print(f"   覆盖率: {result['coverage']}%")
        print(f"   {result['risk_summary']}")
        if result['blindspots']:
            print(f"\n   盲点文件:")
            for bs in result['blindspots'][:10]:
                print(f"   - {bs['file']} ({bs['risk']})")
    
    elif ci:
        print("📝 GitHub Actions工作流预览-" * 20)
        workflow = planner.generate_github_actions_workflow()
        print(workflow)
        if save_ci:
            result = planner.save_workflow()
            print(f"\n✅ 已保存到: {result['saved']}")
    
    elif execute:
        result = planner.execute_plan()
        print(f"▶️  执行计划:")
        print(f"   运行: {result.get('tests_run', 0)}")
        print(f"   结果: {'通过' if result.get('passed') else '失败'}")
    
    else:
        result = planner.generate_plan()
        print(f"📋 测试计划:")
        print(f"   总测试: {result['total']}")
        print(f"   按类型: {result['by_type']}")
        print(f"   按优先级: {result['by_priority']}")
        print(f"   预计时间: {result['estimated_total_time']}秒")
        print(f"\n   高优先级测试:")
        for t in result['tests'][:5]:
            print(f"   [{t['priority']}] {t['file']}")

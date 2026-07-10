# -*- coding: utf-8 -*-
"""测试分析器 - Test Analyzer (增强版)
基于GitHub热门项目优化:
- 变异测试 (mutmut, Mutatest)
- 测试异味检测 (Test Smells)
- 虚假测试检测 (Flaky Tests)
- 复杂度分析
- 多框架覆盖率分析
"""
import json
import os
import subprocess
from pathlib import Path
from typing import Dict, Any, List, Optional
import xml.etree.ElementTree as ET


class TestAnalyzer:
    """测试质量分析器"""
    
    def __init__(self, project_root: Optional[str] = None):
        self.project_root = Path(project_root) if project_root else Path.cwd()
    
    # ==================== 覆盖率分析 ====================
    
    def analyze_coverage(self) -> Dict[str, Any]:
        """分析测试覆盖率"""
        # 尝试多个可能的覆盖率文件位置
        coverage_files = [
            self.project_root / "coverage.json",
            self.project_root / "coverage" / "coverage-summary.json",
            self.project_root / ".coverage",
            self.project_root / "coverage" / "lcov.info"
        ]
        
        coverage_file = None
        for cf in coverage_files:
            if cf.exists():
                coverage_file = cf
                break
        
        if not coverage_file:
            return {"error": "覆盖率报告不存在，请先运行测试并生成覆盖率报告"}
        
        # Python coverage.py
        if coverage_file.name == "coverage.json":
            return self._analyze_python_coverage(coverage_file)
        
        # JS nyc/Istanbul
        elif coverage_file.name == "coverage-summary.json":
            return self._analyze_js_coverage(coverage_file)
        
        # LCOV格式
        elif coverage_file.name == "lcov.info":
            return self._analyze_lcov_coverage(coverage_file)
        
        else:
            return {"error": "未支持的覆盖率格式"}
    
    def _analyze_python_coverage(self, coverage_file: Path) -> Dict[str, Any]:
        """分析Python覆盖率 (参考: nedbat/coveragepy)"""
        
        with open(coverage_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        totals = data.get("totals", {})
        
        files_analysis = []
        for file_path, file_data in data.get("files", {}).items():
            lines_covered = file_data.get("summary", {}).get("covered_lines", 0)
            lines_total = file_data.get("summary", {}).get("num_lines", 0)
            rate = (lines_covered / lines_total * 100) if lines_total > 0 else 0
            
            files_analysis.append({
                "file": file_path,
                "covered": lines_covered,
                "total": lines_total,
                "rate": round(rate, 1),
                "missing_lines": list(file_data.get("missing_lines", {}).keys())[:10]
            })
        
        files_analysis.sort(key=lambda x: x["rate"])
        
        return {
            "line_rate": totals.get("percent_covered", 0),
            "lines_covered": totals.get("num_lines_covered", 0),
            "lines_total": totals.get("num_lines", 0),
            "branch_rate": totals.get("percent_branches_covered", 0),
            "files": files_analysis[:20],
            "low_coverage": [f for f in files_analysis if f["rate"] < 50]
        }
    
    def _analyze_js_coverage(self, coverage_file: Path) -> Dict[str, Any]:
        """分析JS覆盖率 (参考: istanbuljs/nyc - 5.7k stars)"""
        
        with open(coverage_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        files_analysis = []
        
        for file_path, file_data in data.items():
            if file_path == "total":
                continue
            
            lines = file_data.get("lines", {})
            covered = lines.get("covered", 0)
            total = lines.get("total", 0)
            rate = (covered / total * 100) if total > 0 else 0
            
            # 找出未覆盖的行
            missing = []
            for i, line in enumerate(lines.get("detail", [])):
                if not line.get("hit"):
                    missing.append(i + 1)
            
            files_analysis.append({
                "file": file_path,
                "covered": covered,
                "total": total,
                "rate": round(rate, 1),
                "missing_lines": missing[:10]
            })
        
        files_analysis.sort(key=lambda x: x["rate"])
        
        # 获取总计
        total = data.get("total", {})
        total_lines = total.get("lines", {})
        
        return {
            "line_rate": total_lines.get("pct", 0),
            "lines_covered": total_lines.get("covered", 0),
            "lines_total": total_lines.get("total", 0),
            "branch_rate": total.get("branches", {}).get("pct", 0),
            "files": files_analysis[:20],
            "low_coverage": [f for f in files_analysis if f["rate"] < 50]
        }
    
    def _analyze_lcov_coverage(self, coverage_file: Path) -> Dict[str, Any]:
        """分析LCOV格式覆盖率"""
        
        files_data = {}
        current_file = None
        
        with open(coverage_file, 'r', encoding='utf-8') as f:
            for line in f:
                if line.startswith("SF:"):
                    current_file = line[3:].strip()
                    files_data[current_file] = {"covered": 0, "total": 0, "missing": []}
                elif line.startswith("LH:") and current_file:
                    files_data[current_file]["covered"] = int(line[3:].strip())
                elif line.startswith("LF:") and current_file:
                    files_data[current_file]["total"] = int(line[3:].strip())
        
        files_analysis = []
        total_covered = 0
        total_lines = 0
        
        for file_path, data in files_data.items():
            rate = (data["covered"] / data["total"] * 100) if data["total"] > 0 else 0
            files_analysis.append({
                "file": file_path,
                "covered": data["covered"],
                "total": data["total"],
                "rate": round(rate, 1)
            })
            total_covered += data["covered"]
            total_lines += data["total"]
        
        total_rate = (total_covered / total_lines * 100) if total_lines > 0 else 0
        
        return {
            "line_rate": round(total_rate, 1),
            "lines_covered": total_covered,
            "lines_total": total_lines,
            "files": files_analysis[:20]
        }
    
    # ==================== 变异测试 ====================
    
    def run_mutation_test(self) -> Dict[str, Any]:
        """运行变异测试 (参考: boxed/mutmut, ebollens/mutatest)
        
        变异测试通过微小改变代码来验证测试是否能检测到这些改变
        """
        
        # 检查mutmut是否安装
        try:
            subprocess.run(["mutmut", "--version"], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            return {
                "error": "请安装mutmut: pip install mutmut",
                "hint": "变异测试可以验证测试的有效性"
            }
        
        # 运行变异测试
        result = subprocess.run(
            ["mutmut", "run", "--no-cov"],
            cwd=self.project_root,
            capture_output=True,
            text=True
        )
        
        output = result.stdout + result.stderr
        
        # 解析结果
        mutants_killed = 0
        mutants_survived = 0
        timeout = 0
        
        for line in output.split("\n"):
            line_lower = line.lower()
            if "killed" in line_lower:
                try:
                    mutants_killed = int([w for w in line.split() if w.isdigit()][0])
                except:
                    pass
            if "survived" in line_lower:
                try:
                    mutants_survived = int([w for w in line.split() if w.isdigit()][0])
                except:
                    pass
            if "timeout" in line_lower:
                try:
                    timeout = int([w for w in line.split() if w.isdigit()][0])
                except:
                    pass
        
        total = mutants_killed + mutants_survived + timeout
        effectiveness = (mutants_killed / total * 100) if total > 0 else 0
        
        # 获取详细结果
        details_result = subprocess.run(
            ["mutmut", "results"],
            cwd=self.project_root,
            capture_output=True,
            text=True
        )
        
        return {
            "mutants_killed": mutants_killed,
            "mutants_survived": mutants_survived,
            "timeout": timeout,
            "total": total,
            "effectiveness": round(effectiveness, 1),
            "status": "good" if effectiveness >= 80 else "needs_improvement",
            "details": details_result.stdout[-1500:]
        }
    
    def run_mutatest(self) -> Dict[str, Any]:
        """运行Mutatest (另一个变异测试工具)"""
        
        try:
            subprocess.run(["mutatest", "--version"], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            return {"error": "请安装Mutatest: pip install mutatest"}
        
        result = subprocess.run(
            ["mutatest", "-s", "."],
            cwd=self.project_root,
            capture_output=True,
            text=True
        )
        
        return {
            "output": result.stdout[-1000:],
            "returncode": result.returncode
        }
    
    # ==================== 虚假测试检测 ====================
    
    def detect_flaky_tests(self) -> Dict[str, Any]:
        """检测虚假测试(Flaky Tests)
        
        虚假测试是指结果不确定的测试，有时通过有时失败
        """
        
        history_file = self.project_root / ".devtoolkit" / "test_history.json"
        
        if not history_file.exists():
            return {
                "error": "需要测试历史数据",
                "hint": "运行多次测试以收集历史数据"
            }
        
        with open(history_file, 'r', encoding='utf-8') as f:
            history = json.load(f)
        
        flaky = []
        stable = []
        
        for test_name, runs in history.items():
            if len(runs) < 3:
                continue
            
            results = [r.get("result") for r in runs]
            
            # 检测不一致
            unique_results = set(results)
            
            if len(unique_results) > 1:
                success_count = results.count("pass")
                success_rate = success_count / len(results)
                
                # 不稳定测试
                flaky.append({
                    "test": test_name,
                    "success_rate": round(success_rate * 100, 1),
                    "runs": len(runs),
                    "history": results[-5:]
                })
            else:
                stable.append(test_name)
        
        return {
            "total_tests": len(history),
            "flaky_tests": flaky,
            "stable_tests": stable,
            "flaky_rate": round(len(flaky) / len(history) * 100, 1) if history else 0,
            "recommendation": "修复flaky tests以提高测试可靠性"
        }
    
    # ==================== 测试异味检测 ====================
    
    def analyze_test_smells(self) -> Dict[str, Any]:
        """检测测试异味 (Test Smells)
        
        测试异味是指测试代码中的不良模式
        参考: N. Krishnan et al. "Test Smell Detection Tools"
        """
        
        test_dir = self.project_root / "tests"
        
        if not test_dir.exists():
            test_dir = self.project_root
        
        smells = {
            "duplicate_code": [],      # 重复代码
            "long_test": [],            # 过长测试
            "redundant_assertion": [],  # 冗余断言
            "hard_coded": [],          # 硬编码
            "magic_numbers": [],        # 魔数
            "empty_test": [],           # 空测试
            "conditional_test": [],    # 条件测试
            "skip_without_reason": [], # 无故跳过
        }
        
        # 扫描测试文件
        for test_file in test_dir.rglob("test_*.py"):
            self._analyze_test_file(test_file, smells)
        
        # 统计
        total_smells = sum(len(v) for v in smells.values())
        
        return {
            "total_smells": total_smells,
            "by_type": {k: len(v) for k, v in smells.items()},
            "files_with_smells": len(set(
                item.get("file", "") for item in sum(smells.values(), [])
            )),
            "details": smells,
            "summary": self._generate_smells_summary(smells)
        }
    
    def _analyze_test_file(self, test_file: Path, smells: Dict):
        """分析单个测试文件"""
        
        try:
            with open(test_file, 'r', encoding='utf-8') as f:
                content = f.read()
                lines = content.split("\n")
            
            # 1. 检测长测试
            if len(lines) > 150:
                smells["long_test"].append({
                    "file": str(test_file.relative_to(self.project_root)),
                    "lines": len(lines),
                    "severity": "high" if len(lines) > 300 else "medium"
                })
            
            # 2. 检测重复代码
            code_lines = [l.strip() for l in lines if l.strip() and not l.strip().startswith("#")]
            for i, line in enumerate(code_lines[:20]):
                if code_lines.count(line) > 3 and len(line) > 20:
                    smells["duplicate_code"].append({
                        "file": str(test_file.relative_to(self.project_root)),
                        "pattern": line[:50],
                        "count": code_lines.count(line)
                    })
                    break
            
            # 3. 检测魔数
            import re
            numbers = re.findall(r'\b\d{2,}\b', content)
            if numbers:
                unique_numbers = set(numbers)
                if len(unique_numbers) > 5:
                    smells["magic_numbers"].append({
                        "file": str(test_file.relative_to(self.project_root)),
                        "count": len(unique_numbers),
                        "examples": list(unique_numbers)[:5]
                    })
            
            # 4. 检测空测试
            for line in lines:
                if "def test_" in line:
                    # 检查接下来几行
                    idx = lines.index(line)
                    next_lines = lines[idx:idx+10]
                    if all(l.strip() in ["", "pass", "# TODO"] for l in next_lines):
                        smells["empty_test"].append({
                            "file": str(test_file.relative_to(self.project_root)),
                            "test": line.strip()
                        })
            
            # 5. 检测条件测试
            if "if " in content and "assert" in content:
                if_count = content.count("if ")
                assert_count = content.count("assert")
                if if_count > assert_count:
                    smells["conditional_test"].append({
                        "file": str(test_file.relative_to(self.project_root)),
                        "if_count": if_count,
                        "assert_count": assert_count
                    })
            
            # 6. 检测无故跳过
            if "@pytest.mark.skip" in content or "pytest.skip" in content:
                smells["skip_without_reason"].append({
                    "file": str(test_file.relative_to(self.project_root))
                })
            
        except Exception as e:
            pass
    
    def _generate_smells_summary(self, smells: Dict) -> str:
        """生成异味摘要"""
        
        total = sum(len(v) for v in smells.values())
        
        if total == 0:
            return "✅ 测试代码质量良好!"
        
        summary_parts = []
        
        if smells["long_test"]:
            summary_parts.append(f"{len(smells['long_test'])}个过长测试")
        if smells.get("duplicate_code"):
            summary_parts.append(f"{len(smells['duplicate_code'])}处重复代码")
        if smells.get("empty_test"):
            summary_parts.append(f"{len(smells['empty_test'])}个空测试")
        if smells.get("flaky_tests"):
            summary_parts.append(f"{len(smells['flaky_tests'])}个可疑测试")
        
        return "⚠️ " + ", ".join(summary_parts)
    
    # ==================== 复杂度分析 ====================
    
    def analyze_complexity(self) -> Dict[str, Any]:
        """测试复杂度分析"""
        
        test_dir = self.project_root / "tests"
        
        if not test_dir.exists():
            return {"error": "测试目录不存在"}
        
        results = []
        
        for test_file in test_dir.rglob("test_*.py"):
            try:
                with open(test_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                lines = content.split("\n")
                code_lines = [l for l in lines if l.strip() and not l.strip().startswith("#")]
                
                test_funcs = [l for l in lines if "def test_" in l]
                
                # 圈复杂度(简化)
                branches = content.count("if ") + content.count("for ") + content.count("while ") + content.count("and ") + content.count("or ")
                
                # 断言密度
                assertions = content.count("assert ")
                density = assertions / len(code_lines) if code_lines else 0
                
                results.append({
                    "file": test_file.name,
                    "total_lines": len(lines),
                    "code_lines": len(code_lines),
                    "test_functions": len(test_funcs),
                    "complexity": branches,
                    "assertions": assertions,
                    "assert_density": round(density, 2)
                })
            except Exception:
                pass
        
        results.sort(key=lambda x: x["complexity"], reverse=True)
        
        avg_complexity = sum(r["complexity"] for r in results) / len(results) if results else 0
        avg_density = sum(r["assert_density"] for r in results) / len(results) if results else 0
        
        return {
            "files": results[:15],
            "average_complexity": round(avg_complexity, 1),
            "average_assert_density": round(avg_density * 100, 1),
            "high_complexity": [r for r in results if r["complexity"] > 15],
            "low_assert_density": [r for r in results if r["assert_density"] < 0.1]
        }
    
    # ==================== 综合报告 ====================
    
    def generate_report(self) -> str:
        """生成综合分析报告"""
        
        lines = [
            "=" * 60,
            "🔬 测试质量综合分析报告",
            "=" * 60,
            ""
        ]
        
        # 覆盖率
        cov = self.analyze_coverage()
        if "error" not in cov:
            lines.extend([
                "📊 覆盖率分析:",
                f"   行覆盖率: {cov['line_rate']:.1f}%",
                f"   已覆盖: {cov['lines_covered']}/{cov['lines_total']} 行",
                f"   分支覆盖: {cov.get('branch_rate', 0):.1f}%",
            ])
            if cov.get('low_coverage'):
                lines.append(f"   ⚠️  低覆盖率文件: {len(cov['low_coverage'])}")
            lines.append("")
        
        # 变异测试
        mut = self.run_mutation_test()
        if "error" not in mut:
            lines.extend([
                "🧬 变异测试:",
                f"   杀死: {mut['mutants_killed']}, 存活: {mut['mutants_survived']}",
                f"   测试有效性: {mut['effectiveness']:.1f}%",
                f"   状态: {'✅ 良好' if mut['effectiveness'] >= 80 else '⚠️ 需改进'}",
            ])
            lines.append("")
        
        # 虚假测试
        flaky = self.detect_flaky_tests()
        if "error" not in flaky:
            lines.extend([
                "🎭 虚假测试检测:",
                f"   总测试: {flaky['total_tests']}",
                f"   虚假测试: {len(flaky['flaky_tests'])} ({flaky['flaky_rate']:.1f}%)",
                f"   稳定测试: {len(flaky.get('stable_tests', []))}",
            ])
            lines.append("")
        
        # 异味
        smells = self.analyze_test_smells()
        if "error" not in smells:
            lines.extend([
                "🔍 测试异味:",
                f"   总计: {smells['total_smells']} 个",
            ])
            for smell_type, count in smells["by_type"].items():
                if count:
                    lines.append(f"   - {smell_type}: {count}")
            lines.append("")
        
        # 复杂度
        comp = self.analyze_complexity()
        if "error" not in comp:
            lines.extend([
                "📈 复杂度分析:",
                f"   平均复杂度: {comp['average_complexity']}",
                f"   平均断言密度: {comp['average_assert_density']:.1f}%",
            ])
            if comp.get('high_complexity'):
                lines.append(f"   ⚠️  高复杂度文件: {len(comp['high_complexity'])}")
            lines.append("")
        
        return "\n".join(lines)


# CLI函数
def analyze_tests(
    coverage: bool = False,
    mutation: bool = False,
    smells: bool = False,
    flaky: bool = False,
    complexity: bool = False,
    full: bool = False
):
    """CLI测试分析"""
    analyzer = TestAnalyzer()
    
    if full or coverage:
        print("📊 覆盖率分析:")
        print("-" * 40)
        result = analyzer.analyze_coverage()
        if "error" in result:
            print(f"  {result['error']}")
        else:
            print(f"  行覆盖率: {result['line_rate']:.1f}%")
            print(f"  已覆盖: {result['lines_covered']}/{result['lines_total']} 行")
            if result.get('low_coverage'):
                print(f"  ⚠️  低覆盖率文件 ({len(result['low_coverage'])}):")
                for f in result['low_coverage'][:5]:
                    print(f"    - {f['file']}: {f['rate']}%")
        print("")
    
    if full or mutation:
        print("🧬 变异测试:")
        print("-" * 40)
        result = analyzer.run_mutation_test()
        if "error" in result:
            print(f"  {result['error']}")
            if "hint" in result:
                print(f"  💡 {result['hint']}")
        else:
            print(f"  杀死: {result['mutants_killed']}, 存活: {result['mutants_survived']}, 超时: {result.get('timeout', 0)}")
            print(f"  有效性: {result['effectiveness']:.1f}%")
            print(f"  状态: {'✅ 良好' if result['effectiveness'] >= 80 else '⚠️ 需改进'}")
        print("")
    
    if full or smells:
        print("🔍 测试异味检测:")
        print("-" * 40)
        result = analyzer.analyze_test_smells()
        if "error" in result:
            print(f"  {result['error']}")
        else:
            print(f"  总计: {result['total_smells']} 个异味")
            for smell_type, count in result["by_type"].items():
                if count:
                    print(f"  - {smell_type}: {count}")
            print(f"\n  {result['summary']}")
        print("")
    
    if full or flaky:
        print("🎭 虚假测试检测:")
        print("-" * 40)
        result = analyzer.detect_flaky_tests()
        if "error" in result:
            print(f"  {result['error']}")
        else:
            print(f"  总测试: {result['total_tests']}")
            print(f"  虚假测试: {len(result['flaky_tests'])} ({result['flaky_rate']}%)")
            if result.get('flaky_tests'):
                print(f"  ⚠️  需要修复:")
                for t in result['flaky_tests'][:5]:
                    print(f"    - {t['test']} (通过率: {t['success_rate']}%)")
        print("")
    
    if full or complexity:
        print("📈 复杂度分析:")
        print("-" * 40)
        result = analyzer.analyze_complexity()
        if "error" in result:
            print(f"  {result['error']}")
        else:
            print(f"  平均复杂度: {result['average_complexity']}")
            print(f"  平均断言密度: {result['average_assert_density']:.1f}%")
            if result.get('high_complexity'):
                print(f"  ⚠️  高复杂度文件: {len(result['high_complexity'])}")
        print("")
    
    if not (coverage or mutation or smells or flaky or complexity or full):
        print(analyzer.generate_report())


# ============================================================
# 智能分析建议 (新增)
# ============================================================

class SmartAnalyzer(TestAnalyzer):
    """智能测试分析器 — 基于分析结果生成修复建议"""

    def analyze_and_suggest(self) -> Dict[str, Any]:
        """综合分析并生成建议

        Returns:
            {
                "coverage": {...},
                "suggestions": [...],
                "priority_actions": [...],
            }
        """
        suggestions = []
        priority_actions = []

        # 1. 覆盖率分析
        cov = self.analyze_coverage()
        if "error" not in cov:
            if cov.get("line_rate", 0) < 50:
                suggestions.append({
                    "type": "coverage",
                    "severity": "high",
                    "message": f"覆盖率过低 ({cov['line_rate']:.1f}%)",
                    "action": "优先为低覆盖率文件编写测试",
                })
                priority_actions.append("为覆盖率低于 50% 的文件补充测试")
            if cov.get("low_coverage"):
                for f in cov["low_coverage"][:5]:
                    suggestions.append({
                        "type": "coverage",
                        "severity": "medium",
                        "message": f"{f['file']} 覆盖率仅 {f['rate']}%",
                        "action": f"为 {f['file']} 补充测试",
                    })

        # 2. 异味分析
        smells = self.analyze_test_smells()
        if "error" not in smells:
            if smells.get("total_smells", 0) > 10:
                suggestions.append({
                    "type": "smells",
                    "severity": "medium",
                    "message": f"发现 {smells['total_smells']} 个测试异味",
                    "action": "重构测试代码，消除异味",
                })
            if smells["by_type"].get("empty_test", 0) > 0:
                priority_actions.append(f"完成 {smells['by_type']['empty_test']} 个空测试")

        # 3. 复杂度分析
        comp = self.analyze_complexity()
        if "error" not in comp:
            if comp.get("high_complexity"):
                suggestions.append({
                    "type": "complexity",
                    "severity": "medium",
                    "message": f"{len(comp['high_complexity'])} 个测试文件复杂度过高",
                    "action": "拆分复杂测试为多个小测试",
                })
            if comp.get("average_assert_density", 0) < 5:
                suggestions.append({
                    "type": "assertions",
                    "severity": "low",
                    "message": f"平均断言密度过低 ({comp['average_assert_density']:.1f}%)",
                    "action": "增加断言以提高测试有效性",
                })

        # 4. 虚假测试
        flaky = self.detect_flaky_tests()
        if "error" not in flaky and flaky.get("flaky_tests"):
            priority_actions.append(f"修复 {len(flaky['flaky_tests'])} 个虚假测试")
            for f in flaky["flaky_tests"][:3]:
                suggestions.append({
                    "type": "flaky",
                    "severity": "high",
                    "message": f"虚假测试: {f['test']} (通过率: {f['success_rate']}%)",
                    "action": "检查时间依赖、随机数、并发问题",
                })

        return {
            "coverage": cov if "error" not in cov else None,
            "suggestions": suggestions,
            "priority_actions": priority_actions,
            "total_suggestions": len(suggestions),
        }


def analyze_and_suggest():
    """CLI: 智能分析并生成建议"""
    analyzer = SmartAnalyzer()
    result = analyzer.analyze_and_suggest()

    print("=" * 60)
    print("  智能测试分析建议")
    print("=" * 60)

    if result.get("coverage"):
        cov = result["coverage"]
        print(f"\n覆盖率: {cov.get('line_rate', 0):.1f}%")

    if result.get("suggestions"):
        print(f"\n建议 ({result['total_suggestions']} 条):")
        for s in result["suggestions"]:
            icon = {"high": "🔴", "medium": "⚠️", "low": "ℹ️"}.get(s["severity"], "ℹ️")
            print(f"  {icon} [{s['severity']}] {s['message']}")
            print(f"     建议: {s['action']}")

    if result.get("priority_actions"):
        print(f"\n优先行动:")
        for i, action in enumerate(result["priority_actions"], 1):
            print(f"  {i}. {action}")

    if not result.get("suggestions") and not result.get("priority_actions"):
        print("\n✅ 测试质量良好，无需额外操作")

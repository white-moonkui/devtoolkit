#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""DevToolkit Reviewer - 三维度代码审查
从 Claude Code /simplify 移植
维度: 代码复用 / 代码质量 / 执行效率
"""
import re
import os
import subprocess
from pathlib import Path
from typing import Any, List, Set, Dict, Optional
from collections import Counter

PROJECT_ROOT = Path.cwd()


# ============================================================
# 原有功能 (向后兼容)
# ============================================================

def parse_imports(fp: Path) -> Set[str]:
    imports = set()
    if not fp.exists(): return imports
    try:
        c = fp.read_text(encoding='utf-8')
        ext = fp.suffix
        if ext == '.py':
            for m in re.finditer(r'^from\s+([\w.]+)', c, re.MULTILINE):
                imports.add(m.group(1).split('.')[0])
            for m in re.finditer(r'^import\s+([\w.]+)', c, re.MULTILINE):
                imports.add(m.group(1).split('.')[0])
        elif ext in ['.js', '.ts', '.jsx', '.tsx']:
            for m in re.finditer(r"import\s+.*?from\s+['\"]([^'\"]+)['\"]", c):
                imp = m.group(1)
                if not imp.startswith('.'): imports.add(imp.split('/')[0])
            for m in re.finditer(r"require\s*\(\s*['\"]([^'\"]+)['\"]", c):
                imp = m.group(1)
                if not imp.startswith('.'): imports.add(imp.split('/')[0])
    except: pass
    return imports


def find_importers(fp: Path) -> List[Path]:
    importers, name = [], fp.stem
    for ext in ['.py', '.js', '.ts']:
        for f in PROJECT_ROOT.rglob(f'*{ext}'):
            if f != fp and f.is_file():
                try:
                    if name in f.read_text(encoding='utf-8'):
                        importers.append(f)
                except: pass
    return importers


def find_related(fp: Path) -> Dict[str, List[Path]]:
    result = {'imports': [], 'imported_by': [], 'module_peers': [], 'config': []}
    for imp in parse_imports(fp):
        for ext in ['.py', '.js', '.ts']:
            p = PROJECT_ROOT / f"{imp}{ext}"
            if p.exists(): result['imports'].append(p)
    result['imported_by'] = find_importers(fp)
    if fp.parent.exists():
        for f in fp.parent.iterdir():
            if f != fp and f.suffix in ['.py', '.js', '.ts']:
                result['module_peers'].append(f)
    for cf in ['config.json', 'config.js', '.env']:
        if (PROJECT_ROOT / cf).exists(): result['config'].append(PROJECT_ROOT / cf)
    return result


def check_syntax(fp: Path) -> Dict:
    result = {"passed": True, "errors": []}
    if not fp.exists(): return {"passed": False, "errors": ["不存在"]}
    try:
        if fp.suffix == '.py':
            proc = subprocess.run(['python', '-m', 'py_compile', str(fp)], capture_output=True, text=True)
            if proc.returncode != 0: result["passed"], result["errors"] = False, [proc.stderr]
    except Exception as e: result["errors"].append(str(e))
    return result


def check_issues(fp: Path) -> List[str]:
    issues = []
    try:
        c = fp.read_text(encoding='utf-8')
        if 'TODO' in c: issues.append("含TODO")
        if 'FIXME' in c: issues.append("含FIXME")
        if re.search(r'api[_-]?key\s*=\s*["\'][^"\']{10,}', c, re.I): issues.append("可能含API密钥")
    except: pass
    return issues


# ============================================================
# 三维度审查 (新增)
# ============================================================

class ReviewIssue:
    def __init__(self, dimension, severity, line, message, suggestion=""):
        self.dimension = dimension  # reuse / quality / efficiency
        self.severity = severity     # high / medium / low
        self.line = line
        self.message = message
        self.suggestion = suggestion

    def __repr__(self):
        return f"[{self.severity}] ({self.dimension}) 行{self.line}: {self.message}"


class ThreeDimReview:
    """三维度代码审查"""

    def __init__(self, project_root: Optional[Path] = None):
        self.project_root = project_root or PROJECT_ROOT

    def review_file(self, file_path: Path, dimensions: Optional[List[str]] = None) -> Dict[str, Any]:
        """审查单个文件

        Args:
            file_path: 文件路径
            dimensions: 审查维度列表 (默认全部)

        Returns:
            {
                "file": str,
                "reuse": {"issues": [...], "score": int},
                "quality": {"issues": [...], "score": int},
                "efficiency": {"issues": [...], "score": int},
                "total_issues": int,
            }
        """
        if not file_path.exists():
            return {"error": f"文件不存在: {file_path}"}

        try:
            content = file_path.read_text(encoding='utf-8')
        except:
            return {"error": f"无法读取文件: {file_path}"}

        lines = content.split("\n")
        ext = file_path.suffix
        dimensions = dimensions or ["reuse", "quality", "efficiency"]

        try:
            rel = file_path.resolve().relative_to(self.project_root.resolve())
            file_label = str(rel)
        except ValueError:
            file_label = str(file_path)

        result = {
            "file": file_label,
            "reuse": {"issues": [], "score": 100},
            "quality": {"issues": [], "score": 100},
            "efficiency": {"issues": [], "score": 100},
            "total_issues": 0,
        }

        if "reuse" in dimensions:
            result["reuse"] = self._review_reuse(content, lines, ext)

        if "quality" in dimensions:
            result["quality"] = self._review_quality(content, lines, ext)

        if "efficiency" in dimensions:
            result["efficiency"] = self._review_efficiency(content, lines, ext)

        result["total_issues"] = (
            len(result["reuse"]["issues"]) +
            len(result["quality"]["issues"]) +
            len(result["efficiency"]["issues"])
        )

        return result

    # ==================== 代码复用审查 ====================

    def _review_reuse(self, content: str, lines: List[str], ext: str) -> Dict[str, Any]:
        """审查代码复用"""
        issues = []
        score = 100

        # 1. 重复代码检测 (连续3+行重复)
        block_size = 3
        seen_blocks = {}
        for i in range(len(lines) - block_size + 1):
            block = tuple(l.strip() for l in lines[i:i+block_size] if l.strip())
            if len(block) < block_size:
                continue
            block_key = "|".join(block)
            if block_key in seen_blocks:
                if len(block) >= 5:  # 至少5行才算重复
                    issues.append(ReviewIssue(
                        "reuse", "medium", i + 1,
                        f"重复代码块 ({len(block)}行)",
                        "建议提取为公共函数"
                    ))
                    score -= 5
            else:
                seen_blocks[block_key] = i

        # 2. 长函数检测 (>50行)
        func_pattern = r'def\s+(\w+)|function\s+(\w+)|async\s+function\s+(\w+)|const\s+(\w+)\s*=\s*(?:async\s+)?\('
        for i, line in enumerate(lines):
            m = re.search(func_pattern, line)
            if m:
                func_name = m.group(1) or m.group(2) or m.group(3) or m.group(4)
                # 计算函数长度
                func_start = i
                func_end = self._find_func_end(lines, i, ext)
                func_len = func_end - func_start
                if func_len > 50:
                    issues.append(ReviewIssue(
                        "reuse", "medium", i + 1,
                        f"函数 {func_name} 过长 ({func_len}行)",
                        "建议拆分为多个小函数"
                    ))
                    score -= 3

        # 3. 魔法字符串检测
        strings = re.findall(r'["\']([^"\']{10,})["\']', content)
        string_counter = Counter(strings)
        for s, count in string_counter.items():
            if count >= 3 and len(s) > 15:
                issues.append(ReviewIssue(
                    "reuse", "low", 0,
                    f"字符串重复出现 {count} 次: {s[:40]}",
                    "建议定义为常量"
                ))
                score -= 2

        return {"issues": [str(i) for i in issues], "score": max(0, score)}

    def _find_func_end(self, lines: List[str], start: int, ext: str) -> int:
        """查找函数结束行"""
        if ext == '.py':
            # Python: 找到下一个非缩进行
            if start < len(lines):
                base_indent = len(lines[start]) - len(lines[start].lstrip())
            for i in range(start + 1, len(lines)):
                stripped = lines[i].strip()
                if not stripped or stripped.startswith('#'):
                    continue
                current_indent = len(lines[i]) - len(lines[i].lstrip())
                if current_indent <= base_indent:
                    return i
            return len(lines)
        else:
            # JS/TS: 简单匹配花括号
            brace_count = 0
            started = False
            for i in range(start, len(lines)):
                for ch in lines[i]:
                    if ch == '{':
                        brace_count += 1
                        started = True
                    elif ch == '}':
                        brace_count -= 1
                if started and brace_count <= 0:
                    return i
            return len(lines)

    # ==================== 代码质量审查 ====================

    def _review_quality(self, content: str, lines: List[str], ext: str) -> Dict[str, Any]:
        """审查代码质量"""
        issues = []
        score = 100

        # 1. 命名规范
        for i, line in enumerate(lines):
            stripped = line.strip()
            if not stripped or stripped.startswith('#') or stripped.startswith('//'):
                continue

            # Python 变量命名 (camelCase 警告)
            if ext == '.py':
                if re.search(r'(?<!def )\b[a-z]+[A-Z]\w*\s*=', stripped) and not re.search(r'class |def |import ', stripped):
                    issues.append(ReviewIssue(
                        "quality", "low", i + 1,
                        "变量名使用 camelCase，建议使用 snake_case",
                        "Python 变量名推荐使用 snake_case"
                    ))
                    score -= 1

            # JS/TS 变量命名
            if ext in ['.js', '.ts']:
                if re.search(r'const\s+[A-Z_]+\s*=', stripped) and not re.search(r'export ', stripped):
                    # 常量使用 UPPER_CASE 是好的，但如果是对象/函数则不合适
                    pass

        # 2. 错误处理
        if ext == '.py':
            # 裸 except
            for i, line in enumerate(lines):
                if re.search(r'\bexcept\s*:', line):
                    issues.append(ReviewIssue(
                        "quality", "high", i + 1,
                        "裸 except 会捕获所有异常",
                        "建议指定具体异常类型: except (ValueError, TypeError):"
                    ))
                    score -= 5

            # 空 except 块
            for i, line in enumerate(lines):
                if re.search(r'\bexcept\b', line):
                    if i + 1 < len(lines) and lines[i+1].strip() in ['pass', '']:
                        issues.append(ReviewIssue(
                            "quality", "high", i + 1,
                            "异常被静默忽略",
                            "至少应记录日志"
                        ))
                        score -= 8

        # 3. TODO/FIXME
        for i, line in enumerate(lines):
            if 'TODO' in line:
                issues.append(ReviewIssue(
                    "quality", "low", i + 1,
                    "存在 TODO 标记",
                    "建议尽快完成"
                ))
                score -= 1
            if 'FIXME' in line:
                issues.append(ReviewIssue(
                    "quality", "medium", i + 1,
                    "存在 FIXME 标记",
                    "需要修复"
                ))
                score -= 3

        # 4. 硬编码值
        for i, line in enumerate(lines):
            if re.search(r'(?:password|secret|token|api_key)\s*=\s*["\'][^"\']{6,}["\']', line, re.I):
                issues.append(ReviewIssue(
                    "quality", "high", i + 1,
                    "硬编码敏感信息",
                    "使用环境变量或配置文件"
                ))
                score -= 10

        # 5. 函数复杂度 (简化圈复杂度)
        for i, line in enumerate(lines):
            if re.search(r'def\s+\w+|function\s+\w+|const\s+\w+\s*=\s*(?:async\s+)?\(', line):
                # 计算分支数
                func_lines = []
                for j in range(i, min(i + 100, len(lines))):
                    func_lines.append(lines[j])
                    if ext == '.py' and j > i and lines[j].strip() and not lines[j].startswith((' ', '\t')):
                        break
                    if ext in ['.js', '.ts'] and '}' in lines[j] and j > i:
                        break

                branch_count = sum(1 for l in func_lines if re.search(r'\b(if|elif|else|for|while|and|or|case|catch)\b', l))
                if branch_count > 10:
                    func_name = re.search(r'(?:def\s+|function\s+|const\s+)(\w+)', line)
                    name = func_name.group(1) if func_name else "unknown"
                    issues.append(ReviewIssue(
                        "quality", "medium", i + 1,
                        f"函数 {name} 复杂度过高 (分支数: {branch_count})",
                        "建议拆分为多个小函数"
                    ))
                    score -= 5

        return {"issues": [str(i) for i in issues], "score": max(0, score)}

    # ==================== 执行效率审查 ====================

    def _review_efficiency(self, content: str, lines: List[str], ext: str) -> Dict[str, Any]:
        """审查执行效率"""
        issues = []
        score = 100

        # 1. 循环中的低效操作
        for i, line in enumerate(lines):
            # Python: 循环中的字符串拼接
            if ext == '.py' and re.search(r'\bfor\b', line):
                # 检查循环体内是否有 += 字符串拼接
                for j in range(i + 1, min(i + 10, len(lines))):
                    if re.search(r'\+=\s*["\']', lines[j]):
                        issues.append(ReviewIssue(
                            "efficiency", "medium", j + 1,
                            "循环中使用 += 拼接字符串",
                            "建议使用 list + join 或 StringIO"
                        ))
                        score -= 5
                        break

            # Python: 循环中的重复查找
            if ext == '.py' and re.search(r'\bfor\b', line):
                for j in range(i + 1, min(i + 10, len(lines))):
                    if re.search(r'\.(find|index|count|search)\(', lines[j]):
                        # 可能是低效的重复查找
                        pass

        # 2. 不必要的导入
        imported = set()
        used = set()
        if ext == '.py':
            for m in re.finditer(r'^(?:from\s+[\w.]+\s+)?import\s+([\w.]+)', content, re.MULTILINE):
                imported.add(m.group(1).split('.')[0])
            # 简单检查使用
            for imp in imported:
                if content.count(imp) <= 1:  # 只在 import 行出现
                    issues.append(ReviewIssue(
                        "efficiency", "low", 0,
                        f"可能未使用的导入: {imp}",
                        "移除未使用的导入"
                    ))
                    score -= 1

        # 3. 数据库查询在循环中
        for i, line in enumerate(lines):
            if re.search(r'\bfor\b', line):
                for j in range(i + 1, min(i + 15, len(lines))):
                    if re.search(r'(?:\.query\(|\.execute\(|\.find\(|\.findOne\(|\.save\(|\.create\()', lines[j]):
                        issues.append(ReviewIssue(
                            "efficiency", "high", j + 1,
                            "循环中执行数据库操作",
                            "建议批量操作或使用 IN 查询"
                        ))
                        score -= 10
                        break

        # 4. 同步 IO 在异步上下文中
        if ext == '.py':
            if 'async def' in content:
                for i, line in enumerate(lines):
                    if 'async def' in line:
                        func_start = i
                        func_end = self._find_func_end(lines, i, ext)
                        for j in range(func_start, func_end):
                            if re.search(r'\bopen\s*\(|time\.sleep\b|os\.system\b', lines[j]):
                                issues.append(ReviewIssue(
                                    "efficiency", "medium", j + 1,
                                    "异步函数中使用同步阻塞操作",
                                    "使用 aiofiles / asyncio.sleep 替代"
                                ))
                                score -= 5

        # 5. 大对象创建
        for i, line in enumerate(lines):
            if re.search(r'(?:range\(\d{7,})', line):
                issues.append(ReviewIssue(
                    "efficiency", "medium", i + 1,
                    "创建大范围对象",
                    "考虑使用生成器或分块处理"
                ))
                score -= 3

        return {"issues": [str(i) for i in issues], "score": max(0, score)}

    # ==================== 综合报告 ====================

    def generate_report(self, file_path: Path, dimensions: Optional[List[str]] = None) -> str:
        """生成综合审查报告"""
        result = self.review_file(file_path, dimensions)
        if "error" in result:
            return result["error"]

        lines = [
            "=" * 60,
            f"三维度代码审查: {result['file']}",
            "=" * 60,
            "",
        ]

        for dim in ["reuse", "quality", "efficiency"]:
            dim_data = result[dim]
            dim_labels = {"reuse": "代码复用", "quality": "代码质量", "efficiency": "执行效率"}
            label = dim_labels[dim]
            score = dim_data["score"]
            issues = dim_data["issues"]

            icon = "✅" if score >= 80 else "⚠️" if score >= 60 else "❌"
            lines.append(f"{icon} {label}: {score}/100")

            if issues:
                for issue in issues:
                    lines.append(f"   - {issue}")
            lines.append("")

        lines.append(f"总计: {result['total_issues']} 个问题")
        lines.append("=" * 60)

        return "\n".join(lines)


# ============================================================
# 原有 CLI 函数 (向后兼容)
# ============================================================

def review_code(file_path: Optional[str] = None, check_related=False):
    print("\n" + "="*50 + "\n代码审查\n" + "="*50)
    if file_path:
        files = [Path(file_path)]
    else:
        files = [f for f in PROJECT_ROOT.rglob('*') if f.suffix in ['.py','.js','.ts'] and '.devtoolkit' not in str(f)]
    if not files: print("无文件"); return
    total = 0
    for f in files[:20]:
        print(f"\n{f.relative_to(PROJECT_ROOT)}")
        if not check_syntax(f)["passed"]:
            print("  语法错误"); total += 1; continue
        issues = check_issues(f)
        for i in issues: print(f"  {i}")
        total += len(issues)
        if check_related:
            r = find_related(f)
            if r['imported_by']: print(f"  被{r['imported_by']}个文件导入")
    print(f"\n完成: {len(files)}文件, {total}问题")


def review_three_dim(file_path: Optional[str] = None,
                     dimension: Optional[str] = None,
                     all_files: bool = False):
    """CLI: 三维度代码审查"""
    reviewer = ThreeDimReview()
    dims = None
    if dimension:
        dim_map = {"reuse": ["reuse"], "quality": ["quality"], "efficiency": ["efficiency"]}
        dims = dim_map.get(dimension)

    if file_path:
        report = reviewer.generate_report(Path(file_path), dims)
        print(report)
    elif all_files:
        files = [f for f in PROJECT_ROOT.rglob('*') if f.suffix in ['.py','.js','.ts'] and '.devtoolkit' not in str(f)]
        total_issues = 0
        for f in files[:20]:
            result = reviewer.review_file(f, dims)
            if "error" not in result:
                total_issues += result["total_issues"]
                # 简洁输出
                reuse_s = result["reuse"]["score"]
                quality_s = result["quality"]["score"]
                eff_s = result["efficiency"]["score"]
                icon = "✅" if result["total_issues"] == 0 else "⚠️"
                print(f"{icon} {f.relative_to(PROJECT_ROOT)}  复用:{reuse_s} 质量:{quality_s} 效率:{eff_s}  问题:{result['total_issues']}")
        print(f"\n总计: {len(files[:20])} 文件, {total_issues} 问题")
    else:
        print("用法:")
        print("  devtoolkit review code --file path.py --dim all")
        print("  devtoolkit review code --file path.py --dim reuse")
        print("  devtoolkit review code --file path.py --dim quality")
        print("  devtoolkit review code --file path.py --dim efficiency")
        print("  devtoolkit review code --all")

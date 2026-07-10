# -*- coding: utf-8 -*-
"""测试生成器 - Test Generator (增强版)
基于GitHub热门项目优化:
- AI测试生成 (PyTestAI风格)
- Mock模板生成 (mockito-python风格)
- 边界值测试生成
- 多框架支持 (pytest/jest/playwright)
- 参数化测试生成
"""
import os
import json
import subprocess
from pathlib import Path
from typing import List, Optional, Dict, Any


class TestGenerator:
    """AI驱动测试生成器"""
    
    def __init__(self, project_root: Optional[str] = None, llm_provider: str = "openai"):
        self.project_root = Path(project_root) if project_root else Path.cwd()
        self.llm_provider = llm_provider
        self._load_config()
    
    def _load_config(self):
        """加载配置"""
        config_path = self.project_root / ".devtoolkit" / "config.json"
        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                self.config = json.load(f)
        else:
            self.config = {}
    
    # ==================== 核心功能 ====================
    
    def generate_for_file(
        self,
        file_path: str,
        test_type: str = "pytest",
        framework: str = "pytest",
        include_mocks: bool = True,
        edge_cases: bool = True
    ) -> Dict[str, Any]:
        """为指定文件生成测试"""
        source_file = self.project_root / file_path
        if not source_file.exists():
            return {"error": f"文件不存在: {file_path}"}
        
        with open(source_file, 'r', encoding='utf-8') as f:
            source_code = f.read()
        
        analysis = self._analyze_source(source_code)
        
        # 根据框架生成测试
        if framework == "pytest":
            test_code = self._generate_pytest(source_code, analysis, include_mocks, edge_cases)
        elif framework == "jest":
            test_code = self._generate_jest(source_code, analysis, include_mocks, edge_cases)
        elif framework == "playwright":
            test_code = self._generate_playwright(source_code, analysis)
        elif framework == "cypress":
            test_code = self._generate_cypress(source_file.name)
        else:
            test_code = self._generate_pytest(source_code, analysis, include_mocks, edge_cases)
        
        test_file = self._get_test_path(source_file, framework)
        test_file.parent.mkdir(exist_ok=True)
        
        with open(test_file, 'w', encoding='utf-8') as f:
            f.write(test_code)
        
        return {
            "source_file": str(source_file),
            "test_file": str(test_file),
            "analysis": analysis,
            "framework": framework,
            "status": "success"
        }
    
    def _analyze_source(self, code: str) -> Dict[str, Any]:
        """分析源代码结构"""
        analysis = {
            "functions": [],
            "classes": [],
            "imports": [],
            "exports": [],
            "async_functions": [],
            "decorators": []
        }
        
        lines = code.split("\n")
        in_class = None
        
        for i, line in enumerate(lines):
            stripped = line.strip()
            
            # 检测导入
            if stripped.startswith("import ") or stripped.startswith("from "):
                analysis["imports"].append(stripped)
            
            # 检测装饰器
            if stripped.startswith("@"):
                analysis["decorators"].append(stripped)
            
            # 检测类
            if stripped.startswith("class "):
                class_name = stripped.split("(")[0].replace("class ", "").strip()
                analysis["classes"].append({
                    "name": class_name,
                    "line": i + 1
                })
                in_class = class_name
            
            # 检测函数
            if "def " in stripped or "async def " in stripped:
                is_async = "async def " in stripped
                func_name = stripped.split("(")[0].replace("def ", "").replace("async def ", "").strip()
                
                func_info = {
                    "name": func_name,
                    "line": i + 1,
                    "class": in_class,
                    "async": is_async
                }
                
                analysis["functions"].append(func_info)
                if is_async:
                    analysis["async_functions"].append(func_info)
        
        return analysis
    
    # ==================== Pytest生成 ====================
    
    def _generate_pytest(
        self,
        source_code: str,
        analysis: Dict[str, Any],
        include_mocks: bool,
        edge_cases: bool
    ) -> str:
        """生成pytest测试代码"""
        
        lines = [
            "# -*- coding: utf-8 -*-",
            '"""Auto-generated tests for ' + analysis["classes"][0]["name"] if analysis["classes"] else "module",
            '"""',
            "",
            "import pytest",
            "from unittest.mock import Mock, patch, MagicMock",
            ""
        ]
        
        # 生成类测试
        for cls in analysis["classes"]:
            lines.append(f"class Test{cls['name']}:")
            lines.append(f'    """Test {cls["name"]} class"""')
            lines.append("")
            
            for func in analysis["functions"]:
                if func.get("class") == cls["name"]:
                    lines.extend(self._generate_pytest_function(func, include_mocks, edge_cases))
            
            lines.append("")
        
        # 生成独立函数测试
        standalone_funcs = [f for f in analysis["functions"] if f.get("class") is None]
        if standalone_funcs:
            lines.append("class TestStandaloneFunctions:")
            lines.append('    """Test standalone functions"""')
            lines.append("")
            
            for func in standalone_funcs:
                lines.extend(self._generate_pytest_function(func, include_mocks, edge_cases))
        
        return "\n".join(lines)
    
    def _generate_pytest_function(
        self,
        func: Dict[str, Any],
        include_mocks: bool,
        edge_cases: bool
    ) -> List[str]:
        """生成单个函数测试"""
        func_name = func["name"]
        is_async = func.get("async", False)
        
        lines = []
        
        # 基本测试
        test_prefix = "test_" if not is_async else "test_"
        lines.append(f"    def {test_prefix}{func_name}_basic(self):")
        lines.append(f'        """Basic test for {func_name}"""')
        lines.append(f"        # TODO: Implement test")
        lines.append(f"        pass")
        lines.append("")
        
        # 边界用例
        if edge_cases:
            lines.append(f"    def {test_prefix}{func_name}_edge_cases(self):")
            lines.append(f'        """Edge cases for {func_name}"""')
            lines.append(f"        # TODO: Add edge cases:")
            lines.append(f"        # - None/empty input")
            lines.append(f"        # - Extreme values")
            lines.append(f"        # - Type errors")
            lines.append(f"        pass")
            lines.append("")
        
        # Mock测试
        if include_mocks:
            lines.append(f"    def {test_prefix}{func_name}_with_mocks(self):")
            lines.append(f'        """Mock test for {func_name}"""')
            lines.append(f"        # TODO: Add mock dependencies")
            lines.append(f"        mock_dep = Mock()")
            lines.append(f"        # result = {func_name}(mock_dep)")
            lines.append(f"        pass")
            lines.append("")
        
        # 异步测试
        if is_async:
            lines.append(f"    @pytest.mark.asyncio")
            lines.append(f"    async def {test_prefix}{func_name}_async(self):")
            lines.append(f'        """Async test for {func_name}"""')
            lines.append(f"        # TODO: Implement async test")
            lines.append(f"        pass")
            lines.append("")
        
        return lines
    
    # ==================== Jest生成 ====================
    
    def _generate_jest(
        self,
        source_code: str,
        analysis: Dict[str, Any],
        include_mocks: bool,
        edge_cases: bool
    ) -> str:
        """生成Jest测试 (参考: facebook/jest)"""
        
        lines = [
            "// Auto-generated tests",
            "",
            "describe('" + (analysis["classes"][0]["name"] if analysis["classes"] else "Module") + "', () => {",
            ""
        ]
        
        for func in analysis["functions"]:
            func_name = func["name"]
            
            lines.append(f"  describe('{func_name}', () => {{")
            
            # 基本测试
            lines.append("    it('should work', () => {")
            lines.append("      // TODO: implement test")
            lines.append("      expect(true).toBe(true);")
            lines.append("    });")
            lines.append("")
            
            # Mock测试
            if include_mocks:
                lines.append("    it('should work with mocks', () => {")
                lines.append("      const mockFn = jest.fn();")
                lines.append("      // TODO: implement mock test")
                lines.append("    });")
                lines.append("")
            
            lines.append("  });")
            lines.append("")
        
        lines.append("});")
        
        return "\n".join(lines)
    
    # ==================== Playwright生成 ====================
    
    def _generate_playwright(self, source_code: str, analysis: Dict[str, Any]) -> str:
        """生成Playwright测试 (参考: microsoft/playwright)"""
        
        lines = [
            "import { test, expect } from '@playwright/test';",
            "",
            "// Auto-generated Playwright tests",
            ""
        ]
        
        for cls in analysis["classes"]:
            lines.append(f"test.describe('{cls['name']}', () => {{")
            
            for func in analysis["functions"]:
                if func.get("class") == cls["name"]:
                    func_name = func["name"]
                    lines.append(f"  test('{func_name}', async ({{ page }}) => {{")
                    lines.append(f"    // TODO: implement {func_name} test")
                    lines.append(f"    await page.goto('/');")
                    lines.append(f"  }});")
                    lines.append("")
            
            lines.append("});")
            lines.append("")
        
        return "\n".join(lines)
    
    # ==================== Cypress生成 ====================
    
    def _generate_cypress(self, source_name: str) -> str:
        """生成Cypress测试 (参考: cypress-io/cypress)"""
        
        lines = [
            "// Auto-generated Cypress tests",
            "",
            "describe('" + source_name + "', () => {",
            "  beforeEach(() => {",
            "    cy.visit('/')",
            "  });",
            "",
            "  it('should work', () => {",
            "    // TODO: implement test",
            "    cy.get('body').should('exist');",
            "  });",
            "",
            "});"
        ]
        
        return "\n".join(lines)
    
    # ==================== Mock模板 ====================
    
    def generate_mock_template(self, class_name: str, dependencies: List[str]) -> str:
        """生成Mock模板 (参考: kaste/mockito-python风格)"""
        
        lines = [
            "# Mock templates for " + class_name,
            "from unittest.mock import Mock, MagicMock, patch",
            "",
            ""
        ]
        
        for dep in dependencies:
            dep_name = dep.split(".")[-1]
            lines.append(f"# Mock {dep}")
            lines.append(f"mock_{dep_name} = Mock()")
            lines.append(f"mock_{dep_name}.{dep_name}_behavior = Mock(return_value=None)")
            lines.append("")
        
        return "\n".join(lines)
    
    def generate_api_mock(self, endpoint: str, method: str = "GET") -> str:
        """生成API Mock (参考: mswjs/msw, h2non/pook风格)"""
        
        if method.upper() == "GET":
            return f'''# API Mock for {endpoint}
import pook

{endpoint}
get = pook.get("{endpoint}")
response = pook.response(
    status=200,
    json={{
        "data": "mocked data"
    }}
)

# Usage:
# with get: response:
#     result = requests.get("{endpoint}")
'''
        else:
            return f'''# API Mock for {endpoint}
pook.on("{method.upper()}", "{endpoint}")
'''
    
    # ==================== 参数化测试 ====================
    
    def generate_parametrized(
        self,
        func_name: str,
        test_cases: List[Dict[str, Any]]
    ) -> str:
        """生成参数化测试"""
        
        lines = [
            "import pytest",
            "",
            f"@pytest.mark.parametrize(",
            f'    "input_,expected",',
            "    ["
        ]
        
        for case in test_cases:
            input_str = repr(case.get("input"))
            expected_str = repr(case.get("expected"))
            lines.append(f"        ({input_str}, {expected_str}),")
        
        lines.append("    ]")
        lines.append(")")
        lines.append(f"def test_{func_name}(input_, expected):")
        lines.append(f"    assert {func_name}(input_) == expected")
        
        return "\n".join(lines)
    
    def generate_boundary_cases(self, func_name: str, param_name: str, param_type: str) -> str:
        """生成边界值测试"""
        
        if param_type in ["int", "float"]:
            cases = [
                {"input": 0, "expected": "edge"},
                {"input": -1, "expected": "edge"},
                {"input": 1, "expected": "normal"},
                {"input": 999999999, "expected": "extreme"},
            ]
        elif param_type == "str":
            cases = [
                {"input": "", "expected": "empty"},
                {"input": "a", "expected": "single"},
                {"input": "a" * 1000, "expected": "long"},
            ]
        elif param_type == "list":
            cases = [
                {"input": [], "expected": "empty"},
                {"input": [None], "expected": "null"},
                {"input": [1, 2, 3], "expected": "normal"},
            ]
        else:
            cases = [
                {"input": None, "expected": "null"},
            ]
        
        return self.generate_parametrized(func_name, cases)
    
    # ==================== AI生成 ====================
    
    def generate_with_ai(
        self,
        file_path: str,
        api_key: Optional[str] = None,
        model: str = "gpt-4"
    ) -> Dict[str, Any]:
        """使用AI生成测试 (增强版)
        
        支持:
        1. OpenAI API (OPENAI_API_KEY)
        2. DeepSeek API (DEEPSEEK_API_KEY)
        3. Ollama 本地模型 (OLLAMA_BASE_URL)
        4. 本地规则引擎降级 (无 API 时)
        """
        source_file = self.project_root / file_path
        if not source_file.exists():
            return {"error": f"文件不存在: {file_path}"}
        
        with open(source_file, 'r', encoding='utf-8') as f:
            source_code = f.read()
        
        # 自动检测 API 密钥
        if not api_key:
            api_key = os.environ.get("OPENAI_API_KEY") or os.environ.get("DEEPSEEK_API_KEY")
        
        # 检测 AI 服务
        service = self._detect_ai_service(api_key)
        
        if service["type"] == "local":
            # 本地规则引擎降级
            print("  [INFO] 未检测到 AI API，使用本地规则引擎生成测试")
            return self.generate_for_file(file_path, framework="pytest")
        
        # 构建 prompt
        prompt = self._build_test_prompt(source_code, source_file.suffix)
        
        # 调用 AI
        return self._call_ai_api(prompt, service, file_path)
    
    def _detect_ai_service(self, api_key: Optional[str]) -> Dict[str, Any]:
        """自动检测可用的 AI 服务"""
        # 1. 检查 Ollama 本地服务
        try:
            import urllib.request
            req = urllib.request.Request(os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434") + "/api/tags")
            urllib.request.urlopen(req, timeout=3)
            return {"type": "ollama", "url": os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434"), "model": "qwen2.5-coder"}
        except:
            pass
        
        # 2. 检查 OpenAI / DeepSeek
        if api_key:
            if os.environ.get("DEEPSEEK_API_KEY"):
                return {"type": "deepseek", "api_key": api_key, "url": "https://api.deepseek.com/v1/chat/completions", "model": "deepseek-coder"}
            return {"type": "openai", "api_key": api_key, "url": "https://api.openai.com/v1/chat/completions", "model": "gpt-4o-mini"}
        
        return {"type": "local"}
    
    def _build_test_prompt(self, source_code: str, file_ext: str) -> str:
        """构建 AI 测试生成 prompt"""
        if file_ext == ".py":
            return f"""You are an expert Python test engineer. Generate comprehensive pytest test cases for this code:

```python
{source_code}
```

Requirements:
1. Test every function and method individually
2. Include edge cases (empty input, None, extreme values, type errors)
3. Use pytest fixtures for common setup
4. Mock all external dependencies (database, API, file system)
5. Add descriptive docstrings to each test
6. Test both happy path and error conditions
7. Use parameterized tests where applicable (@pytest.mark.parametrize)
8. Follow AAA pattern (Arrange, Act, Assert)
9. Include type hints in test signatures

Output ONLY the test code, no explanations outside the code block.
"""
        elif file_ext in [".js", ".ts"]:
            framework = "jest" if file_ext == ".js" else "jest"
            return f"""You are an expert {framework.upper()} test engineer. Generate comprehensive test cases for this code:

```{file_ext.replace('.ts', 'typescript').replace('.js', 'javascript')}
{source_code}
```

Requirements:
1. Test every function and method
2. Include edge cases
3. Mock all dependencies with jest.fn()
4. Use describe/it blocks for organization
5. Test error conditions
6. Use async/await for async functions

Output ONLY the test code.
"""
        else:
            return f"""Generate comprehensive unit tests for this code:

{source_code}

Include edge cases, error conditions, and normal usage.
"""
    
    def _call_ai_api(self, prompt: str, service: Dict, file_path: str) -> Dict[str, Any]:
        """调用 AI API 生成测试"""
        try:
            import urllib.request
            import json as json_mod
            
            if service["type"] == "ollama":
                return self._call_ollama(prompt, service, file_path)
            
            # OpenAI / DeepSeek compatible API
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {service['api_key']}"
            }
            data = json_mod.dumps({
                "model": service["model"],
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.2,
                "max_tokens": 4000
            }).encode('utf-8')
            
            req = urllib.request.Request(service["url"], data=data, headers=headers, method="POST")
            
            with urllib.request.urlopen(req, timeout=60) as resp:
                result = json_mod.loads(resp.read().decode('utf-8'))
            
            content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
            
            # 提取代码块
            test_code = self._extract_code(content)
            if not test_code:
                test_code = content
            
            # 写入测试文件
            source_file = self.project_root / file_path
            test_file = self._get_test_path(source_file, "pytest" if source_file.suffix == ".py" else "jest")
            test_file.parent.mkdir(parents=True, exist_ok=True)
            with open(test_file, 'w', encoding='utf-8') as f:
                f.write(test_code)
            
            return {
                "status": "success",
                "source_file": str(source_file),
                "test_file": str(test_file),
                "service": service["type"],
                "model": service["model"],
                "lines": len(test_code.split("\n"))
            }
        
        except Exception as e:
            print(f"  [WARN] AI 调用失败: {e}，降级到本地规则引擎")
            return self.generate_for_file(file_path, framework="pytest")
    
    def _call_ollama(self, prompt: str, service: Dict, file_path: str) -> Dict[str, Any]:
        """调用 Ollama 本地模型"""
        import urllib.request
        import json as json_mod
        
        url = service["url"] + "/api/generate"
        data = json_mod.dumps({
            "model": service["model"],
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.2, "num_predict": 4000}
        }).encode('utf-8')
        
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
        
        with urllib.request.urlopen(req, timeout=120) as resp:
            result = json_mod.loads(resp.read().decode('utf-8'))
        
        content = result.get("response", "")
        test_code = self._extract_code(content)
        if not test_code:
            test_code = content
        
        source_file = self.project_root / file_path
        test_file = self._get_test_path(source_file, "pytest" if source_file.suffix == ".py" else "jest")
        test_file.parent.mkdir(parents=True, exist_ok=True)
        with open(test_file, 'w', encoding='utf-8') as f:
            f.write(test_code)
        
        return {
            "status": "success",
            "source_file": str(source_file),
            "test_file": str(test_file),
            "service": "ollama",
            "model": service["model"],
            "lines": len(test_code.split("\n"))
        }
    
    def _extract_code(self, content: str) -> str:
        """从 AI 响应中提取代码块"""
        import re
        # 匹配 ```python ... ``` 或 ```javascript ... ``` 或 ``` ... ```
        match = re.search(r'```(?:\w+)?\n(.*?)```', content, re.DOTALL)
        if match:
            return match.group(1).strip()
        return content.strip()
    
    # ==================== 未覆盖代码生成 ====================
    
    def generate_missing_tests(self) -> Dict[str, Any]:
        """为未覆盖代码生成测试"""
        coverage_file = self.project_root / "coverage.json"
        
        if not coverage_file.exists():
            return {"error": "请先运行覆盖率测试: devtoolkit test run --cov"}
        
        with open(coverage_file, 'r', encoding='utf-8') as f:
            coverage_data = json.load(f)
        
        missing_files = []
        
        for file_path, data in coverage_data.get("files", {}).items():
            missing_lines = list(data.get("missing_lines", {}).keys())
            
            if missing_lines:
                missing_files.append({
                    "file": file_path,
                    "missing_lines": missing_lines[:10]
                })
        
        results = []
        for mf in missing_files:
            result = self.generate_for_file(mf["file"])
            results.append(result)
        
        return {
            "missing_files": len(missing_files),
            "generated": results
        }
    
    def _get_test_path(self, source_file: Path, framework: str) -> Path:
        """获取测试文件路径"""
        
        if framework in ["jest", "playwright", "cypress"]:
            test_dir = self.project_root / "tests" or self.project_root
        else:
            test_dir = source_file.parent / "tests"
            test_dir.mkdir(exist_ok=True)
        
        if framework == "pytest":
            test_name = f"test_{source_file.stem}.py"
        elif framework == "jest":
            test_name = f"{source_file.stem}.test.js"
        elif framework == "playwright":
            test_name = f"{source_file.stem}.spec.ts"
        elif framework == "cypress":
            test_name = f"{source_file.stem}.cy.js"
        else:
            test_name = f"test_{source_file.stem}.py"
        
        return test_dir / test_name


# CLI函数
def generate_tests(
    file_path: Optional[str] = None,
    missing: bool = False,
    framework: str = "pytest",
    mock: bool = False,
    param: bool = False,
    ai: bool = False
):
    """CLI测试生成"""
    generator = TestGenerator()
    
    if missing:
        print("为未覆盖代码生成测试...")
        result = generator.generate_missing_tests()
        if "error" in result:
            print(f"错误: {result['error']}")
        else:
            print(f"生成完成! 处理了 {result['missing_files']} 个文件")
    
    elif mock and file_path:
        # 生成Mock模板
        print(f"为 {file_path} 生成Mock模板...")
        deps = ["database", "api", "cache"]  # 可以从分析中提取
        mock_code = generator.generate_mock_template("ClassName", deps)
        print(mock_code)
    
    elif param and file_path:
        # 生成参数化测试
        print(f"为 {file_path} 生成参数化测试...")
        param_code = generator.generate_boundary_cases("function_name", "param", "int")
        print(param_code)
    
    elif ai and file_path:
        # AI生成
        print(f"使用AI为 {file_path} 生成测试...")
        result = generator.generate_with_ai(file_path)
        if "error" in result:
            print(f"错误: {result['error']}")
        else:
            print(f"测试已生成!")
    
    elif file_path:
        print(f"为 {file_path} 生成测试...")
        result = generator.generate_for_file(file_path, framework=framework)
        if "error" in result:
            print(f"错误: {result['error']}")
        else:
            print(f"测试已生成: {result['test_file']}")
    
    else:
        print("用法:")
        print("  --file <path>          为文件生成测试")
        print("  --missing              为未覆盖代码生成测试")
        print("  --mock --file <path>   生成Mock模板")
        print("  --param --file <path>  生成参数化测试")
        print("  --ai --file <path>     使用AI生成测试")
        print("  --framework pytest|jest|playwright|cypress")

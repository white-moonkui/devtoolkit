# DevToolkit 2.0 - Modern Developer Toolkit

基于GitHub成熟方案的统一开发工具集合，整合Vitest、Playwright、ESLint、Semgrep等最佳工具。

## ✨ 特性

- 🧪 **测试**: Vitest/Jest/Playwright/pytest 多框架支持
- 🔍 **代码检查**: ESLint/Biome/Ruff 自动检测
- 🔒 **安全扫描**: Semgrep + Snyk + truffleHog
- 📊 **覆盖率**: c8/coverage.py 集成
- ⭐ **错误进化**: 记录、复习、同步错误（核心价值）
- 🤖 **AI增强**: 测试生成、代码审查
- 🔧 **CI/CD**: 自动生成GitHub Actions工作流
- 🔌 **插件系统**: 可扩展架构

## 📦 安装

```bash
# 全局安装
npm install -g @devtoolkit/cli

# 或在项目中安装
npm install --save-dev @devtoolkit/cli
```

## 🚀 快速开始

```bash
# 初始化项目
devtoolkit init

# 运行测试
devtoolkit test

# 代码检查
devtoolkit lint --fix

# 安全扫描
devtoolkit security --all

# 错误进化管理
devtoolkit evolution review

# 运行所有检查
devtoolkit check
```

## 📋 命令参考

### 测试 (test)

```bash
devtoolkit test                      # 自动检测框架
devtoolkit test --framework jest     # 指定框架
devtoolkit test --coverage           # 带覆盖率
devtoolkit test --watch              # 监听模式
devtoolkit test --changed            # 只运行变更相关测试
```

### 代码检查 (lint)

```bash
devtoolkit lint                      # 检查代码
devtoolkit lint --fix                # 自动修复
devtoolkit lint --staged             # 只检查暂存文件
```

### 安全扫描 (security)

```bash
devtoolkit security --sast           # SAST扫描 (Semgrep)
devtoolkit security --sca            # 依赖扫描 (Snyk/npm audit)
devtoolkit security --secrets        # 密钥检测 (truffleHog)
devtoolkit security --all            # 全部扫描
```

### 覆盖率 (coverage)

```bash
devtoolkit coverage                  # 生成覆盖率
devtoolkit coverage --threshold 80   # 设置最低门槛
```

### 错误进化 (evolution) ⭐ 核心功能

```bash
devtoolkit evolution add -m "Error message" -t test
devtoolkit evolution list            # 列出所有错误
devtoolkit evolution list --new      # 只显示新错误
devtoolkit evolution review          # 强制复习
devtoolkit evolution search keyword  # 搜索错误
devtoolkit evolution analyze         # 分析错误模式
devtoolkit evolution sync --pull     # 从共享拉取
devtoolkit evolution sync --push     # 推送到共享
```

### AI增强 (ai)

```bash
devtoolkit ai test src/api.js        # 生成测试
devtoolkit ai review src/api.js      # 代码审查
devtoolkit ai analyze "Error msg"    # 分析错误
```

### CI/CD (ci)

```bash
devtoolkit ci init                   # 生成GitHub Actions
devtoolkit ci init --template python # 指定模板
devtoolkit ci validate               # 验证配置
```

### 综合检查 (check)

```bash
devtoolkit check                     # 运行所有检查
devtoolkit check --skip-security     # 跳过安全扫描
```

## ⚙️ 配置

创建 `.devtoolkitrc.json`:

```json
{
    "plugins": [],
    "test": {
        "framework": "auto",
        "coverage": { "threshold": 80 }
    },
    "lint": {
        "extensions": [".js", ".ts", ".py"]
    },
    "security": {
        "severity": "high",
        "scanners": ["semgrep", "trufflehog"]
    },
    "evolution": {
        "review": { "required": true },
        "sync": { "auto": true }
    },
    "ai": {
        "provider": "openai",
        "features": {
            "testGeneration": true,
            "codeReview": true
        }
    }
}
```

## 🔌 插件开发

```javascript
// my-plugin.js
module.exports = {
    name: 'my-plugin',
    version: '1.0.0',
    description: 'My custom plugin',

    register(context) {
        // Register command
        context.registerCommand('my:command', 'My custom command', async options => {
            // Implementation
        });

        // Register hook
        context.registerHook('before:test', async ctx => {
            // Before test hook
        });
    },
};
```

## 📊 与GitHub成熟方案集成

| 功能     | 集成工具          | 说明                 |
| -------- | ----------------- | -------------------- |
| 单元测试 | Vitest            | 10x faster than Jest |
| E2E测试  | Playwright        | 多浏览器支持         |
| 代码检查 | ESLint/Biome/Ruff | 自动检测             |
| 安全扫描 | Semgrep           | 免费SAST             |
| 依赖扫描 | Snyk/npm audit    | 漏洞检测             |
| 密钥检测 | truffleHog        | 防止泄露             |
| 覆盖率   | c8/coverage.py    | V8原生               |
| 错误追踪 | Sentry/GlitchTip  | 生产级               |

## ⭐ 错误进化系统

DevToolkit 2.0的核心价值是**错误进化系统**:

1. **记录**: 自动记录测试和运行时错误
2. **分类**: 按类型(test/dev/runtime)和类别分类
3. **复习**: 强制复习机制，防止重复错误
4. **同步**: 跨项目、跨团队共享错误经验
5. **分析**: 错误模式识别和趋势分析

```bash
# 开发前必做
devtoolkit evolution review

# 记录新错误
devtoolkit evolution add -m "TypeError: Cannot read property" -t test -c test_assert

# 分析模式
devtoolkit evolution analyze
```

## 📄 License

MIT

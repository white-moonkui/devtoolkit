# DevToolkit - AI辅助开发工具包 v1.3.0

> 统一CLI整合GitHub最佳工具（Vitest、Playwright、ESLint、Semgrep、truffleHog）。
> 核心功能：**错误进化** — 记录错误、强制复习、跨项目同步，让团队快速积累经验。
> `devtoolkit check` 一条命令搞定 lint + 测试 + 安全扫描 + 错误复习。
> 自动识别技术栈（JS/TS/Python），生成CI配置，AI辅助测试生成和代码审查。
>
> **差异化**：大多数工具只是封装命令。这个工具**记住你的bug并强制你学习**。
> 强制复习机制在问题上线前捕获重复模式。

---

## 快速开始

```bash
# 安装
cd devtoolkit
pip install -e .

# 初始化
python -m devtoolkit init

# 一体化检查（核心命令）
python -m devtoolkit check
```

---

## 核心命令

### `devtoolkit check` — 一体化检查

一条命令完成 lint + 测试 + 安全扫描 + 错误复习：

```bash
# 完整检查
python -m devtoolkit check

# 跳过某些检查
python -m devtoolkit check --no-lint
python -m devtoolkit check --no-security
python -m devtoolkit check --no-review

# 生成 CI 配置
python -m devtoolkit check --ci --save
```

### `devtoolkit detect` — 技术栈检测

```bash
python -m devtoolkit detect
```

### `devtoolkit init` — 项目初始化

```bash
python -m devtoolkit init --full    # 完整初始化 + CI
```

---

## 记忆系统 (新增)

跨会话项目记忆，从 Claude Code memdir 移植：

```bash
python -m devtoolkit memory add --type decision --title "选择MongoDB" --content "..."
python -m devtoolkit memory search "数据库"
python -m devtoolkit memory list
python -m devtoolkit memory recall --query "数据库优化"
python -m devtoolkit memory compact
python -m devtoolkit memory stats
```

---

## 三维度代码审查 (升级)

从 Claude Code /simplify 移植，从复用/质量/效率三个维度审查：

```bash
python -m devtoolkit review --file path.py --dim all
python -m devtoolkit review --file path.py --dim reuse
python -m devtoolkit review --file path.py --dim quality
python -m devtoolkit review --file path.py --dim efficiency
python -m devtoolkit review --all
```

---

## 协调器 (新增)

多 Agent 协调，从 Claude Code Coordinator 移植：

```bash
python -m devtoolkit coord decompose --goal "重构错误处理" --subtasks "auth,knowledge,exam"
python -m devtoolkit coord list
python -m devtoolkit coord status <plan_id>
```

---

## 任务管理 (新增)

结构化任务追踪，从 Claude Code TodoV2 移植：

```bash
python -m devtoolkit task create "实现JWT认证" --priority high
python -m devtoolkit task list
python -m devtoolkit task start t-001
python -m devtoolkit task complete t-001
python -m devtoolkit task report
```

---

## 开发进度管理 (新增)

**核心功能**：每次生成任务方案和TODO列表后强制记录，完成后再做记录。

```bash
# 创建新任务（编码前必做）
python -m devtoolkit progress create "任务标题" --goal "目标1" --goal "目标2"

# 会话管理
python -m devtoolkit progress session start --description "会话描述"
python -m devtoolkit progress session end <session_id>

# 状态更新
python -m devtoolkit progress status T1 completed
python -m devtoolkit progress subtask T1 T1.1 complete

# 查看进度
python -m devtoolkit progress show    # 详细进度（推荐）
python -m devtoolkit progress list   # 任务列表
python -m devtoolkit progress summary  # 摘要

# 添加备注
python -m devtoolkit progress note "决策: 选用方案A" --type decision

# 清理（项目完成后）
python -m devtoolkit progress compact  # 压缩会话记录
```

---

## 权限管理 (新增)

权限规则引擎，从 Claude Code Permission System 移植：

```bash
python -m devtoolkit perm check --tool Bash --action "git status"
python -m devtoolkit perm add --behavior deny --pattern "Bash(rm -rf *)"
python -m devtoolkit perm list
```

---

## 技能系统 (新增)

动态加载可复用工作流，从 Claude Code Skills 移植：

```bash
python -m devtoolkit skill list
python -m devtoolkit skill get <name>
python -m devtoolkit skill recall "数据库优化"
python -m devtoolkit skill create <name> --description "..." --when "..." --content "..."
```

---

## 会话捕获 (新增)

将工作过程转化为可复用技能，从 Claude Code /skillify 移植：

```bash
python -m devtoolkit capture file --file session.log --name "部署流程" --description "..." --when "..."
python -m devtoolkit capture interactive "数据库迁移"
```

---

## 智能分析 (新增)

基于分析结果生成修复建议：

```bash
python -m devtoolkit test analyze --suggest
```

---

## 测试工具

### 测试执行

```bash
python -m devtoolkit test run                                    # 自动检测框架
python -m devtoolkit test run --framework pytest
python -m devtoolkit test run --framework jest
python -m devtoolkit test run --parallel --cov
```

### 测试生成

```bash
python -m devtoolkit test gen --file path.py                     # 为文件生成测试
python -m devtoolkit test gen --ai --file path.py                # AI生成测试
python -m devtoolkit test gen --mock --file path.py              # Mock模板
python -m devtoolkit test gen --missing                          # 为未覆盖代码生成
```

### 测试分析

```bash
python -m devtoolkit test analyze --full                         # 完整分析
python -m devtoolkit test analyze --suggest                      # 智能建议
```

### 测试规划

```bash
python -m devtoolkit test plan                                   # 生成测试计划
python -m devtoolkit test plan --changed file1,file2            # 变更影响
python -m devtoolkit test plan --blindspots                     # 测试盲点
python -m devtoolkit test plan --ci --save                      # 生成并保存CI
```

---

## 错误管理

```bash
python -m devtoolkit review-required
python -m devtoolkit errors --list
python -m devtoolkit errors --search keyword
python -m devtoolkit errors --compact
```

---

## 快照

```bash
python -m devtoolkit snap --create "说明"
python -m devtoolkit snap --list
python -m devtoolkit snap --restore snapshot_id
```

---

## 同步

```bash
python -m devtoolkit sync --all
python -m devtoolkit sync --export json
```

---

## 功能矩阵

### 一体化检查 (check)

| 功能     | 描述           | 工具                            |
| -------- | -------------- | ------------------------------- |
| Lint     | 代码风格检查   | flake8 / ruff / pylint / eslint |
| 测试     | 测试框架检测   | pytest / jest / vitest          |
| 安全扫描 | 静态安全分析   | Semgrep / truffleHog / 内置扫描 |
| 错误复习 | 回顾历史错误   | Evolution 系统                  |
| CI 生成  | 自动生成工作流 | GitHub Actions                  |

### 安全扫描详情

| 扫描项   | 工具       | 检测内容                                  |
| -------- | ---------- | ----------------------------------------- |
| 静态安全 | Semgrep    | OWASP Top 10、CVE 模式                    |
| 密钥扫描 | truffleHog | API 密钥、私钥、Token                     |
| 内置扫描 | 正则匹配   | API 密钥、密码、SQL 注入、XSS、硬编码令牌 |

### AI 测试生成

| 服务     | 环境变量           | 说明                      |
| -------- | ------------------ | ------------------------- |
| OpenAI   | `OPENAI_API_KEY`   | GPT-4o-mini               |
| DeepSeek | `DEEPSEEK_API_KEY` | deepseek-coder            |
| Ollama   | `OLLAMA_BASE_URL`  | 本地模型（qwen2.5-coder） |
| 本地规则 | 无                 | 降级到模板生成            |

### 技术栈自动识别

| 检测项    | Python                           | JavaScript           | TypeScript               |
| --------- | -------------------------------- | -------------------- | ------------------------ |
| 配置文件  | pyproject.toml, requirements.txt | package.json         | package.json             |
| 测试框架  | pytest                           | jest, cypress, mocha | jest, vitest, playwright |
| Lint 工具 | flake8, ruff, pylint             | eslint               | eslint                   |
| 自动检测  | ✅                               | ✅                   | ✅                       |

---

## 依赖安装

```bash
# 核心依赖
pip install pytest pytest-cov pytest-xdist

# Lint 工具（可选）
pip install flake8 ruff pylint
npm install -D eslint

# 安全扫描（可选）
pip install semgrep
# truffleHog: https://github.com/trufflesecurity/trufflehog

# 变异测试（可选）
pip install mutmut

# JavaScript 测试（可选）
npm install jest @playwright/test cypress
```

## 环境变量

```bash
# 错误进化共享文件
set DEV_TOOLKIT_EVO=E:\path\to\shared\evolution.json

# AI 测试生成（任选其一）
set OPENAI_API_KEY=your_key
set DEEPSEEK_API_KEY=your_key
set OLLAMA_BASE_URL=http://localhost:11434
```

---

## 版本历史

### v1.3.0 (当前)

- 新增记忆系统 (memory/) — 跨会话项目记忆，从 Claude Code memdir 移植
- 新增三维度代码审查 — 复用/质量/效率，从 Claude Code /simplify 移植
- 新增多 Agent 协调器 (core/coordinator.py) — 任务分解并行执行
- 新增任务管理系统 (core/tasks.py) — 结构化追踪，从 Claude Code TodoV2 移植
- 新增权限规则引擎 (core/permissions.py) — 通配符权限匹配
- 新增技能加载引擎 (core/skills.py) — 动态加载可复用工作流
- 新增会话捕获 (review/capture.py) — 工作过程转技能
- 新增错误恢复机制 (test_runner.py) — 自动重试/降级
- 新增智能测试分析 (test_analyzer.py) — 基于分析结果生成建议

### v1.2.0

- 新增记忆系统 (memory/)
- 新增三维度代码审查

### v1.1.0

- 新增 `devtoolkit check` 一体化检查命令
- 新增 ESLint / Semgrep / truffleHog 集成
- 增强安全扫描（12 种安全模式）
- 增强技术栈自动识别（JS/TS/Python）
- 增强 AI 测试生成（OpenAI/DeepSeek/Ollama/本地降级）
- 增强 init 命令（完整初始化 + CI 生成）
- 新增 `devtoolkit detect` 技术栈检测

### v1.0.0

- 初始版本
- 测试执行/生成/分析/规划
- 错误进化系统
- 代码审查
- 快照管理
- 数据同步

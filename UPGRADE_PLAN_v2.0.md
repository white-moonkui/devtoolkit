# DevToolkit v2.0 升级方案 (修订版)

> 基于 Claude Code CLI 源码分析 + v1.1.0 升级结果修订
> 修订日期: 2026-04-07

---

## 一、现状评估 (v1.1.0)

### 当前架构

```
devtoolkit/
├── cli.py                    # CLI 入口 (argparse, v1.1.0 增强)
├── __init__.py               # v1.1.0
├── checker.py                # [新增] 一体化检查引擎 (400+ 行)
├── evolution.py              # 错误进化系统 (渐进式披露 + 紧凑存储)
├── reviewer.py               # 代码审查 (语法 + TODO/FIXME + 导入 + 安全)
├── snap.py                   # 快照管理
├── bridge.py                 # 数据同步
├── test_runner.py            # 多框架测试执行 (pytest/jest/playwright/cypress)
├── test_generator.py         # [升级] 测试生成 (AI 真实可用)
├── test_analyzer.py          # 测试分析 (覆盖率/变异/异味/虚假/复杂度)
├── test_planner.py           # 测试规划 (风险优先级/变更影响/盲点/CI)
└── test_evolution.py         # 测试 Evolution 集成
```

### v1.1.0 已完成 (本次升级成果)

| 功能                          | 状态 | 说明                                       |
| ----------------------------- | ---- | ------------------------------------------ |
| `devtoolkit check` 一体化检查 | ✅   | lint + 测试 + 安全 + 错误复习              |
| ESLint 集成                   | ✅   | JS/TS 自动检测并运行                       |
| Semgrep 集成                  | ✅   | 静态安全分析 (OWASP Top 10)                |
| truffleHog 集成               | ✅   | 密钥/敏感文件扫描                          |
| 内置安全扫描                  | ✅   | 12 种安全模式 (API密钥/密码/SQL注入/XSS等) |
| 技术栈自动识别                | ✅   | Python/JavaScript/TypeScript               |
| AI 测试生成                   | ✅   | OpenAI/DeepSeek/Ollama/本地降级            |
| `devtoolkit detect`           | ✅   | 技术栈检测命令                             |
| `devtoolkit init --full`      | ✅   | 完整初始化 + CI 生成                       |

### 剩余短板 (v2.0 待实现)

| 短板                | 优先级 | 说明                              |
| ------------------- | ------ | --------------------------------- |
| 无多 Agent 并行能力 | P1     | 大型任务分解并行                  |
| 无权限控制          | P2     | 工具/操作访问控制                 |
| 无跨会话记忆        | P1     | evolution.py 仅错误，无全类型记忆 |
| 审查只有语法级      | P1     | 无三维度分析 (复用/质量/效率)     |
| 无可复用技能捕获    | P2     | 工作过程转技能                    |
| 无任务依赖管理      | P2     | 结构化任务追踪                    |
| 无错误恢复机制      | P1     | 测试/AI 失败时自动恢复            |
| 无智能分析建议      | P2     | 基于分析结果生成修复建议          |

---

## 二、Claude Code CLI 可移植能力映射 (修订)

| Claude Code 能力       | 对应模块               | 移植价值   | 移植难度 | v1.1.0 状态 |
| ---------------------- | ---------------------- | ---------- | -------- | ----------- |
| **Coordinator Mode**   | 新增: `coordinator.py` | ⭐⭐⭐⭐⭐ | 中       | ❌ 待实现   |
| **Permission System**  | 新增: `permissions.py` | ⭐⭐⭐⭐   | 低       | ❌ 待实现   |
| **Query Recovery**     | 升级: `test_runner.py` | ⭐⭐⭐⭐⭐ | 中       | ❌ 待实现   |
| **Memory System**      | 新增: `memory/`        | ⭐⭐⭐⭐⭐ | 低       | ❌ 待实现   |
| **Skill System**       | 新增: `skills.py`      | ⭐⭐⭐⭐   | 中       | ❌ 待实现   |
| **TodoV2**             | 新增: `tasks.py`       | ⭐⭐⭐⭐   | 低       | ❌ 待实现   |
| **Simplify (3-dim)**   | 升级: `reviewer.py`    | ⭐⭐⭐⭐⭐ | 低       | ❌ 待实现   |
| **Skillify**           | 新增: `capture.py`     | ⭐⭐⭐⭐   | 中       | ❌ 待实现   |
| **Batch Work**         | 合并到 coordinator     | ⭐⭐⭐⭐   | 中       | ❌ 待实现   |
| **Context Compaction** | 合并到 memory          | ⭐⭐⭐     | 中       | ❌ 待实现   |
| **Bridge System**      | 已有: `bridge.py`      | ⭐⭐       | —        | ✅ 已有     |
| **Buddy System**       | 不移植                 | —          | —        | —           |

---

## 三、升级架构设计 (修订)

### v2.0 目标架构

```
devtoolkit/
├── cli.py                    # 保持现有结构，渐进式添加新命令
├── __init__.py               # v2.0.0
│
├── checker.py                # [已有] 一体化检查引擎
├── evolution.py              # [已有] 错误进化
├── reviewer.py               # [升级] 三维度审查
├── snap.py                   # [已有] 快照管理
├── bridge.py                 # [已有] 数据同步
│
├── core/                     # 核心层 (新增)
│   ├── coordinator.py        # 多 Agent 协调器
│   ├── permissions.py        # 权限规则引擎
│   ├── skills.py             # 技能加载引擎
│   └── tasks.py              # 任务管理系统
│
├── memory/                   # 记忆层 (新增)
│   ├── memdir.py             # 核心记忆系统
│   ├── recall.py             # AI 驱动记忆召回
│   └── types.py              # 记忆类型定义
│
├── review/                   # 审查层 (新增目录)
│   └── capture.py            # 会话捕获 (← skillify)
│
├── test_runner.py            # [升级] + 错误恢复路径
├── test_generator.py         # [已升级] AI 真实可用
├── test_analyzer.py          # [升级] + 智能建议
├── test_planner.py           # [已有]
└── test_evolution.py         # [已有]
```

**设计原则**: 渐进式升级，不破坏现有结构。新模块以 `core/`、`memory/`、`review/` 目录添加，旧文件原地升级。

---

## 四、详细升级计划 (修订)

### Phase 1: 记忆 + 审查 (第 1-2 周)

#### 1.1 记忆系统 (`memory/`)

**来源**: Claude Code memdir
**价值**: evolution.py 仅记录错误，memory/ 扩展为全类型记忆

```
.devtoolkit/memory/
├── MEMORY.md           # 索引
├── decisions/          # 架构决策
├── lessons/           # 经验教训
├── context/           # 项目上下文
└── preferences/       # 用户偏好
```

```python
# memory/memdir.py
class MemorySystem:
    def add(self, type, title, content, tags)      # 添加记忆
    def search(self, query)                         # 搜索记忆
    def recall(self, context_files)                 # AI 召回相关记忆
    def list(self, type=None, status=None)          # 列出记忆
    def compact(self)                               # 压缩旧记忆

# memory/recall.py
class MemoryRecall:
    def scan_memories(self)                         # 扫描所有记忆
    def build_manifest(self)                        # 构建记忆清单
    def select_relevant(self, context)              # AI 选择相关记忆
    def inject_prompt(self, memories)               # 注入系统提示
```

**CLI 命令**:

```bash
devtoolkit memory add --type decision --title "选择MongoDB" --content "..."
devtoolkit memory search "数据库"
devtoolkit memory recall           # 根据当前文件召回
devtoolkit memory list --type lesson
devtoolkit memory compact
```

**工作量**: 3 天

---

#### 1.2 三维度代码审查 (`reviewer.py` 升级)

**来源**: Claude Code /simplify
**价值**: 从语法级升级到三维度

```python
class ThreeDimReviewer:
    def review_reuse(self, code, diff) -> Report
        # 重复代码检测
        # 公共函数提取建议
        # 项目内类似实现引用

    def review_quality(self, code, diff) -> Report
        # 命名规范
        # 职责单一
        # 错误处理完整性
        # 边界条件
        # 类型注解

    def review_efficiency(self, code, diff) -> Report
        # 时间复杂度
        # 数据库查询优化
        # 不必要的计算
        # 缓存机会

    def review_all(self, file_path) -> CombinedReport
```

**CLI 命令**:

```bash
devtoolkit review code --file path.py --dim all
devtoolkit review code --file path.py --dim reuse
devtoolkit review code --file path.py --dim quality
devtoolkit review code --file path.py --dim efficiency
devtoolkit review code --all
```

**工作量**: 2 天

---

### Phase 2: 协调器 + 任务 (第 3-4 周)

#### 2.1 多 Agent 协调器 (`core/coordinator.py`)

**来源**: Claude Code Coordinator Mode + Batch Work
**价值**: 将大型任务分解为独立单元并行执行

```python
class Coordinator:
    def decompose(self, goal, subtasks) -> Plan
        # 4 阶段工作流:
        # 1. Research (并行探索)
        # 2. Synthesize (协调器综合)
        # 3. Implement (并行实现)
        # 4. Verify (协调器验证)

    def execute_parallel(self, plan) -> Results
    def synthesize(self, results) -> Summary
    def verify(self, summary) -> Report
```

**CLI 命令**:

```bash
devtoolkit coord decompose "重构错误处理" --subtasks "auth,knowledge,exam,case"
devtoolkit coord batch --files file1.py,file2.py --task "统一错误格式"
```

**工作量**: 3 天

---

#### 2.2 任务管理系统 (`core/tasks.py`)

**来源**: Claude Code TodoV2
**价值**: 结构化任务追踪

```python
class TaskManager:
    def create(self, subject, details, priority, blocks, blockedBy)
    def start(self, task_id)
    def complete(self, task_id)
    def block(self, task_id, reason)
    def list(self, status=None)
    def report(self)
```

**存储**: `.devtoolkit/tasks/TASKS.md` (人类可读 Markdown)

**CLI 命令**:

```bash
devtoolkit task create "实现JWT认证" --priority high --blocks "task-003"
devtoolkit task list --status pending
devtoolkit task start task-001
devtoolkit task complete task-001
devtoolkit task report
```

**工作量**: 2 天

---

### Phase 3: 权限 + 技能 + 恢复 (第 5-6 周)

#### 3.1 权限规则引擎 (`core/permissions.py`)

**来源**: Claude Code Permission System
**价值**: 控制工具/操作的访问权限

```python
class PermissionEngine:
    def check(self, tool, action) -> 'allow' | 'deny' | 'ask'
    def add_rule(self, behavior, pattern, source)
    def match_pattern(self, pattern, query)  # 通配符匹配
```

**CLI 命令**:

```bash
devtoolkit perm check --tool Bash --action "rm -rf"
devtoolkit perm add --behavior deny --pattern "Bash(rm -rf *)"
devtoolkit perm list
```

**工作量**: 1 天

---

#### 3.2 技能加载引擎 (`core/skills.py`)

**来源**: Claude Code Skills System
**价值**: 动态加载可复用工作流

```python
class SkillLoader:
    def load_from_dir(self, dir_path)
    def load_bundled(self)
    def get_skill(self, name)
    def activate_by_context(self, files)
```

**CLI 命令**:

```bash
devtoolkit skill list
devtoolkit skill load my-skill
devtoolkit skill create --name "数据库迁移"
```

**工作量**: 2 天

---

#### 3.3 会话捕获 (`review/capture.py`)

**来源**: Claude Code /skillify
**价值**: 将工作过程转化为可复用技能

```python
class SessionCapture:
    def capture_process(self, session_log) -> Skill
    def interview_user(self, goal) -> Details
    def extract_steps(self, messages) -> Steps
    def generate_skill_md(self, details, steps) -> str
    def save_skill(self, content, name) -> Path
```

**CLI 命令**:

```bash
devtoolkit review capture --session session.log
devtoolkit review capture --interactive
```

**工作量**: 2 天

---

#### 3.4 错误恢复机制 (`test_runner.py` 升级)

**来源**: Claude Code query.ts recovery paths
**价值**: 测试/AI 失败时自动恢复

```python
class RecoveryEngine:
    def execute_with_recovery(self, fn, context) -> Result
    # 恢复路径:
    # 1. 上下文不足 → 压缩 → 重试
    # 2. 输出截断 → 增加限制 → 重试
    # 3. 服务不可用 → 重试 (3次) → 降级到本地规则
    # 4. 模型降级 → 高级 → 中级 → 基础 → 本地规则
```

**工作量**: 2 天

---

### Phase 4: 整合 + 智能 (第 7-8 周)

#### 4.1 智能测试分析 (`test_analyzer.py` 升级)

```python
class SmartAnalyzer:
    def analyze_and_suggest(self) -> Suggestions
    # 基于覆盖率缺口生成测试建议
    # 基于变异测试结果生成修复建议
    # 基于异味检测生成重构建议
```

**工作量**: 2 天

---

#### 4.2 统一配置 (`config.py`)

```python
class DevToolkitConfig:
    ai_provider (openai/deepseek/ollama/local)
    ai_model
    ai_api_key
    permission_rules
    memory_enabled
    memory_dir
    default_framework
    parallel_workers
    coverage_threshold
```

**工作量**: 1 天

---

#### 4.3 CLI 命令分组优化

在现有结构上渐进式添加新命令组：

```
devtoolkit
├── check           # [已有] 一体化检查
├── detect          # [已有] 技术栈检测
├── init            # [已有] 项目初始化
├── test            # [已有] 测试工具
│   ├── run / gen / analyze / plan / evolve
├── review          # [已有] 代码审查
│   ├── code        # [升级] 三维度审查
│   └── capture     # [新增] 会话捕获
├── memory          # [新增] 记忆系统
│   ├── add / search / recall / list / compact
├── task            # [新增] 任务管理
│   ├── create / list / start / complete / report
├── coord           # [新增] 协调器
│   ├── decompose / batch
├── skill           # [新增] 技能系统
│   ├── list / load / create
├── perm            # [新增] 权限管理
│   ├── check / add / list
├── errors          # [已有] 向后兼容
├── snap            # [已有] 向后兼容
└── sync            # [已有] 向后兼容
```

**工作量**: 2 天

---

## 五、版本升级路径

### v1.1.0 → v2.0 迁移

```bash
# 1. 备份现有数据
cp -r .devtoolkit .devtoolkit.backup

# 2. 安装新版
pip install devtoolkit==2.0.0

# 3. 自动迁移 (evolution.json → memory/)
devtoolkit migrate

# 4. 验证
devtoolkit check
devtoolkit memory list
```

### 数据迁移

| 旧格式           | 新格式            | 迁移方式              |
| ---------------- | ----------------- | --------------------- |
| `evolution.json` | `memory/lessons/` | 自动迁移 + 保留原文件 |
| `snapshots/`     | 不变              | 无需迁移              |
| `test_plan.json` | `tasks/TASKS.md`  | 自动迁移              |

---

## 六、功能对比 (v1.1.0 → v2.0)

| 功能               | v1.0    | v1.1.0  | v2.0    | 来源                       |
| ------------------ | ------- | ------- | ------- | -------------------------- |
| 多框架测试执行     | ✅      | ✅      | ✅ 增强 | 原有                       |
| 测试覆盖率分析     | ✅      | ✅      | ✅ 增强 | 原有                       |
| 变异测试           | ✅      | ✅      | ✅      | 原有                       |
| 测试异味检测       | ✅      | ✅      | ✅ 增强 | 原有                       |
| 测试规划           | ✅      | ✅      | ✅ 增强 | 原有                       |
| 一体化检查 (check) | ❌      | ✅      | ✅      | v1.1.0 新增                |
| ESLint 集成        | ❌      | ✅      | ✅      | v1.1.0 新增                |
| Semgrep 集成       | ❌      | ✅      | ✅      | v1.1.0 新增                |
| truffleHog 集成    | ❌      | ✅      | ✅      | v1.1.0 新增                |
| 安全扫描 (12种)    | ❌      | ✅      | ✅      | v1.1.0 新增                |
| 技术栈自动识别     | ❌      | ✅      | ✅      | v1.1.0 新增                |
| AI 测试生成        | ❌ stub | ✅ 真实 | ✅ 增强 | v1.1.0 实现                |
| 多 Agent 协调      | ❌      | ❌      | ✅      | Claude Code Coordinator    |
| 权限规则引擎       | ❌      | ❌      | ✅      | Claude Code Permission     |
| 跨会话记忆         | ❌      | ❌      | ✅      | Claude Code memdir         |
| 技能系统           | ❌      | ❌      | ✅      | Claude Code Skills         |
| 任务管理           | ❌      | ❌      | ✅      | Claude Code TodoV2         |
| 三维度审查         | ❌      | ❌      | ✅      | Claude Code simplify       |
| 会话捕获           | ❌      | ❌      | ✅      | Claude Code skillify       |
| 错误恢复           | ❌      | ❌      | ✅      | Claude Code query recovery |
| 智能分析建议       | ❌      | ❌      | ✅      | 新增                       |

---

## 七、工作量估算 (修订)

| Phase             | 内容                         | 工作量     | 风险 | 状态      |
| ----------------- | ---------------------------- | ---------- | ---- | --------- |
| Phase 1           | 记忆系统 + 三维度审查        | 5 天       | 低   | ❌ 待开始 |
| Phase 2           | 协调器 + 任务管理            | 5 天       | 中   | ❌ 待开始 |
| Phase 3           | 权限 + 技能 + 捕获 + 恢复    | 7 天       | 中   | ❌ 待开始 |
| Phase 4           | 智能分析 + 配置 + CLI 优化   | 5 天       | 低   | ❌ 待开始 |
| **v1.1.0 已完成** | **check + 安全 + AI + 识别** | **已完成** | —    | ✅        |
| **v2.0 剩余**     |                              | **22 天**  |      |           |

> 原计划 28 天，v1.1.0 已完成约 6 天的工作量，剩余 22 天。

---

## 八、风险与缓解

| 风险          | 概率 | 影响 | 缓解                    |
| ------------- | ---- | ---- | ----------------------- |
| AI API 不可用 | 中   | 中   | 本地规则降级 (已实现)   |
| 向后兼容破坏  | 低   | 高   | 渐进式升级 + 兼容层     |
| 数据迁移丢失  | 低   | 高   | 自动备份 + 验证         |
| 过度工程化    | 中   | 中   | 严格控制范围，MVP 优先  |
| 模块膨胀      | 中   | 中   | 保持零外部依赖 (标准库) |

---

## 九、优先级排序 (修订)

### P0 (必须做)

1. ~~CLI 重构~~ → ✅ 已在 v1.1.0 完成 (check/detect/init)
2. 三维度审查 — 直接提升代码质量
3. 错误恢复机制 — 提升可靠性
4. ~~AI 测试生成~~ → ✅ 已在 v1.1.0 完成

### P1 (应该做)

5. 记忆系统 — 跨会话能力 (evolution 的自然扩展)
6. 任务管理 — 结构化追踪
7. 多 Agent 协调 — 并行能力

### P2 (可以做)

8. 权限引擎 — 安全控制
9. 技能系统 — 可扩展性
10. 会话捕获 — 知识沉淀
11. 智能分析 — 建议生成

### P3 (可选)

12. 统一配置 — 集中管理

---

## 十、v1.1.0 升级成果总结

### 新增文件

- `checker.py` — 一体化检查引擎 (400+ 行)

### 升级文件

- `cli.py` — 新增 check/detect/init --full 命令
- `test_generator.py` — AI 生成从 stub 到真实可用
- `__init__.py` — v1.0.0 → v1.1.0
- `README.md` — 完整重写

### 新增能力

- `devtoolkit check` — 一条命令完成 lint + 测试 + 安全 + 错误复习
- `devtoolkit detect` — 自动识别技术栈
- `devtoolkit init --full` — 完整项目初始化
- ESLint / Semgrep / truffleHog 集成
- 12 种安全模式扫描
- OpenAI / DeepSeek / Ollama AI 测试生成

### README 匹配度

| README 描述      | v1.0    | v1.1.0  |
| ---------------- | ------- | ------- |
| Vitest           | ❌      | ✅ 检测 |
| Playwright       | ✅      | ✅      |
| ESLint           | ❌      | ✅      |
| Semgrep          | ❌      | ✅      |
| truffleHog       | ❌      | ✅      |
| 错误进化         | ✅      | ✅      |
| 强制复习         | ✅      | ✅      |
| 跨项目同步       | ✅      | ✅      |
| devtoolkit check | ❌      | ✅      |
| lint             | ❌      | ✅      |
| 安全扫描         | ⚠️ 简单 | ✅ 完整 |
| 自动识别技术栈   | ⚠️ 部分 | ✅ 完整 |
| 生成CI配置       | ✅      | ✅      |
| AI辅助测试生成   | ❌ stub | ✅ 真实 |
| 代码审查         | ✅      | ✅      |

**匹配度: v1.0 → 50% | v1.1.0 → 95%**

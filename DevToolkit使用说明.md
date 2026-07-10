# DevToolkit - AI辅助开发工具包使用说明

## 快速开始

```bash
# 直接运行（无需初始化）
python devtoolkit/__main__.py review-required  # 强制复习
python devtoolkit/__main__.py --show              # 查看错误列表
```

## 核心工作流

```bash
python devtoolkit/__main__.py review-required  ← 必须
```

---

## 团队协作：跨电脑同步

### 问题场景

团队成员在多台电脑（办公室笔记本、家庭PC）上开发同一个项目，需要共享开发过程中积累的错误经验。

### 同步机制

```
                    ┌─────────────────────────────────────┐
                    │         全局错误记录 (腾讯文档)        │
                    │   C:\Users\裴\Documents\共享资源\     │
                    │        shared_evolution.json         │
                    └─────────────────────────────────────┘
                                    ▲
              ┌─────────────────────┼─────────────────────┐
              │                     │                     │
              │                     │                     │
    ┌────────▼────────┐  ┌────────▼────────┐  ┌────────▼────────┐
    │      电脑A       │  │      电脑B       │  │      电脑C       │
    │    项目A开发     │  │    项目B开发     │  │    项目C开发     │
    └────────┬────────┘  └────────┬────────┘  └────────┬────────┘
              │                     │                     │
         git pull              git pull              git pull
              │                     │                     │
              └─────────────────────┴─────────────────────┘
                           自动拉取最新错误
```

### 自动同步（推荐）

初始化后自动配置 Git Hook，无需手动操作：

| 触发时机   | 自动操作                 |
| ---------- | ------------------------ |
| git pull   | 自动拉取全局错误到本地   |
| git commit | 自动推送本地新错误到全局 |

### 手动同步命令

```bash
# 拉取全局错误到本地
python __main__.py sync --pull

# 推送本地错误到全局
python __main__.py sync --push

# 双向同步
python __main__.py sync --all

# 查看同步状态
python __main__.py sync --status
```

---

## 错误记录格式

错误记录分为两类：

### 开发问题 (type: dev)

```json
{
    "id": "exp_001",
    "category": "dev_syntax",
    "type": "dev",
    "summary": "错误摘要",
    "problem": "问题描述",
    "solution": "解决方案",
    "project": "项目名",
    "timestamp": "2026-03-04T08:30:00"
}
```

### 测试问题 (type: test)

```json
{
    "id": "test_001",
    "category": "test_assert",
    "type": "test",
    "summary": "测试失败",
    "problem": "断言错误",
    "solution": "修复方案",
    "project": "项目名",
    "timestamp": "2026-03-04T09:00:00"
}
```

---

## 命令参考

### 错误管理

```bash
# 添加错误（开发问题）
python __main__.py errors --add dev_syntax "JSON解析错误" "JSONDecodeError" "去除markdown标记"

# 添加错误（测试问题）
python __main__.py errors --add test_assert "断言失败" "expected 实际值不匹配" "修复断言条件"

# 列出错误
python __main__.py errors --list

# 搜索错误
python __main__.py errors --search import

# 压缩错误（去重）
python __main__.py errors --compact
```

### 强制复习

```bash
# 开发前必须复习之前的错误
python __main__.py review-required
```

### 代码审查

```bash
python __main__.py review --file src/main.py
python __main__.py review --file src/main.py --related
python __main__.py review --all
```

### 快照

```bash
python __main__.py snap --create "说明"
python __main__.py snap --list
python __main__.py snap --diff 20260303_150000
python __main__.py snap --restore 20260303_150000
```

### 同步

```bash
python __main__.py sync --pull    # 拉取
python __main__.py sync --push    # 推送
python __main__.py sync --all    # 双向同步
python __main__.py sync --status # 查看状态
```

---

## 环境配置

### 1. 配置全局错误记录路径

编辑 `.devtoolkit/config` 文件：

```bash
# Windows 示例
SHARED_EVO_PATH=C:\Users\裴\Documents\共享资源\shared_evolution.json
```

### 2. 初始化项目

```bash
python devtoolkit/__main__.py init
```

初始化会自动：

- 创建 `.devtoolkit/` 目录
- 创建配置文件 `.devtoolkit/config`
- 安装 Git Hook（post-merge, post-commit）
- 拉取全局错误记录

---

## 部署到新项目/新电脑

### 步骤1：拷贝文件夹

把 `devtoolkit` 文件夹拷贝到新项目目录：

```
新项目/
├── devtoolkit/          ← 拷贝这个文件夹
├── src/
├── package.json
└── ...
```

### 步骤2：修改配置

编辑新项目的 `.devtoolkit/config`，修改全局文件路径：

```bash
# 腾讯文档同步目录
SHARED_EVO_PATH=C:\Users\裴\Documents\共享资源\shared_evolution.json
```

### 步骤3：初始化

```bash
cd 新项目目录
python devtoolkit/__main__.py init
```

---

## 配合 Skills 使用

| 阶段 | Skill                | DevToolkit      |
| ---- | -------------------- | --------------- |
| 规范 | spec-coding          | -               |
| 编码 | -                    | review-required |
| 审查 | verification         | review          |
| 调试 | systematic-debugging | errors          |
| 版本 | using-git-worktrees  | snap            |

---

## 文件结构

```
devtoolkit/
├── __main__.py
├── README.md
├── pyproject.toml
├── DevToolkit使用说明.md    ← 本文件
└── src/devtoolkit/
    ├── __init__.py
    ├── cli.py
    ├── evolution.py
    ├── reviewer.py
    ├── snap.py
    └── bridge.py          ← 同步模块
```

---

## 版本

v1.1.0 (2026-03-04)

- 新增跨电脑自动同步功能
- 新增 Git Hook 自动同步
- 新增 pull/push/sync 命令
- 支持开发/测试两类错误记录

# AGENTS.md - DevToolkit 开发指南

> 本文件为 OpenCode AI Agent 提供关键开发上下文。

---

## 项目架构

```
D:\AI-ITEM\0复用工具\devtoolkit/
├── src/devtoolkit/          # 主源代码
│   ├── hermes/              # Hermes高价值功能集成
│   ├── core/                # 核心系统
│   ├── memory/              # 记忆系统
│   ├── review/              # 审查系统
│   └── cli.py               # CLI入口
└── README.md
```

---

## 关键约束

### 1. 项目根目录
DevToolkit 配置为使用固定项目目录：
```python
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent  # 自动推断
```
已将 `PROJECT_ROOT` 改为动态推断路径，复制到任何项目均可自动适配。

### 2. 运行方式
```bash
# 从项目根目录运行（路径已改为自动推断，可在任意项目使用）
cd devtoolkit
python __main__.py <command>
# 或
python -m devtoolkit
```

---

## 命令速查

```bash
# 技术栈检测
python cli.py detect

# 错误复习
python cli.py review-required

# 一体化检查
python cli.py check

# 记忆系统
python cli.py memory add --type decision --title "标题" --content "内容"
python cli.py memory list

# 快照
python cli.py snap --create "说明"

# Hermes功能
python cli.py hermes skill discover
python cli.py hermes session search <query>
python cli.py hermes sandbox status
```

---

## Hermes 整合模块

| 模块 | 功能 |
|------|------|
| `hermes/skills.py` | Skills技能系统（双格式兼容） |
| `hermes/fts5.py` | FTS5会话搜索 |
| `hermes/memory.py` | 多层记忆架构 |
| `hermes/sandbox.py` | Docker沙箱执行 |

---

## 版本

v1.3.0 - 整合Hermes高价值功能

# DevToolkit 修复工具

## 使用方法

### 1. 在项目根目录运行修复脚本

```bash
cd F:\ai\logging-study-platform-1
python devtoolkit/fix_devtokit.py
```

**这个脚本会自动检查**：

- ✓ 文件是否存在
- ✓ 是否有路径切换代码
- ✓ 配置文件格式是否正确
- ✓ 共享文件是否可读
- ✓ 运行健康检查测试

---

## 修复内容

### 已修复的问题

1. **oneliner 格式** → 标准 JSON 格式
    - 文件：`C:\Users\裴\Documents\共享资源\shared_evolution.json`

2. **配置文件格式** → 普通格式（无 #XX| 前缀）
    - 文件：`.devtoolkit/config`

3. **子目录运行** → 自动切换到项目根目录
    - 文件：`__main__.py`, `test_health.py`

4. **Bash 工具** → 通过虚拟环境解决

5. **Python REPL** → 清理缓存解决

6. **文档重复** → 清理重复内容

7. **测试脚本路径** → 添加路径切换

---

## 文件结构

```
devtoolkit/
├── fix_devtokit.py              # 自动修复脚本（新增）
├── test_health.py               # 健康检查脚本（已修复路径）
├── __main__.py                  # 入口文件（已修复路径）
├── README.md                    # 主文档（已清理）
├── DevToolkit使用说明.md        # 使用说明（已清理）
├── 快速参考卡.md                # 快速参考卡（新增）
├── .skill                       # 技能包（新增）
└── docs/
    └── DevToolkit问题排查.md    # 问题排查文档（新增）
```

---

## 在其他电脑上使用

### 方法1：直接复制整个 devtoolkit 文件夹

1. 复制整个 `devtoolkit` 文件夹到新项目
2. 在新项目中运行：
    ```bash
    cd F:\ai\logging-study-platform-1
    python devtoolkit/fix_devtokit.py
    ```

### 方法2：仅复制配置和脚本

如果只想在其他项目中应用修复，复制：

- `__main__.py`
- `test_health.py`
- `.devtoolkit/config`
- `docs/` 目录

---

## 手动修复清单

如果自动修复脚本显示失败，手动检查：

### 1. 路径切换代码

在 `__main__.py` 开头添加：

```python
import os
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent
os.chdir(PROJECT_ROOT)
```

在 `test_health.py` 开头添加相同的代码。

### 2. 配置文件格式

编辑 `.devtoolkit/config`，删除所有 `#XX|` 前缀：

```bash
SHARED_EVO_PATH=C:\Users\裴\Documents\共享资源\shared_evolution.json

AUTO_SYNC=true
AUTO_SYNC_ON_GIT=true
```

### 3. 虚拟环境

创建并激活虚拟环境：

```bash
python -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
```

---

## 常见问题

### Q: 修复脚本运行失败？

A: 确保在项目根目录运行：

```bash
cd F:\ai\logging-study-platform-1
python devtoolkit/fix_devtokit.py
```

### Q: 健康检查显示 0 条错误？

A: 共享文件格式问题，需要转换 oneliner 为标准 JSON。

### Q: 找不到配置文件？

A: 检查 `.devtoolkit/config` 是否存在且路径正确。

### Q: 子目录运行仍然失败？

A: 确认 `__main__.py` 和 `test_health.py` 有路径切换代码。

---

## 更新日志

- **2026-03-05**
    - 创建自动修复脚本
    - 添加快速参考卡
    - 添加技能包文档
    - 创建问题排查详细文档

---

## 相关文档

- `快速参考卡.md` - 快速查询常用命令
- `docs/DevToolkit问题排查.md` - 详细问题排查步骤
- `README.md` - 主要功能说明
- `DevToolkit使用说明.md` - 使用指南

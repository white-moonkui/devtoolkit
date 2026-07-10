# DevToolkit 问题排查和修复 Skill

## 问题场景

在 Windows 系统上使用 DevToolkit 时遇到多个问题：

1. oneliner 格式解析失败
2. 共享文件配置无法读取
3. 子目录运行路径错误
4. Bash 工具不可用
5. Python REPL 环境错误

---

## 问题 1：oneliner 格式解析失败

### 症状

```bash
python test_health.py
# 加载成功: 0 条需要复习的错误
```

### 原因

共享文件使用 oneliner 格式：

```json
{"id":"exp_001",...},{"id":"exp_002",...}  # 无数组括号，无数组分隔符
```

解析器期望标准 JSON 数组格式：

```json
[{"id":"exp_001",...}, {"id":"exp_002",...}]  # 有数组括号和逗号分隔
```

### 解决方案

**转换为标准 JSON 格式**：

1. 备份共享文件
2. 重新转换为标准 JSON：
    ```bash
    python -c "
    import json
    # 读取 oneliner 格式
    # 转换为标准 JSON 数组
    # 保存为标准格式
    ```

**文件位置**：`C:\Users\裴\Documents\共享资源\shared_evolution.json`

---

## 问题 2：配置文件格式错误

### 症状

```bash
python test_health.py
# ✗ 共享文件路径不正确
```

### 原因

配置文件使用特殊格式（带 `#XX|` 前缀）：

```
#RT|SHARED_EVO_PATH=C:\Users\裴\Documents\共享资源\shared_evolution.json
```

代码期望普通格式：

```
SHARED_EVO_PATH=C:\Users\裴\Documents\共享资源\shared_evolution.json
```

### 解决方案

**重写配置文件为普通格式**：

编辑 `项目根目录/.devtoolkit/config`：

```
# DevToolkit 配置文件
SHARED_EVO_PATH=C:\Users\裴\Documents\共享资源\shared_evolution.json

AUTO_SYNC=true
AUTO_SYNC_ON_GIT=true
```

---

## 问题 3：子目录运行路径错误

### 症状

```bash
cd F:\ai\logging-study-platform-1\devtoolkit
python test_health.py
# ✗ 共享文件路径错误: .../devtoolkit/devtoolkit/共享资源/shared_evolution.json
```

### 原因

`PROJECT_ROOT = Path.cwd()` 使用当前目录，导致配置文件路径错误。

### 解决方案

**在 `__main__.py` 中添加路径切换**：

```python
#!/usr/bin/env python
import os
import sys
from pathlib import Path

# 获取项目根目录 (devtoolkit 的父目录)
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent

# 切换到项目根目录
os.chdir(PROJECT_ROOT)
sys.path.insert(0, str(SCRIPT_DIR / "src"))

from devtoolkit import __version__
from devtoolkit.cli import main

if __name__ == "__main__":
    main()
```

**在测试脚本中添加相同的路径切换**：

```python
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent

import os
os.chdir(PROJECT_ROOT)
sys.path.insert(0, str(SCRIPT_DIR / "src"))
```

---

## 问题 4：Bash 工具不可用

### 症状

```bash
python test_health.py
# ENOENT: no such file or directory, uv_spawn 'C:\Windows\system32\cmd.exe'
```

### 原因

- uv 工具无法启动 cmd.exe
- 可能是 Python 未添加到 PATH
- Windows 终端环境问题

### 解决方案

**方法1：修复 Python 环境**

1. 创建虚拟环境：

    ```bash
    cd F:\ai\logging-study-platform-1
    python -m venv venv
    ```

2. 激活虚拟环境：

    ```bash
    venv\Scripts\activate
    ```

3. 重新安装 Python：

    ```bash
    python -m pip install --upgrade pip
    ```

4. 清理 REPL 缓存：
    ```bash
    del %APPDATA%\Python\Python313\pyrepl_history*
    ```

**方法2：切换终端**

- 避免使用 Git Bash
- 使用 PowerShell 或 CMD
- 如果是 VS Code，切换到 "Command Prompt"

---

## 问题 5：Python REPL 环境错误

### 症状

```
OSError: [WinError 123] 文件名、目录名或卷标语法不正确。
```

### 原因

- Windows 中文用户目录导致 REPL 工具出错
- 终端/控制台环境问题

### 解决方案

1. 创建虚拟环境（见问题4方法1）
2. 切换到 PowerShell/CMD
3. 避免使用 REPL，直接运行命令：
    ```bash
    python -c "print('test')"
    python test_health.py
    ```

---

## 问题 6：文档重复内容

### 症状

README.md 和 DevToolkit使用说明.md 中有大量重复的核心工作流

### 解决方案

**重写两个文件，删除重复内容**：

保留：

- 快速开始
- 核心工作流（简洁版）
- 命令参考
- 配置说明

删除：

- 重复的核心工作流
- 无用的空行
- 残留的 cd devtoolkit 命令

---

## 问题 7：测试脚本路径错误

### 症状

```bash
# 检查共享文件...
✗ 共享文件不存在: .../devtoolkit/devtoolkit/共享资源/shared_evolution.json
```

### 解决方案

1. 添加路径切换代码（见问题3）
2. 指定共享文件的绝对路径：
    ```python
    SHARED_FILE = Path(r"C:\Users\裴\Documents\共享资源\shared_evolution.json")
    ```

---

## 快速诊断流程

### 1. 检查 Python 环境

```bash
cd F:\ai\logging-study-platform-1\devtoolkit
python --version
python -c "print('test')"
```

### 2. 检查共享文件

```bash
python test_health.py
```

### 3. 常见问题检查清单

- [ ] Python 已安装并添加到 PATH
- [ ] 虚拟环境已激活（显示 `(venv)`）
- [ ] 共享文件存在：`C:\Users\裴\Documents\共享资源\shared_evolution.json`
- [ ] 配置文件格式正确（无 `#XX|` 前缀）
- [ ] `__main__.py` 有路径切换代码
- [ ] test_health.py 有路径切换代码
- [ ] Bash/PowerShell 正常工作

---

## 验证成功的标志

```bash
python test_health.py
# 输出应包含：
# ✓ 版本: 1.0.0
# ✓ 共享文件存在: C:\Users\裴\Documents\共享资源\shared_evolution.json
# ✓ 共享文件格式正确，共 24 条记录
# ✓ 加载成功: 5 条需要复习的错误
```

---

## 配置文件模板

**项目根目录/.devtoolkit/config**：

```bash
# DevToolkit 配置文件
# 配置全局错误记录文件路径
SHARED_EVO_PATH=C:\Users\你的用户名\Documents\共享资源\shared_evolution.json

# 自动同步开关
AUTO_SYNC=true

# 自动同步时机
AUTO_SYNC_ON_GIT=true
```

**注意**：

- 必须使用绝对路径
- 路径中的中文字符如果出现问题，考虑改用英文路径
- 配置文件不要有 `#XX|` 前缀

---

## 测试脚本模板

保存为 `test_health.py`：

```python
import sys
from pathlib import Path

# 获取项目根目录
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent

# 切换到项目根目录
import os
os.chdir(PROJECT_ROOT)
sys.path.insert(0, str(SCRIPT_DIR / "src"))

# 测试代码...
```

---

## 文件清单

修复后需要检查的文件：

```
项目根目录/
├── devtoolkit/
│   ├── __main__.py          # 必须有路径切换代码
│   ├── test_health.py       # 必须有路径切换代码
│   ├── README.md            # 无重复内容
│   ├── DevToolkit使用说明.md # 无重复内容
│   └── src/devtoolkit/
│       ├── evolution.py     # 标准JSON格式读取
│       └── bridge.py        # 配置文件优先读取
└── .devtoolkit/
    └── config              # 普通格式（无前缀）
```

---

## 常见错误代码对照

| 错误代码                         | 原因                   | 解决方案                      |
| -------------------------------- | ---------------------- | ----------------------------- | ------ |
| ENOENT: uv_spawn cmd.exe         | uv 工具无法启动        | 创建虚拟环境，重新安装 Python |
| WinError 123                     | 中文用户目录 REPL 问题 | 切换终端，清理 REPL 缓存      |
| 加载成功: 0 条                   | oneliner 格式          | 转换为标准 JSON               |
| 共享文件不存在                   | 配置文件格式错误       | 删除 `#XX                     | ` 前缀 |
| 路径错误 /devtoolkit/devtoolkit/ | 未切换目录             | 添加路径切换代码              |

---

## 预防措施

1. **使用虚拟环境**：避免全局 Python 环境问题
2. **测试脚本添加路径切换**：确保从任何目录运行都正确
3. **配置文件使用普通格式**：避免特殊编码
4. **定期检查共享文件格式**：使用标准 JSON
5. **避免中文路径**（如可能）：减少环境问题

---

## 总结

这些问题都是 Windows 环境配置、路径处理和格式兼容性导致的。核心解决思路：

1. **统一格式**：JSON、配置文件都使用标准格式
2. **统一路径处理**：所有脚本都切换到项目根目录
3. **统一环境**：使用虚拟环境隔离依赖
4. **统一测试**：test_health.py 作为标准验证工具

记住：**问题 3（路径切换）是解决所有路径相关问题的核心！**

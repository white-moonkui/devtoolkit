@echo off
chcp 65001 >nul
title DevToolkit 路径自愈脚本
echo ============================================
echo  DevToolkit 路径自愈脚本
echo  用法：复制 devtoolkit 到新项目后，运行一次
echo ============================================
echo.

REM 获取当前目录（项目根目录）
set PROJECT_ROOT=%CD%
echo 当前项目目录：%PROJECT_ROOT%
echo.

REM 验证 devtoolkit 存在
if not exist "%PROJECT_ROOT%\devtoolkit\bootstrap.bat" (
    echo [错误] bootstrap.bat 必须在项目根目录运行
    echo        正确：cd 项目根目录 ^&^& devtoolkit\bootstrap.bat
    pause
    exit /b 1
)

echo [1/3] 初始化 devtoolkit 配置...
if not exist "%PROJECT_ROOT%\.devtoolkit" mkdir "%PROJECT_ROOT%\.devtoolkit"
echo SHARED_EVO_PATH=%%USERPROFILE%%\Documents\共享资源\shared_evolution.json > "%PROJECT_ROOT%\.devtoolkit\config"
echo AUTO_SYNC=true >> "%PROJECT_ROOT%\.devtoolkit\config"
echo AUTO_SYNC_ON_GIT=true >> "%PROJECT_ROOT%\.devtoolkit\config"
echo       写入 %PROJECT_ROOT%\.devtoolkit\config
echo.

echo [2/3] 初始化 evo 进化记录...
if not exist "%PROJECT_ROOT%\.devtoolkit\evolution.json" (
    echo [] > "%PROJECT_ROOT%\.devtoolkit\evolution.json"
    echo       创建 %PROJECT_ROOT%\.devtoolkit\evolution.json
) else (
    echo       已存在，跳过
)
echo.

echo [3/3] 验证...
cd /d "%PROJECT_ROOT%\devtoolkit"
python test_health.py
echo.

echo ============================================
echo  完成！自动推断路径已生效
echo  运行：cd devtoolkit ^&^& python __main__.py --version
echo ============================================
pause

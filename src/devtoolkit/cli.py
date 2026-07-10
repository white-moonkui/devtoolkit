# -*- coding: utf-8 -*-
"""DevToolkit CLI"""
import os
import sys
import argparse
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(SCRIPT_DIR))

from devtoolkit import __version__
from devtoolkit.evolution import add_error, show_errors, search_errors, require_review, compact_errors
from devtoolkit.reviewer import review_code
from devtoolkit.snap import create_snap, list_snaps, restore_snap, diff_snap
from devtoolkit.bridge import sync_all, import_from, export_to
from devtoolkit.checker import run_check, detect_tech_stack
from devtoolkit.fix_paths import fix_all_paths
from devtoolkit.progress import (
    create_task, update_task_status, add_subtask, complete_subtask,
    start_session, end_session, list_tasks, show_progress, add_note, compact_sessions, export_summary
)

# 动态推断项目根目录（devtoolkit/src/../.. = 项目根）
# 支持 devtoolkit 被复制到任意项目下使用
PROJECT_ROOT = SCRIPT_DIR.parent.parent


def main():
    parser = argparse.ArgumentParser(prog="devtoolkit", description="DevToolkit - AI辅助开发工具包")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    
    subparsers = parser.add_subparsers(dest="command", help="可用命令")
    
    # ==================== 测试命令 ====================
    test_parser = subparsers.add_parser("test", help="测试工具")
    test_sub = test_parser.add_subparsers(dest="test_command", help="测试子命令")
    
    # 测试执行
    run_parser = test_sub.add_parser("run", help="执行测试")
    run_parser.add_argument("--pattern", default="test_*.py", help="测试文件模式")
    run_parser.add_argument("--framework", default="auto", help="测试框架: auto/pytest/jest/playwright/cypress")
    run_parser.add_argument("--parallel", action="store_true", help="并行执行")
    run_parser.add_argument("--no-record", action="store_true", help="不自动记录失败测试")
    run_parser.add_argument("--cov", action="store_true", help="带覆盖率")
    run_parser.add_argument("--ci", action="store_true", help="生成CI工作流")
    run_parser.add_argument("--verbose", "-v", action="store_true", default=True)
    
    # 测试生成
    gen_parser = test_sub.add_parser("gen", help="生成测试")
    gen_parser.add_argument("--file", help="源文件路径")
    gen_parser.add_argument("--missing", action="store_true", help="为未覆盖代码生成")
    gen_parser.add_argument("--framework", default="pytest", help="测试框架")
    gen_parser.add_argument("--mock", action="store_true", help="生成Mock模板")
    gen_parser.add_argument("--param", action="store_true", help="生成参数化测试")
    gen_parser.add_argument("--ai", action="store_true", help="AI生成测试")
    
    # 测试分析
    analyze_parser = test_sub.add_parser("analyze", help="分析测试")
    analyze_parser.add_argument("--coverage", action="store_true", help="覆盖率分析")
    analyze_parser.add_argument("--mutation", action="store_true", help="变异测试")
    analyze_parser.add_argument("--smells", action="store_true", help="测试异味检测")
    analyze_parser.add_argument("--flaky", action="store_true", help="虚假测试检测")
    analyze_parser.add_argument("--complexity", action="store_true", help="复杂度分析")
    analyze_parser.add_argument("--full", action="store_true", help="完整分析")
    analyze_parser.add_argument("--suggest", action="store_true", help="智能分析建议")
    
    # 测试规划
    plan_parser = test_sub.add_parser("plan", help="测试规划")
    plan_parser.add_argument("--changed", help="变更文件(逗号分隔)")
    plan_parser.add_argument("--regression", action="store_true", help="回归测试选择")
    plan_parser.add_argument("--blindspots", action="store_true", help="测试盲点")
    plan_parser.add_argument("--execute", action="store_true", help="执行计划")
    plan_parser.add_argument("--ci", action="store_true", help="生成CI工作流")
    plan_parser.add_argument("--save", action="store_true", help="保存CI工作流")
    
    # 测试Evolution
    evolve_parser = test_sub.add_parser("evolve", help="测试Evolution")
    evolve_parser.add_argument("--record", help="记录失败: test_name|error|type")
    evolve_parser.add_argument("--verify", help="验证修复")
    evolve_parser.add_argument("--review", action="store_true", help="强制复习")
    evolve_parser.add_argument("--merge", help="合并到共享库")
    evolve_parser.add_argument("--analyze", action="store_true", help="分析错误模式")
    
    # ==================== 原有命令 ====================
    
    # 错误命令
    evo_parser = subparsers.add_parser("errors", help="错误管理")
    evo_parser.add_argument("--add", nargs=4, metavar=("CATEGORY", "SUMMARY", "PROBLEM", "SOLUTION"), help="添加错误")
    evo_parser.add_argument("--list", action="store_true", help="列出错误")
    evo_parser.add_argument("--search", metavar="KEYWORD", help="搜索")
    evo_parser.add_argument("--compact", action="store_true", help="压缩")
    
    # 强制复习
    subparsers.add_parser("review-required", help="强制复习")
    
    # 审查
    review_parser = subparsers.add_parser("review", help="代码审查")
    review_parser.add_argument("--file", metavar="FILE")
    review_parser.add_argument("--related", action="store_true")
    review_parser.add_argument("--all", action="store_true")
    review_parser.add_argument("--dim", help="审查维度: reuse/quality/efficiency/all")
    
    # 快照
    snap_parser = subparsers.add_parser("snap", help="快照")
    snap_parser.add_argument("--create", metavar="MSG")
    snap_parser.add_argument("--list", action="store_true")
    snap_parser.add_argument("--restore", metavar="ID")
    snap_parser.add_argument("--diff", metavar="ID")
    
    # 同步
    sync_parser = subparsers.add_parser("sync", help="同步")
    sync_parser.add_argument("--all", action="store_true")
    sync_parser.add_argument("--export", metavar="FMT")
    
    # 初始化
    init_parser = subparsers.add_parser("init", help="初始化项目")
    init_parser.add_argument("--full", action="store_true", help="完整初始化 (含CI配置)")
    init_parser.add_argument("--ci", action="store_true", help="生成CI配置")

    # 一体化检查
    check_parser = subparsers.add_parser("check", help="一体化检查: lint + 测试 + 安全 + 错误复习")
    check_parser.add_argument("--no-lint", action="store_true", help="跳过 lint")
    check_parser.add_argument("--no-test", action="store_true", help="跳过测试")
    check_parser.add_argument("--no-security", action="store_true", help="跳过安全扫描")
    check_parser.add_argument("--no-review", action="store_true", help="跳过错误复习")
    check_parser.add_argument("--ci", action="store_true", help="生成 CI 配置")
    check_parser.add_argument("--save", action="store_true", help="保存 CI 工作流")
    check_parser.add_argument("--tech", help="指定技术栈 (python/javascript/typescript)")
    check_parser.add_argument("--quiet", "-q", action="store_true", help="静默模式")

    # 技术栈检测
    subparsers.add_parser("detect", help="检测项目技术栈")

    # 路径自愈
    fix_parser = subparsers.add_parser("fix-paths", help="修复硬编码路径（复制到新项目后运行）")
    fix_parser.add_argument("--dry-run", action="store_true", help="只扫描不修改")

    # 记忆系统
    memory_parser = subparsers.add_parser("memory", help="记忆系统")
    memory_sub = memory_parser.add_subparsers(dest="memory_command", help="记忆子命令")

    mem_add_p = memory_sub.add_parser("add", help="添加记忆")
    mem_add_p.add_argument("--type", required=True, help="类型: decision/lesson/context/preference/feedback")
    mem_add_p.add_argument("--title", required=True, help="标题")
    mem_add_p.add_argument("--content", required=True, help="内容")
    mem_add_p.add_argument("--tags", help="标签 (逗号分隔)")
    mem_add_p.add_argument("--severity", help="严重性: low/medium/high/critical")

    mem_search_p = memory_sub.add_parser("search", help="搜索记忆")
    mem_search_p.add_argument("query", help="搜索关键词")
    mem_search_p.add_argument("--type", help="过滤类型")
    mem_search_p.add_argument("--status", help="过滤状态")

    mem_list_p = memory_sub.add_parser("list", help="列出记忆")
    mem_list_p.add_argument("--type", help="过滤类型")
    mem_list_p.add_argument("--status", help="过滤状态")
    mem_list_p.add_argument("--limit", type=int, default=20, help="最大返回数")

    mem_archive_p = memory_sub.add_parser("archive", help="归档记忆")
    mem_archive_p.add_argument("id", help="记忆 ID")

    memory_sub.add_parser("compact", help="压缩旧记忆")
    memory_sub.add_parser("stats", help="记忆统计")

    mem_recall_p = memory_sub.add_parser("recall", help="召回相关记忆")
    mem_recall_p.add_argument("--query", help="任务描述")
    mem_recall_p.add_argument("--files", help="文件列表 (逗号分隔)")

    # 协调器
    coord_parser = subparsers.add_parser("coord", help="多 Agent 协调")
    coord_sub = coord_parser.add_subparsers(dest="coord_command", help="协调子命令")

    coord_decomp_p = coord_sub.add_parser("decompose", help="分解任务")
    coord_decomp_p.add_argument("--goal", required=True, help="总体目标")
    coord_decomp_p.add_argument("--subtasks", help="子任务 (逗号分隔)")

    coord_batch_p = coord_sub.add_parser("batch", help="批量处理")
    coord_batch_p.add_argument("--files", required=True, help="文件列表 (逗号分隔)")
    coord_batch_p.add_argument("--task", required=True, help="任务描述")

    coord_list_p = coord_sub.add_parser("list", help="列出计划")
    coord_list_p.add_argument("--status", help="过滤状态")

    coord_status_p = coord_sub.add_parser("status", help="查看计划状态")
    coord_status_p.add_argument("id", help="计划 ID")

    # 任务管理
    task_parser = subparsers.add_parser("task", help="任务管理")
    task_sub = task_parser.add_subparsers(dest="task_command", help="任务子命令")

    task_create_p = task_sub.add_parser("create", help="创建任务")
    task_create_p.add_argument("subject", help="任务主题")
    task_create_p.add_argument("--details", default="", help="详细描述")
    task_create_p.add_argument("--priority", default="medium", help="优先级: high/medium/low")
    task_create_p.add_argument("--blocks", help="阻塞的任务 ID (逗号分隔)")
    task_create_p.add_argument("--blocked-by", help="前置任务 ID (逗号分隔)")

    task_list_p = task_sub.add_parser("list", help="列出任务")
    task_list_p.add_argument("--status", help="过滤状态")

    task_start_p = task_sub.add_parser("start", help="开始任务")
    task_start_p.add_argument("id", help="任务 ID")

    task_complete_p = task_sub.add_parser("complete", help="完成任务")
    task_complete_p.add_argument("id", help="任务 ID")

    task_block_p = task_sub.add_parser("block", help="阻塞任务")
    task_block_p.add_argument("id", help="任务 ID")
    task_block_p.add_argument("reason", help="阻塞原因")

    task_sub.add_parser("report", help="状态报告")

    # 权限管理
    perm_parser = subparsers.add_parser("perm", help="权限管理")
    perm_sub = perm_parser.add_subparsers(dest="perm_command", help="权限子命令")

    perm_check_p = perm_sub.add_parser("check", help="检查权限")
    perm_check_p.add_argument("--tool", required=True, help="工具名称")
    perm_check_p.add_argument("--action", required=True, help="操作内容")

    perm_add_p = perm_sub.add_parser("add", help="添加规则")
    perm_add_p.add_argument("--behavior", required=True, help="行为: allow/deny/ask")
    perm_add_p.add_argument("--pattern", required=True, help="通配符模式")
    perm_add_p.add_argument("--source", default="custom", help="来源")

    perm_remove_p = perm_sub.add_parser("remove", help="删除规则")
    perm_remove_p.add_argument("--pattern", required=True, help="规则模式")

    perm_list_p = perm_sub.add_parser("list", help="列出规则")
    perm_list_p.add_argument("--behavior", help="过滤行为: allow/deny/ask")

    # 技能系统
    skill_parser = subparsers.add_parser("skill", help="技能系统")
    skill_sub = skill_parser.add_subparsers(dest="skill_command", help="技能子命令")

    skill_sub.add_parser("list", help="列出技能")

    skill_get_p = skill_sub.add_parser("get", help="获取技能")
    skill_get_p.add_argument("name", help="技能名称")

    skill_recall_p = skill_sub.add_parser("recall", help="根据上下文召回技能")
    skill_recall_p.add_argument("query", help="上下文关键词")

    skill_create_p = skill_sub.add_parser("create", help="创建技能")
    skill_create_p.add_argument("name", help="技能名称")
    skill_create_p.add_argument("--description", required=True, help="描述")
    skill_create_p.add_argument("--when", required=True, help="触发条件")
    skill_create_p.add_argument("--content", required=True, help="内容")
    skill_create_p.add_argument("--tags", help="标签 (逗号分隔)")

    # 会话捕获
    capture_parser = subparsers.add_parser("capture", help="会话捕获")
    capture_sub = capture_parser.add_subparsers(dest="capture_command", help="捕获子命令")

    capture_file_p = capture_sub.add_parser("file", help="从文件捕获")
    capture_file_p.add_argument("--file", required=True, help="会话日志文件")
    capture_file_p.add_argument("--name", required=True, help="技能名称")
    capture_file_p.add_argument("--description", required=True, help="描述")
    capture_file_p.add_argument("--when", required=True, help="触发条件")

    capture_interactive_p = capture_sub.add_parser("interactive", help="交互式捕获")
    capture_interactive_p.add_argument("goal", help="目标描述")

    # ==================== 开发进度命令 ====================
    progress_parser = subparsers.add_parser("progress", help="开发进度管理")
    progress_sub = progress_parser.add_subparsers(dest="progress_command", help="进度子命令")

    progress_create_p = progress_sub.add_parser("create", help="创建新任务")
    progress_create_p.add_argument("title", help="任务标题")
    progress_create_p.add_argument("--goal", dest="goals", action="append", help="任务目标 (可多次使用)")
    progress_create_p.add_argument("--subtask", dest="subtasks", action="append", help="子任务 (格式: ID:标题)")

    progress_status_p = progress_sub.add_parser("status", help="更新任务状态")
    progress_status_p.add_argument("task_id", help="任务ID (如 T1)")
    progress_status_p.add_argument("status", choices=["pending", "in_progress", "completed", "cancelled"], help="新状态")

    progress_subtask_p = progress_sub.add_parser("subtask", help="子任务管理")
    progress_subtask_p.add_argument("task_id", help="任务ID")
    progress_subtask_p.add_argument("subtask_id", help="子任务ID")
    progress_subtask_p.add_argument("action", choices=["add", "complete"], help="操作")
    progress_subtask_p.add_argument("title", help="子任务标题")
    progress_subtask_p.add_argument("--detail", dest="details", action="append", help="详情")

    progress_session_p = progress_sub.add_parser("session", help="会话管理")
    progress_session_p.add_argument("action", choices=["start", "end"], help="操作")
    progress_session_p.add_argument("session_id", nargs="?", help="会话ID")
    progress_session_p.add_argument("--description", dest="desc", help="会话描述")

    progress_sub.add_parser("list", help="列出所有任务")
    progress_sub.add_parser("show", help="显示进度概览")
    progress_sub.add_parser("summary", help="导出进度摘要")

    progress_note_p = progress_sub.add_parser("note", help="添加备注")
    progress_note_p.add_argument("content", help="备注内容")
    progress_note_p.add_argument("--type", default="general", help="类型: general/decision/issue/warning")

    progress_sub.add_parser("compact", help="压缩会话记录")

    # 配置
    config_parser = subparsers.add_parser("config", help="统一配置")
    config_sub = config_parser.add_subparsers(dest="config_command", help="配置子命令")
    config_sub.add_parser("show", help="显示配置")
    config_set_p = config_sub.add_parser("set", help="设置配置")
    config_set_p.add_argument("key", help="配置键 (点号分隔)")
    config_set_p.add_argument("value", help="配置值")
    config_sub.add_parser("reset", help="重置配置")
    
    # ==================== Hermes整合命令 ====================
    hermes_parser = subparsers.add_parser("hermes", help="Hermes高价值功能")
    hermes_sub = hermes_parser.add_subparsers(dest="hermes_command", help="Hermes子命令")
    
    # Hermes skill子命令
    hermes_skill_p = hermes_sub.add_parser("skill", help="Hermes技能系统")
    hermes_skill_sub = hermes_skill_p.add_subparsers(dest="skill_subcommand")
    hermes_skill_sub.add_parser("discover", help="发现技能")
    hermes_skill_list_p = hermes_skill_sub.add_parser("hermes-list", help="列出Hermes技能")
    hermes_skill_list_p.add_argument("--category", help="分类过滤")
    
    # Hermes session子命令
    hermes_session_p = hermes_sub.add_parser("session", help="会话搜索")
    hermes_session_sub = hermes_session_p.add_subparsers(dest="session_subcommand")
    hermes_session_search_p = hermes_session_sub.add_parser("search", help="搜索会话")
    hermes_session_search_p.add_argument("query", help="搜索内容")
    hermes_session_search_p.add_argument("--limit", type=int, default=10, help="结果数量")
    hermes_session_index_p = hermes_session_sub.add_parser("index", help="索引会话")
    hermes_session_index_p.add_argument("--session-id", help="会话ID")
    
    # Hermes memory子命令
    hermes_memory_p = hermes_sub.add_parser("memory", help="记忆系统")
    hermes_memory_sub = hermes_memory_p.add_subparsers(dest="memory_subcommand")
    hermes_memory_get_p = hermes_memory_sub.add_parser("get", help="获取记忆")
    hermes_memory_add_p = hermes_memory_sub.add_parser("add", help="添加记忆")
    hermes_memory_add_p.add_argument("key", help="记忆键")
    hermes_memory_add_p.add_argument("value", help="记忆值")
    hermes_memory_add_p.add_argument("--category", default="lesson", help="分类")
    
    # Hermes sandbox子命令
    hermes_sandbox_p = hermes_sub.add_parser("sandbox", help="沙箱执行")
    hermes_sandbox_sub = hermes_sandbox_p.add_subparsers(dest="sandbox_subcommand")
    hermes_sandbox_sub.add_parser("status", help="检查沙箱状态")
    hermes_sandbox_run_p = hermes_sandbox_sub.add_parser("run", help="安全模式运行代码")
    hermes_sandbox_run_p.add_argument("code", help="要执行的代码")
    hermes_sandbox_run_p.add_argument("--safe", action="store_true", default=True, help="安全模式")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    try:
        # Windows UTF-8 支持
        if sys.platform == 'win32':
            import io
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        
        # 设置工作目录
        os.chdir(PROJECT_ROOT)
        # ==================== 测试命令处理 ====================
        if args.command == "test":
            from devtoolkit.test_runner import run_tests
            from devtoolkit.test_generator import generate_tests
            from devtoolkit.test_analyzer import analyze_tests
            from devtoolkit.test_planner import plan_tests
            from devtoolkit.test_evolution import test_evolve
            
            if args.test_command == "run":
                run_tests(
                    pattern=args.pattern,
                    framework=args.framework,
                    parallel=args.parallel,
                    coverage=args.cov,
                    verbose=args.verbose,
                    ci=args.ci,
                    auto_record=not args.no_record
                )

            elif args.test_command == "gen":
                generate_tests(
                    file_path=args.file,
                    missing=args.missing,
                    framework=args.framework,
                    mock=args.mock,
                    param=args.param,
                    ai=args.ai
                )
            elif args.test_command == "analyze":
                if args.suggest:
                    from devtoolkit.test_analyzer import analyze_and_suggest
                    analyze_and_suggest()
                else:
                    analyze_tests(
                        coverage=args.coverage,
                        mutation=args.mutation,
                        smells=args.smells,
                        flaky=args.flaky,
                        complexity=args.complexity,
                        full=args.full
                    )
            elif args.test_command == "plan":
                plan_tests(
                    changed=args.changed,
                    regression=args.regression,
                    blindspots=args.blindspots,
                    execute=args.execute,
                    ci=args.ci,
                    save_ci=args.save
                )
            elif args.test_command == "evolve":
                test_evolve(
                    record=args.record,
                    verify=args.verify,
                    review=args.review,
                    merge=args.merge,
                    analyze=args.analyze
                )
            else:
                print("测试子命令: run|gen|analyze|plan|evolve")
        
        # ==================== 原有命令处理 ====================
        elif args.command == "errors":
            if args.add:
                add_error(*args.add)
            elif args.list:
                show_errors()
            elif args.search:
                search_errors(args.search)
            elif args.compact:
                compact_errors()
            else:
                show_errors()
                
        elif args.command == "review-required":
            require_review()
            
        elif args.command == "review":
            from devtoolkit.reviewer import review_code, review_three_dim
            if args.dim:
                review_three_dim(
                    file_path=args.file,
                    dimension=args.dim if args.dim != "all" else None,
                    all_files=args.all
                )
            elif args.file:
                review_code(args.file, check_related=args.related)
            elif args.all:
                review_three_dim(all_files=True)
            else:
                review_code(None, check_related=args.related)
                
        elif args.command == "snap":
            if args.create:
                create_snap(args.create)
            elif args.list:
                list_snaps()
            elif args.restore:
                restore_snap(args.restore)
            elif args.diff:
                diff_snap(args.diff)
            else:
                list_snaps()
                
        elif args.command == "sync":
            if args.all:
                sync_all()
            elif args.export:
                export_to(args.export)
                
        elif args.command == "progress":
            if args.progress_command == "create":
                goals = args.goals or []
                subtasks = {}
                if args.subtasks:
                    for st in args.subtasks:
                        if ":" in st:
                            sid, title = st.split(":", 1)
                            subtasks[sid] = {"title": title, "status": "pending", "details": []}
                create_task(args.title, goals, subtasks)
            elif args.progress_command == "status":
                update_task_status(args.task_id, args.status)
            elif args.progress_command == "subtask":
                if args.action == "add":
                    add_subtask(args.task_id, args.subtask_id, args.title, args.details)
                elif args.action == "complete":
                    complete_subtask(args.task_id, args.subtask_id)
            elif args.progress_command == "session":
                if args.action == "start":
                    start_session(args.desc or "")
                elif args.action == "end":
                    end_session(args.session_id or "")
            elif args.progress_command == "list":
                tasks = list_tasks()
                for t in tasks:
                    status = "✅" if t["status"] == "completed" else "🔄" if t["status"] == "in_progress" else "⏳"
                    print(f"{status} {t['id']}: {t['title']}")
            elif args.progress_command == "show":
                show_progress()
            elif args.progress_command == "summary":
                print(export_summary())
            elif args.progress_command == "note":
                add_note(args.content, args.type)
            elif args.progress_command == "compact":
                compact_sessions()

        elif args.command == "init":
            Path(".devtoolkit").mkdir(exist_ok=True)
            Path(".devtoolkit/snapshots").mkdir(exist_ok=True)
            print("✅ 初始化完成!")

            # 检测技术栈
            tech = detect_tech_stack()
            print(f"  检测到技术栈: {tech['primary']}")
            if tech['frameworks']:
                print(f"  测试框架: {', '.join(tech['frameworks'])}")
            if tech['linters']:
                print(f"  Lint 工具: {', '.join(tech['linters'])}")

            # 完整初始化
            if args.full:
                # 生成 CI 配置
                from devtoolkit.checker import generate_ci_config
                ci_dir = PROJECT_ROOT / ".github" / "workflows"
                ci_dir.mkdir(parents=True, exist_ok=True)
                ci_content = generate_ci_config(tech)
                with open(ci_dir / "devtoolkit-check.yml", 'w', encoding='utf-8') as f:
                    f.write(ci_content)
                print("  ✅ 已生成 CI 工作流: .github/workflows/devtoolkit-check.yml")

                # 创建 .trufflehogignore
                truffleignore = PROJECT_ROOT / ".trufflehogignore"
                if not truffleignore.exists():
                    with open(truffleignore, 'w', encoding='utf-8') as f:
                        f.write("node_modules/\n.git/\n__pycache__/\n.devtoolkit/\n*.lock\n")
                    print("  ✅ 已创建 .trufflehogignore")

                # 创建 .gitignore 补充
                gitignore = PROJECT_ROOT / ".gitignore"
                if gitignore.exists():
                    content = gitignore.read_text(encoding='utf-8')
                    additions = []
                    if ".devtoolkit" not in content:
                        additions.append(".devtoolkit/")
                    if additions:
                        with open(gitignore, 'a', encoding='utf-8') as f:
                            f.write("\n# DevToolkit\n" + "\n".join(additions) + "\n")
                        print("  ✅ 已更新 .gitignore")

            elif args.ci:
                from devtoolkit.checker import generate_ci_config
                ci_dir = PROJECT_ROOT / ".github" / "workflows"
                ci_dir.mkdir(parents=True, exist_ok=True)
                ci_content = generate_ci_config(tech)
                with open(ci_dir / "devtoolkit-check.yml", 'w', encoding='utf-8') as f:
                    f.write(ci_content)
                print("  ✅ 已生成 CI 工作流: .github/workflows/devtoolkit-check.yml")

        elif args.command == "check":
            run_check(
                lint=not args.no_lint,
                test=not args.no_test,
                security=not args.no_security,
                review=not args.no_review,
                ci=args.ci,
                save_ci=args.save,
                verbose=not args.quiet,
                tech_stack_override=args.tech
            )

        elif args.command == "detect":
            tech = detect_tech_stack()
            print("\n技术栈检测:")
            print(f"  主要语言: {tech['primary']}")
            print(f"  测试框架: {', '.join(tech['frameworks']) if tech['frameworks'] else '未检测到'}")
            print(f"  Lint 工具: {', '.join(tech['linters']) if tech['linters'] else '未检测到'}")
            print(f"  package.json: {'Yes' if tech['has_package_json'] else 'No'}")
            print(f"  requirements.txt: {'Yes' if tech['has_requirements_txt'] else 'No'}")
            print(f"  pyproject.toml: {'Yes' if tech['has_pyproject_toml'] else 'No'}")

        elif args.command == "fix-paths":
            fix_all_paths(dry_run=args.dry_run)

        elif args.command == "memory":
            from devtoolkit.memory.memdir import (
                memory_add, memory_search, memory_list,
                memory_archive, memory_compact, memory_stats
            )
            from devtoolkit.memory.recall import memory_recall

            if not hasattr(args, 'memory_command') or not args.memory_command:
                print("记忆子命令: add/search/list/archive/compact/stats/recall")
            elif args.memory_command == "add":
                memory_add(args.type, args.title, args.content, tags=args.tags, severity=args.severity)
            elif args.memory_command == "search":
                memory_search(args.query, mem_type=args.type, status=args.status)
            elif args.memory_command == "list":
                memory_list(mem_type=args.type, status=args.status, limit=args.limit)
            elif args.memory_command == "archive":
                memory_archive(args.id)
            elif args.memory_command == "compact":
                memory_compact()
            elif args.memory_command == "stats":
                memory_stats()
            elif args.memory_command == "recall":
                memory_recall(query=args.query, files=args.files)

        elif args.command == "coord":
            from devtoolkit.core.coordinator import coord_decompose, coord_batch, coord_list, coord_status
            if not hasattr(args, 'coord_command') or not args.coord_command:
                print("协调子命令: decompose/batch/list/status")
            elif args.coord_command == "decompose":
                coord_decompose(args.goal, subtasks=args.subtasks)
            elif args.coord_command == "batch":
                coord_batch(args.files, task=args.task)
            elif args.coord_command == "list":
                coord_list(status=args.status)
            elif args.coord_command == "status":
                coord_status(args.id)

        elif args.command == "task":
            from devtoolkit.core.tasks import (
                task_create, task_list, task_start,
                task_complete, task_block, task_report
            )
            if not hasattr(args, 'task_command') or not args.task_command:
                print("任务子命令: create/list/start/complete/block/report")
            elif args.task_command == "create":
                task_create(args.subject, details=args.details, priority=args.priority,
                           blocks=args.blocks, blocked_by=args.blocked_by)
            elif args.task_command == "list":
                task_list(status=args.status)
            elif args.task_command == "start":
                task_start(args.id)
            elif args.task_command == "complete":
                task_complete(args.id)
            elif args.task_command == "block":
                task_block(args.id, args.reason)
            elif args.task_command == "report":
                task_report()

        elif args.command == "perm":
            from devtoolkit.core.permissions import perm_check, perm_add, perm_remove, perm_list
            if not hasattr(args, 'perm_command') or not args.perm_command:
                print("权限子命令: check/add/remove/list")
            elif args.perm_command == "check":
                perm_check(args.tool, args.action)
            elif args.perm_command == "add":
                perm_add(args.behavior, args.pattern, source=args.source)
            elif args.perm_command == "remove":
                perm_remove(args.pattern)
            elif args.perm_command == "list":
                perm_list(behavior=args.behavior)

        elif args.command == "skill":
            from devtoolkit.core.skills import skill_list, skill_get, skill_recall, skill_create
            if not hasattr(args, 'skill_command') or not args.skill_command:
                print("技能子命令: list/get/recall/create")
            elif args.skill_command == "list":
                skill_list()
            elif args.skill_command == "get":
                skill_get(args.name)
            elif args.skill_command == "recall":
                skill_recall(args.query)
            elif args.skill_command == "create":
                skill_create(args.name, description=args.description, when_to_use=args.when,
                           content=args.content, tags=args.tags)

        elif args.command == "capture":
            from devtoolkit.review.capture import capture_from_file, capture_interactive
            if not hasattr(args, 'capture_command') or not args.capture_command:
                print("捕获子命令: file/interactive")
            elif args.capture_command == "file":
                capture_from_file(args.file, args.name, args.description, args.when)
            elif args.capture_command == "interactive":
                capture_interactive(args.goal)

        elif args.command == "config":
            from devtoolkit.config import config_show, config_set, config_reset
            if not hasattr(args, 'config_command') or not args.config_command:
                print("配置子命令: show/set/reset")
            elif args.config_command == "show":
                config_show()
            elif args.config_command == "set":
                config_set(args.key, args.value)
            elif args.config_command == "reset":
                config_reset()

        # ==================== Hermes整合命令 ====================
        elif args.command == "hermes":
            from devtoolkit.hermes import (
                discover_skills, get_skill, search_skills, list_skills,
                search_sessions, index_session, get_session,
                get_memory, add_memory, execute_sandbox, check_sandbox_status
            )
            if not hasattr(args, 'hermes_command') or not args.hermes_command:
                print("Hermes子命令:")
                print("  skill discover    - 发现并加载技能")
                print("  skill hermes-list - 列出Hermes技能")
                print("  session search    - 搜索会话")
                print("  session index     - 索引当前会话")
                print("  memory get        - 获取记忆")
                print("  memory add        - 添加记忆")
                print("  sandbox status    - 检查沙箱状态")
                print("  sandbox run       - 安全模式运行代码")
            elif args.hermes_command == "skill":
                if args.skill_subcommand == "discover":
                    count = discover_skills()
                    print(f"已发现 {count} 个Hermes技能")
                elif args.skill_subcommand == "hermes-list":
                    skills = list_skills(category=args.category)
                    print(f"Hermes技能 ({len(skills)}个):")
                    for s in skills:
                        print(f"  - {s.name}: {s.description[:60]}")
            elif args.hermes_command == "session":
                if args.session_subcommand == "search":
                    results = search_sessions(args.query, limit=args.limit)
                    print(f"会话搜索结果 ({len(results)}个):")
                    for r in results:
                        print(f"  [{r.relevance:.2f}] {r.session_id}: {r.preview[:60]}")
                elif args.session_subcommand == "index":
                    print("请提供会话ID和消息")
            elif args.hermes_command == "memory":
                if args.memory_subcommand == "get":
                    mem = get_memory()
                    if mem:
                        print(mem.get_short_term()[:500])
                elif args.memory_subcommand == "add":
                    success = add_memory(args.key, args.value, args.category)
                    print(f"添加{'成功' if success else '失败'}")
            elif args.hermes_command == "sandbox":
                if args.sandbox_subcommand == "status":
                    status = check_sandbox_status()
                    print(f"Docker: {status.get('docker_installed')}")
                    print(f"镜像: {status.get('image_exists')}")
                    print(f"可执行: {status.get('can_execute')}")
                elif args.sandbox_subcommand == "run":
                    result = execute_sandbox(args.code, safe_mode=True)
                    print(f"成功: {result.success}")
                    print(f"输出: {result.stdout}")
                    if result.stderr:
                        print(f"错误: {result.stderr}")

    except Exception as e:
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

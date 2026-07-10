# -*- coding: utf-8 -*-
"""开发进度记录模块"""
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any

# 动态推断项目根目录: devtoolkit/src/devtoolkit/../../../ = 项目根
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
PROGRESS_DIR = PROJECT_ROOT / "dev-progress"
PROGRESS_FILE = PROGRESS_DIR / "progress.json"


def ensure_progress_dir():
    """确保进度目录存在"""
    PROGRESS_DIR.mkdir(parents=True, exist_ok=True)
    if not PROGRESS_FILE.exists():
        _init_progress_file()


def _init_progress_file():
    """初始化进度文件"""
    data = {
        "version": "1.0",
        "lastUpdated": datetime.now().isoformat(),
        "currentSession": None,
        "tasks": {},
        "sessions": [],
        "projectSnapshot": {},
        "knownIssues": []
    }
    with open(PROGRESS_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_progress() -> Dict[str, Any]:
    """加载进度数据"""
    ensure_progress_dir()
    with open(PROGRESS_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_progress(data: Dict[str, Any]):
    """保存进度数据"""
    ensure_progress_dir()
    data["lastUpdated"] = datetime.now().isoformat()
    with open(PROGRESS_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def create_task(title: str, goals: List[str], subtasks: Optional[Dict] = None) -> str:
    """创建新任务
    
    Args:
        title: 任务标题
        goals: 任务目标列表
        subtasks: 子任务字典
        
    Returns:
        任务ID
    """
    data = load_progress()
    
    # 生成任务ID (T1, T2, ...)
    existing_tasks = [k for k in data["tasks"].keys() if k.startswith("T")]
    task_num = len(existing_tasks) + 1
    task_id = f"T{task_num}"
    
    task = {
        "title": title,
        "status": "in_progress",
        "startedAt": datetime.now().isoformat(),
        "completedAt": None,
        "goals": goals,
        "subtasks": subtasks or {}
    }
    
    data["tasks"][task_id] = task
    save_progress(data)
    
    print(f"✅ 任务已创建: {task_id} - {title}")
    return task_id


def update_task_status(task_id: str, status: str):
    """更新任务状态
    
    Args:
        task_id: 任务ID (如 T1)
        status: 状态 (pending/in_progress/completed/cancelled)
    """
    data = load_progress()
    
    if task_id not in data["tasks"]:
        print(f"❌ 任务不存在: {task_id}")
        return
    
    data["tasks"][task_id]["status"] = status
    
    if status == "completed":
        data["tasks"][task_id]["completedAt"] = datetime.now().isoformat()
    
    save_progress(data)
    print(f"✅ 任务状态已更新: {task_id} -> {status}")


def add_subtask(task_id: str, subtask_id: str, title: str, details: Optional[List[str]] = None):
    """添加子任务
    
    Args:
        task_id: 任务ID
        subtask_id: 子任务ID (如 T1.1)
        title: 子任务标题
        details: 详情列表
    """
    data = load_progress()
    
    if task_id not in data["tasks"]:
        print(f"❌ 任务不存在: {task_id}")
        return
    
    data["tasks"][task_id]["subtasks"][subtask_id] = {
        "title": title,
        "status": "pending",
        "details": details or []
    }
    
    save_progress(data)
    print(f"✅ 子任务已添加: {task_id}/{subtask_id} - {title}")


def complete_subtask(task_id: str, subtask_id: str):
    """标记子任务完成"""
    data = load_progress()
    
    if task_id in data["tasks"] and subtask_id in data["tasks"][task_id]["subtasks"]:
        data["tasks"][task_id]["subtasks"][subtask_id]["status"] = "completed"
        save_progress(data)
        print(f"✅ 子任务已完成: {task_id}/{subtask_id}")


def start_session(description: str) -> str:
    """开始新会话
    
    Args:
        description: 会话描述
        
    Returns:
        会话ID
    """
    data = load_progress()
    
    session_id = f"ses_{datetime.now().strftime('%Y%m%d')}_{len(data['sessions']) + 1:03d}"
    
    data["currentSession"] = session_id
    data["sessions"].append({
        "sessionId": session_id,
        "startedAt": datetime.now().isoformat(),
        "description": description
    })
    
    save_progress(data)
    print(f"📝 会话已开始: {session_id}")
    return session_id


def end_session(session_id: str, completed: bool = True):
    """结束会话
    
    Args:
        session_id: 会话ID
        completed: 是否成功完成
    """
    data = load_progress()
    
    for session in data["sessions"]:
        if session["sessionId"] == session_id:
            session["endedAt"] = datetime.now().isoformat()
            session["completed"] = completed
            break
    
    save_progress(data)
    print(f"📝 会话已结束: {session_id}")


def list_tasks() -> List[Dict[str, Any]]:
    """列出所有任务"""
    data = load_progress()
    return [
        {
            "id": task_id,
            "title": task["title"],
            "status": task["status"],
            "startedAt": task.get("startedAt"),
            "completedAt": task.get("completedAt")
        }
        for task_id, task in data["tasks"].items()
    ]


def show_progress():
    """显示当前进度"""
    data = load_progress()
    
    print("\n" + "="*60)
    print("📊 开发进度")
    print("="*60)
    
    # 显示任务
    print("\n📋 任务列表:")
    for task_id, task in data["tasks"].items():
        status_icon = {
            "pending": "⏳",
            "in_progress": "🔄",
            "completed": "✅",
            "cancelled": "❌"
        }.get(task["status"], "❓")
        
        print(f"  {status_icon} {task_id}: {task['title']}")
        print(f"      状态: {task['status']}")
        
        # 显示子任务
        if task.get("subtasks"):
            for sub_id, sub in task["subtasks"].items():
                sub_status = "✅" if sub["status"] == "completed" else "⬜"
                print(f"        {sub_status} {sub_id}: {sub['title']}")
    
    # 显示会话
    print("\n📝 最近会话:")
    for session in data["sessions"][-5:]:
        print(f"  • {session['sessionId']}: {session['description']}")
    
    # 显示已知问题
    if data.get("knownIssues"):
        print("\n⚠️ 已知问题:")
        for issue in data["knownIssues"]:
            print(f"  • {issue}")
    
    print("\n" + "="*60)


def add_note(content: str, note_type: str = "general"):
    """添加备注/说明
    
    Args:
        content: 内容
        note_type: 类型 (general/decision/issue/warning)
    """
    data = load_progress()
    
    if "notes" not in data:
        data["notes"] = []
    
    data["notes"].append({
        "timestamp": datetime.now().isoformat(),
        "type": note_type,
        "content": content
    })
    
    save_progress(data)
    print(f"📝 备注已添加 [{note_type}]: {content[:50]}...")


def compact_sessions():
    """压缩会话记录，保留最近 N 条"""
    data = load_progress()
    max_sessions = 20
    
    if len(data["sessions"]) > max_sessions:
        data["sessions"] = data["sessions"][-max_sessions:]
        save_progress(data)
        print(f"✅ 会话记录已压缩，保留最近 {max_sessions} 条")
    else:
        print(f"ℹ️ 会话记录数量在限制内 ({len(data['sessions'])}/{max_sessions})")


def export_summary() -> str:
    """导出进度摘要"""
    data = load_progress()
    
    total = len(data["tasks"])
    completed = sum(1 for t in data["tasks"].values() if t["status"] == "completed")
    in_progress = sum(1 for t in data["tasks"].values() if t["status"] == "in_progress")
    
    return f"""
进度摘要:
- 总任务: {total}
- 已完成: {completed} ✅
- 进行中: {in_progress} 🔄
- 会话数: {len(data['sessions'])}
- 最后更新: {data['lastUpdated']}
"""

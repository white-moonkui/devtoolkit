# -*- coding: utf-8 -*-
"""DevToolkit Hermes FTS5 — FTS5会话搜索模块

整合自sisyphus-modules的FTS5搜索：
- SQLite FTS5全文索引
- 自然语言查询转换
- 跨会话信息检索
- 与DevToolkit会话系统集成
"""

import sqlite3
import json
import re
from pathlib import Path
from typing import List, Dict, Optional, Any, Tuple
from datetime import datetime

# ==================== 配置 ====================
# 动态推断项目根目录: devtoolkit/src/devtoolkit/hermes/../../../../ = 项目根
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent.parent
DB_FILE = PROJECT_ROOT / ".devtoolkit" / "sessions.db"


# ==================== 数据类 ====================

class Session:
    """会话记录"""
    def __init__(self, session_id: str, created_at: str, updated_at: str,
                 message_count: int, preview: str, content: str = ""):
        self.session_id = session_id
        self.created_at = created_at
        self.updated_at = updated_at
        self.message_count = message_count
        self.preview = preview
        self.content = content

    def to_dict(self) -> Dict:
        return {
            "session_id": self.session_id,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "message_count": self.message_count,
            "preview": self.preview
        }


class SearchResult:
    """搜索结果"""
    def __init__(self, session_id: str, created_at: str, preview: str, relevance: float):
        self.session_id = session_id
        self.created_at = created_at
        self.preview = preview
        self.relevance = relevance


# ==================== FTS5搜索核心 ====================

class SessionSearch:
    """会话搜索引擎"""
    
    def __init__(self, db_path: Path = None):
        self.db_path = db_path or DB_FILE
        self._init_db()
    
    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn
    
    def _init_db(self):
        """初始化数据库"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # 主表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                message_count INTEGER DEFAULT 0,
                preview TEXT,
                content TEXT
            )
        ''')
        
        # FTS5表
        cursor.execute('''
            CREATE VIRTUAL TABLE IF NOT EXISTS sessions_fts USING fts5(
                session_id,
                content,
                content='sessions',
                content_rowid='rowid'
            )
        ''')
        
        # 触发器
        cursor.execute('''
            CREATE TRIGGER IF NOT EXISTS sessions_ai AFTER INSERT ON sessions BEGIN
                INSERT INTO sessions_fts(session_id, content) 
                VALUES (new.session_id, new.content);
            END
        ''')
        
        cursor.execute('''
            CREATE TRIGGER IF NOT EXISTS sessions_ad AFTER DELETE ON sessions BEGIN
                INSERT INTO sessions_fts(sessions_fts, session_id, content) 
                VALUES('delete', old.session_id, old.content);
            END
        ''')
        
        cursor.execute('''
            CREATE TRIGGER IF NOT EXISTS sessions_au AFTER UPDATE ON sessions BEGIN
                INSERT INTO sessions_fts(sessions_fts, session_id, content) 
                VALUES('delete', old.session_id, old.content);
                INSERT INTO sessions_fts(session_id, content) 
                VALUES (new.session_id, new.content);
            END
        ''')
        
        conn.commit()
        conn.close()
    
    def index_session(self, session_id: str, messages: List[Dict], preview: str = None):
        """索引会话"""
        content_parts = []
        for msg in messages:
            role = msg.get('role', 'unknown')
            content = msg.get('content', '')
            if content:
                content_parts.append(f"{role}: {content[:500]}")
        
        content = "\n".join(content_parts)
        if not preview:
            preview = messages[0].get('content', '')[:200] if messages else ""
        
        conn = self._get_connection()
        cursor = conn.cursor()
        
        now = datetime.now().isoformat()
        cursor.execute('''
            INSERT OR REPLACE INTO sessions 
            (session_id, created_at, updated_at, message_count, preview, content)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (session_id, now, now, len(messages), preview, content))
        
        conn.commit()
        conn.close()
    
    def _parse_natural_query(self, query: str) -> Tuple[str, Dict]:
        """自然语言查询转换"""
        core_query = query
        
        # 时间相关词替换
        time_patterns = [
            (r'上次|之前|最近', 'recent'),
            (r'今天', 'today'),
            (r'昨天', 'yesterday'),
        ]
        
        for pattern, _ in time_patterns:
            core_query = re.sub(pattern, '', core_query)
        
        fts_query = core_query.strip()
        if not fts_query:
            fts_query = "*"
        
        return fts_query, {}
    
    def search(self, query: str, limit: int = 10) -> List[SearchResult]:
        """搜索会话"""
        fts_query, params = self._parse_natural_query(query)
        
        conn = self._get_connection()
        cursor = conn.cursor()
        
        sql = '''
            SELECT session_id, created_at, preview, bm25(sessions_fts) as rank
            FROM sessions_fts
            WHERE sessions_fts MATCH ?
            ORDER BY rank
            LIMIT ?
        '''
        
        try:
            cursor.execute(sql, (fts_query, limit))
            rows = cursor.fetchall()
        except Exception:
            # 回退到LIKE搜索
            sql = '''
                SELECT session_id, created_at preview, 0 as rank
                FROM sessions
                WHERE content LIKE ? OR preview LIKE ?
                ORDER BY updated_at DESC
                LIMIT ?
            '''
            like_query = f"%{query}%"
            cursor.execute(sql, (like_query, like_query, limit))
            rows = cursor.fetchall()
        
        conn.close()
        
        results = []
        for row in rows:
            relevance = abs(row['rank']) / 1000.0 if row['rank'] else 0.5
            results.append(SearchResult(
                session_id=row['session_id'],
                created_at=row['created_at'],
                preview=row['preview'] or '',
                relevance=min(1.0, relevance)
            ))
        
        return results
    
    def get_session(self, session_id: str) -> Optional[Session]:
        """获取完整会话"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT session_id, created_at, updated_at, message_count, preview, content
            FROM sessions
            WHERE session_id = ?
        ''', (session_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return Session(
                session_id=row['session_id'],
                created_at=row['created_at'],
                updated_at=row['updated_at'],
                message_count=row['message_count'],
                preview=row['preview'] or '',
                content=row['content'] or ''
            )
        return None
    
    def list_recent(self, limit: int = 20) -> List[Session]:
        """列出最近会话"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT session_id, created_at, updated_at, message_count, preview, content
            FROM sessions
            ORDER BY updated_at DESC
            LIMIT ?
        ''', (limit,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [Session(
            session_id=row['session_id'],
            created_at=row['created_at'],
            updated_at=row['updated_at'],
            message_count=row['message_count'],
            preview=row['preview'] or '',
            content=''
        ) for row in rows]
    
    def get_stats(self) -> Dict[str, int]:
        """获取统计"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) as count FROM sessions')
        total = cursor.fetchone()['count']
        
        cursor.execute('SELECT SUM(message_count) as count FROM sessions')
        messages = cursor.fetchone()['count'] or 0
        
        conn.close()
        
        return {"total_sessions": total, "total_messages": messages}


# ==================== 全局实例 ====================
_default_search = None

def get_search() -> SessionSearch:
    global _default_search
    if _default_search is None:
        _default_search = SessionSearch()
    return _default_search


# ==================== CLI兼容函数 ====================

def index_session(session_id: str, messages: List[Dict], preview: str = None):
    """索引会话"""
    return get_search().index_session(session_id, messages, preview)

def search_sessions(query: str, limit: int = 10) -> List[SearchResult]:
    """搜索会话"""
    return get_search().search(query, limit)

def get_session(session_id: str) -> Optional[Session]:
    """获取会话"""
    return get_search().get_session(session_id)

def list_recent_sessions(limit: int = 20) -> List[Session]:
    """列出最近会话"""
    return get_search().list_recent(limit)


# ==================== 与DevToolkit集成 ====================

def load_devtoolkit_history():
    """加载DevToolkit会话历史"""
    try:
        history_file = PROJECT_ROOT / ".devtoolkit" / "history.json"
        if history_file.exists():
            with open(history_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get("sessions", [])
    except Exception:
        pass
    return []


def sync_from_devtoolkit():
    """从DevToolkit同步会话"""
    sessions = load_devtoolkit_history()
    search = get_search()
    
    for session in sessions:
        search.index_session(
            session.get("id", "unknown"),
            session.get("messages", []),
            session.get("preview")
        )
    
    return len(sessions)


__all__ = [
    "Session",
    "SearchResult", 
    "SessionSearch",
    "index_session",
    "search_sessions",
    "get_session",
    "list_recent_sessions",
    "sync_from_devtoolkit",
]
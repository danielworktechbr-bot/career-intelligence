import sqlite3, threading, uuid, json, os
from datetime import datetime, timezone
def now(): return datetime.now(timezone.utc).isoformat()
def uid(): return str(uuid.uuid4())
class Store:
    """SQLite local (dev/test). Produção: PostgreSQL via database/migrations (Supabase-compatível)."""
    def __init__(self, path=None):
        self.path = path or os.getenv("DATABASE_PATH", ":memory:")
        self.lock = threading.Lock()
        self.db = sqlite3.connect(self.path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY,email TEXT UNIQUE NOT NULL,password_hash TEXT NOT NULL,created_at TEXT);
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,user_id TEXT NOT NULL,created_at TEXT);
        CREATE TABLE IF NOT EXISTS professional_profiles(user_id TEXT PRIMARY KEY,data TEXT NOT NULL,updated_at TEXT);
        CREATE TABLE IF NOT EXISTS resumes(id TEXT PRIMARY KEY,user_id TEXT NOT NULL,filename TEXT,version INTEGER,extracted_text TEXT,skills TEXT,created_at TEXT);
        CREATE TABLE IF NOT EXISTS job_listings(id TEXT PRIMARY KEY,user_id TEXT,source TEXT,external_id TEXT,title TEXT,company TEXT,location TEXT,work_mode TEXT,url TEXT,description TEXT,requirements TEXT,expires_at TEXT,created_at TEXT,UNIQUE(source,external_id));
        CREATE TABLE IF NOT EXISTS applications(id TEXT PRIMARY KEY,user_id TEXT NOT NULL,job_id TEXT,status TEXT,approved INTEGER DEFAULT 0,created_at TEXT);
        CREATE TABLE IF NOT EXISTS audit_logs(id TEXT PRIMARY KEY,user_id TEXT,action TEXT,detail TEXT,created_at TEXT);
        """); self.db.commit()
    def q(self, sql, args=()):
        with self.lock:
            cur=self.db.execute(sql,args); self.db.commit(); return cur
    def one(self, sql, args=()):
        with self.lock: return self.db.execute(sql,args).fetchone()
    def all(self, sql, args=()):
        with self.lock: return self.db.execute(sql,args).fetchall()
    def audit(self,user_id,action,detail=""):
        self.q("INSERT INTO audit_logs VALUES(?,?,?,?,?)",(uid(),user_id,action,detail,now()))

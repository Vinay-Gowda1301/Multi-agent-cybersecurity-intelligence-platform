from sqlalchemy import create_engine, text
from capstone2.settings import DATABASE_URL

_engine = create_engine(DATABASE_URL, pool_pre_ping=True)
_SQLITE = DATABASE_URL.startswith("sqlite")

def init_db():
    with _engine.begin() as c:
        c.execute(text("""CREATE TABLE IF NOT EXISTS assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            thread_id VARCHAR(200), user_id VARCHAR(200), question TEXT,
            report TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""" if _SQLITE else """CREATE TABLE IF NOT EXISTS assessments (
            id BIGSERIAL PRIMARY KEY,
            thread_id VARCHAR(200), user_id VARCHAR(200), question TEXT,
            report TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )"""))

def save_assessment(thread_id, user_id, question, report):
    init_db()
    with _engine.begin() as c:
        c.execute(text("INSERT INTO assessments (thread_id,user_id,question,report) VALUES (:t,:u,:q,:r)"),
                  {"t": thread_id, "u": user_id, "q": question, "r": report})

def list_assessments(user_id, limit=30):
    init_db()
    with _engine.begin() as c:
        rows = c.execute(text("SELECT id,thread_id,question,report,created_at FROM assessments WHERE user_id=:u ORDER BY id DESC LIMIT :n"),
                         {"u": user_id, "n": limit}).mappings().all()
    return [dict(x) for x in rows]

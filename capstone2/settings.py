from pathlib import Path
import os
from dotenv import load_dotenv
ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
load_dotenv(ROOT / ".env.capstone2")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
CHAT_MODEL = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
# Empty environment variables must not override the local SQLite fallback.
DATABASE_URL = os.getenv("DATABASE_URL") or f"sqlite:///{(ROOT / 'data' / 'capstone2_history.db').as_posix()}"
CHECKPOINT_PATH = ROOT / "data" / "capstone2_checkpoints.sqlite"
UPLOAD_DIR = ROOT / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

import os
BASE = os.path.dirname(os.path.abspath(__file__))
class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY") or os.urandom(32)
    # Vercel's project folder is read-only; /tmp is writable but temporary
    DATABASE = "/tmp/khidmat.db" if os.environ.get("VERCEL") else os.path.join(BASE, "instance", "khidmat.db")
    SESSION_COOKIE_SAMESITE = "Lax"

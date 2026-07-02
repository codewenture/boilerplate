#!/usr/bin/env python3
"""Interactive CLI — cross-platform alternative to the Makefile.

Run with: python cli.py
Works on Mac, Linux, and Windows with no extra dependencies.
"""

import os
import shutil
import subprocess
import sys

# Selected env file — set once at startup via _pick_env()
_env_file: str = ".env.local"


# ── Cross-platform key reading ────────────────────────────────────────────────

def _read_key_unix() -> str:
    import tty
    import termios
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        ch = sys.stdin.read(1)
        if ch == "\x1b":
            ch += sys.stdin.read(2)
        return ch
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)


def _read_key_windows() -> str:
    import msvcrt
    ch = msvcrt.getwch()
    if ch in ("\x00", "\xe0"):
        return {"H": "UP", "P": "DOWN"}.get(msvcrt.getwch(), "")
    if ch in ("\r", "\n"):
        return "ENTER"
    return "ESC" if ch == "\x1b" else ch


def _read_key() -> str:
    if sys.platform == "win32":
        return _read_key_windows()
    raw = _read_key_unix()
    if raw == "\x1b[A":
        return "UP"
    if raw == "\x1b[B":
        return "DOWN"
    if raw in ("\r", "\n"):
        return "ENTER"
    return "ESC" if raw in ("\x1b", "q") else raw


# ── Menu renderer ─────────────────────────────────────────────────────────────

def _clear():
    os.system("cls" if sys.platform == "win32" else "clear")


def select(title: str, options: list[str]) -> int:
    """Arrow-key menu. Returns selected index, or -1 on Esc/q."""
    idx = 0
    while True:
        _clear()
        print(f"\n  {title}\n")
        for i, opt in enumerate(options):
            marker = "  ▶" if i == idx else "   "
            print(f"{marker} {opt}")
        print()
        key = _read_key()
        if key == "UP":
            idx = (idx - 1) % len(options)
        elif key == "DOWN":
            idx = (idx + 1) % len(options)
        elif key == "ENTER":
            return idx
        elif key == "ESC":
            return -1


def _pause():
    input("\n  Press Enter to continue...")


def _prompt(question: str) -> str:
    return input(f"\n  {question}: ").strip()


# ── Env file selection ────────────────────────────────────────────────────────

def _pick_env() -> str:
    candidates = [".env.local", ".env.prod", ".env.test", ".env"]
    available = [f for f in candidates if os.path.exists(f)]

    if not available:
        _clear()
        print("\n  No .env file found. Run Setup first (cp .env.example .env.local).\n")
        sys.exit(1)

    if len(available) == 1:
        return available[0]

    choice = select("Select environment", available)
    return available[choice] if choice >= 0 else available[0]


# ── Command runners ───────────────────────────────────────────────────────────

def _run(cmd: str, env_extra: dict | None = None) -> None:
    env = os.environ.copy()
    env["ENV_FILE"] = _env_file
    if env_extra:
        env.update(env_extra)
    try:
        subprocess.run(cmd, shell=True, env=env)
    except KeyboardInterrupt:
        pass


def _setup() -> None:
    drivers = {0: "mysql", 1: "postgres", 2: "sqlite", 3: None}
    labels = ["MySQL", "PostgreSQL", "SQLite", "None (no database)"]
    choice = select("Select database driver", labels)
    if choice == -1:
        return
    driver = drivers[choice]
    _run("pip install -r requirements.txt")
    cmds = {
        "mysql":    'pip install "aiomysql>=0.2.0" "pymysql>=1.1.3"',
        "postgres": 'pip install "asyncpg>=0.29.0" "psycopg2-binary>=2.9.9"',
        "sqlite":   'pip install "aiosqlite>=0.20.0"',
    }
    if driver:
        _run(cmds[driver])
    if not os.path.exists(".env.local"):
        shutil.copy(".env.example", ".env.local")
        print("\n  .env.local created — fill in your values before running.")
    else:
        print("\n  .env.local already exists — skipping.")
    _pause()


def _db_menu() -> None:
    options = ["Run migrations", "Generate migration", "Rollback one step", "View history", "Back"]
    while True:
        choice = select("Database", options)
        if choice == 0:
            _run("alembic upgrade head")
        elif choice == 1:
            msg = _prompt("Migration description")
            if msg:
                _run(f'alembic revision --autogenerate -m "{msg}"')
        elif choice == 2:
            _run("alembic downgrade -1")
        elif choice == 3:
            _run("alembic history --verbose")
        else:
            break
        _pause()


def _docker_menu() -> None:
    options = ["Start dev", "Start production", "Stop", "Back"]
    while True:
        choice = select("Docker", options)
        if choice == 0:
            _run("docker compose -f deploy/docker-compose.dev.yml up --build")
        elif choice == 1:
            _run("docker compose -f deploy/docker-compose.yml up -d --build")
        elif choice == 2:
            _run("docker compose -f deploy/docker-compose.yml down")
        else:
            break


# ── Main menu ─────────────────────────────────────────────────────────────────

_MAIN = ["Setup", "Run dev server", "Database", "Docker", "Lint", "Generate Fernet key", "Change environment", "Exit"]


def main() -> None:
    global _env_file
    _env_file = _pick_env()

    while True:
        choice = select(f"Boilerplate CLI  [{_env_file}]", _MAIN)
        if choice == 0:
            _setup()
        elif choice == 1:
            _run("uvicorn main:app --reload --host 0.0.0.0 --port 8000 --reload-dir src --reload-dir core --reload-dir config --reload-dir db")
        elif choice == 2:
            _db_menu()
        elif choice == 3:
            _docker_menu()
        elif choice == 4:
            _run("ruff check .")
            _pause()
        elif choice == 5:
            _run('python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"')
            _pause()
        elif choice == 6:
            _env_file = _pick_env()
        else:
            _clear()
            print("\n  Goodbye!\n")
            break


if __name__ == "__main__":
    main()

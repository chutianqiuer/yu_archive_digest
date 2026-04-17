"""Default ignore patterns for archive-digest."""

from __future__ import annotations

DEFAULT_IGNORE_PATTERNS: list[str] = [
    # VCS
    ".git",
    ".svn",
    ".hg",
    # Python
    "__pycache__",
    ".tox",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    "*.pyc",
    "*.pyo",
    "*.egg-info",
    # JS / node
    "node_modules",
    ".next",
    ".nuxt",
    "coverage",
    ".nyc_output",
    "*.min.js",
    "*.min.css",
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    # Language build artifacts
    "target",
    "dist",
    "build",
    "venv",
    ".venv",
    "env",
    ".env",
    # Env files
    ".env.local",
    ".env.*.local",
    # Lock files
    "poetry.lock",
    "Pipfile.lock",
    # IDE
    ".idea",
    ".vscode",
    # OS
    ".DS_Store",
    "Thumbs.db",
    # Compiled / binary
    "*.so",
    "*.dylib",
    "*.class",
    "*.o",
    "*.a",
    # Logs
    "*.log",
]

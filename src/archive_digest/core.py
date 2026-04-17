from __future__ import annotations

import asyncio
import tarfile
import zipfile
from dataclasses import dataclass
from pathlib import Path

import pathspec
import tiktoken

from archive_digest.constants import DEFAULT_IGNORE_PATTERNS


@dataclass
class ArchiveFile:
    path: str          # relative path inside archive
    content: bytes     # raw file content
    size: int          # byte size


def _is_safe_path(path: str) -> bool:
    """Reject path traversal attempts."""
    return ".." not in Path(path).parts


async def extract_archive(archive_path: Path) -> list[ArchiveFile]:
    """Extract files from zip or tar.* archives asynchronously."""
    name = archive_path.name

    if name.endswith(".tar.gz") or name.endswith(".tgz"):
        mode = "r:gz"
    elif name.endswith(".tar.bz2"):
        mode = "r:bz2"
    elif name.endswith(".tar.xz"):
        mode = "r:xz"
    elif name.endswith(".tar"):
        mode = "r:"
    elif name.endswith(".zip"):
        mode = None
    else:
        raise ValueError(f"Unsupported archive format: {archive_path.suffix}")

    loop = asyncio.get_event_loop()
    if mode is None:
        return await loop.run_in_executor(None, _extract_zip, archive_path)
    else:
        return await loop.run_in_executor(None, _extract_tar, archive_path, mode)


def _extract_zip(path: Path) -> list[ArchiveFile]:
    files = []
    with zipfile.ZipFile(path, "r") as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            if not _is_safe_path(info.filename):
                raise ValueError(f"Unsafe path in archive: {info.filename}")
            content = zf.read(info.filename)
            files.append(ArchiveFile(path=info.filename, content=content, size=info.file_size))
    return files


def _extract_tar(path: Path, mode: str) -> list[ArchiveFile]:
    files = []
    with tarfile.open(path, mode) as tf:
        for member in tf.getmembers():
            if not member.isfile():
                continue
            if not _is_safe_path(member.name):
                raise ValueError(f"Unsafe path in archive: {member.name}")
            f = tf.extractfile(member)
            if f is None:
                continue
            content = f.read()
            files.append(ArchiveFile(path=member.name, content=content, size=member.size))
    return files


# ---- Filtering ----

def filter_files(
    files: list[ArchiveFile],
    gitignore_patterns: list[str],
    custom_patterns: list[str] | None = None,
) -> list[ArchiveFile]:
    """Filter files using default ignores + gitignore + custom patterns."""
    all_patterns = list(DEFAULT_IGNORE_PATTERNS)
    if gitignore_patterns:
        all_patterns.extend(gitignore_patterns)
    if custom_patterns:
        all_patterns.extend(custom_patterns)

    spec = pathspec.PathSpec.from_lines("gitignore", all_patterns)
    return [f for f in files if not spec.match_file(f.path)]


# ---- Digest generation ----

def _is_binary(content: bytes) -> bool:
    """Heuristic: null bytes or non-UTF-8 decodable = binary."""
    if b"\x00" in content[:8192]:
        return True
    try:
        content[:8192].decode("utf-8")
        return False
    except UnicodeDecodeError:
        return True


def _build_tree(paths: list[str]) -> str:
    """Build a tree-style directory listing."""
    tree_lines: list[str] = []
    parts_map: dict = {}

    for p in sorted(paths):
        parts = p.split("/")
        current = parts_map
        for part in parts[:-1]:
            if part not in current:
                current[part] = {}
            current = current[part]
        current[parts[-1]] = None  # type: ignore

    def _render(node: dict, prefix: str = "") -> None:
        items = sorted(node.keys())
        for i, key in enumerate(items):
            is_last = i == len(items) - 1
            connector = "└── " if is_last else "├── "
            child = node[key]
            if child is None:  # file
                tree_lines.append(f"{prefix}{connector}{key}")
            else:  # directory
                tree_lines.append(f"{prefix}{connector}{key}/")
                extension = "    " if is_last else "│   "
                _render(child, prefix + extension)

    _render(parts_map)
    return "\n".join(tree_lines)


def generate_digest(files: list[ArchiveFile]) -> str:
    """Generate gitingest-style text digest from filtered files."""
    paths = [f.path for f in files]
    tree = _build_tree(paths)

    total_size = sum(f.size for f in files)
    try:
        enc = tiktoken.get_encoding("cl100k_base")
        total_tokens = sum(
            len(enc.encode(f.content.decode("utf-8", errors="replace")))
            for f in files
        )
    except Exception:
        total_tokens = -1

    parts: list[str] = []
    parts.append("=" * 48)
    parts.append(f"Files: {len(files)} | Size: {total_size} bytes | Tokens: {total_tokens}")
    parts.append("=" * 48)
    parts.append("")
    parts.append("Directory Structure:")
    parts.append(tree)
    parts.append("")
    parts.append("=" * 48)

    for f in sorted(files, key=lambda x: x.path):
        parts.append("")
        parts.append("=" * 48)
        parts.append(f"/{f.path}")
        parts.append("=" * 48)
        if _is_binary(f.content):
            parts.append(f"[binary file, {f.size} bytes]")
        else:
            text = f.content.decode("utf-8", errors="replace")
            parts.append(text.rstrip("\n"))
        parts.append("")

    parts.append("=" * 48)
    return "\n".join(parts)

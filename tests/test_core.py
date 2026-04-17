import zipfile
import pytest
from pathlib import Path

from archive_digest.core import extract_archive, filter_files, ArchiveFile


# ---- Task 2: extract_archive tests ----

@pytest.mark.asyncio
async def test_extract_zip(sample_zip):
    files = await extract_archive(sample_zip)
    names = [f.path for f in files]
    assert "src/main.py" in names
    assert "src/utils.py" in names
    assert "README.md" in names


@pytest.mark.asyncio
async def test_extract_tar_gz(sample_tar_gz):
    files = await extract_archive(sample_tar_gz)
    names = [f.path for f in files]
    assert "src/main.py" in names


@pytest.mark.asyncio
async def test_extract_rejects_unsupported(tmp_path):
    bad = tmp_path / "file.rar"
    bad.write_bytes(b"not a real archive")
    with pytest.raises(ValueError, match="Unsupported"):
        await extract_archive(bad)


@pytest.mark.asyncio
async def test_extract_rejects_unsafe_path(tmp_path):
    zip_path = tmp_path / "evil.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("../../etc/passwd", "root:x:0:0")
    with pytest.raises(ValueError, match="[Uu]nsafe"):
        await extract_archive(zip_path)


# ---- Task 3: filter_files tests ----

def test_filter_removes_default_ignored():
    files = [
        ArchiveFile("src/main.py", b"code", 4),
        ArchiveFile("node_modules/pkg/index.js", b"mod", 3),
        ArchiveFile(".DS_Store", b"\x00", 1),
        ArchiveFile("__pycache__/main.pyc", b"\x00", 1),
    ]
    result = filter_files(files, gitignore_patterns=[])
    paths = [f.path for f in result]
    assert "src/main.py" in paths
    assert "node_modules/pkg/index.js" not in paths
    assert ".DS_Store" not in paths
    assert "__pycache__/main.pyc" not in paths


def test_filter_applies_gitignore_patterns():
    files = [
        ArchiveFile("src/main.py", b"code", 4),
        ArchiveFile("dist/bundle.js", b"min", 3),
        ArchiveFile("build/output.py", b"out", 3),
    ]
    result = filter_files(files, gitignore_patterns=["dist/", "build/"])
    paths = [f.path for f in result]
    assert "src/main.py" in paths
    assert "dist/bundle.js" not in paths
    assert "build/output.py" not in paths


def test_filter_applies_custom_patterns():
    files = [
        ArchiveFile("src/main.py", b"code", 4),
        ArchiveFile("docs/generated.md", b"auto", 4),
    ]
    result = filter_files(files, gitignore_patterns=[], custom_patterns=["docs/"])
    paths = [f.path for f in result]
    assert "src/main.py" in paths
    assert "docs/generated.md" not in paths


def test_filter_respects_negation():
    files = [
        ArchiveFile("README.md", b"# R", 2),
        ArchiveFile("vendor/keep.go", b"pkg", 3),
    ]
    result = filter_files(files, gitignore_patterns=["vendor/*", "!vendor/keep.go"])
    paths = [f.path for f in result]
    assert "vendor/keep.go" in paths


# ---- Task 4: generate_digest tests ----

def test_digest_contains_file_tree():
    from archive_digest.core import generate_digest
    files = [
        ArchiveFile("src/main.py", b"print('hi')\n", 13),
        ArchiveFile("README.md", b"# Proj\n", 7),
    ]
    result = generate_digest(files)
    assert "Directory Structure:" in result
    assert "src/" in result
    assert "main.py" in result
    assert "README.md" in result


def test_digest_contains_file_contents():
    from archive_digest.core import generate_digest
    files = [ArchiveFile("hello.py", b"x = 1\n", 6)]
    result = generate_digest(files)
    assert "hello.py" in result
    assert "x = 1" in result


def test_digest_contains_summary():
    from archive_digest.core import generate_digest
    files = [
        ArchiveFile("a.py", b"aaa", 3),
        ArchiveFile("b.py", b"bbb", 3),
    ]
    result = generate_digest(files)
    assert "Files: 2" in result
    assert "6 bytes" in result


def test_digest_skips_binary_content():
    from archive_digest.core import generate_digest
    files = [ArchiveFile("img.png", b"\x89PNG\r\n\x1a\n", 8)]
    result = generate_digest(files)
    assert "[binary file" in result

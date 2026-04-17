from __future__ import annotations

import io
import tarfile
import zipfile
from pathlib import Path

import pytest


@pytest.fixture
def sample_zip(tmp_path: Path) -> Path:
    """Return a zip archive with a mix of normal and ignorable files."""
    path = tmp_path / "sample.zip"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("src/main.py", "print('hello')\n")
        zf.writestr("src/utils.py", "def helper():\n    pass\n")
        zf.writestr("README.md", "# Sample\n")
        zf.writestr("node_modules/pkg/index.js", "module.exports = 1;\n")
        zf.writestr(".gitignore", "*.pyc\n")
        zf.writestr(".DS_Store", "\x00")
        zf.writestr("__pycache__/main.cpython-310.pyc", "\x00")
    return path


@pytest.fixture
def sample_tar_gz(tmp_path: Path) -> Path:
    """Return a .tar.gz archive with a mix of normal and ignorable files."""
    path = tmp_path / "sample.tar.gz"
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for name, data in [
            ("src/main.py", b"print('hello')\n"),
            ("README.md", b"# Sample\n"),
            (".gitignore", b"*.pyc\n"),
            ("__pycache__/main.cpy", b"\x00"),
        ]:
            info = tarfile.TarInfo(name=name)
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))
    path.write_bytes(buf.getvalue())
    return path

"""Tests for archive_digest.constants."""

from archive_digest.constants import DEFAULT_IGNORE_PATTERNS


class TestDefaultIgnorePatterns:
    def test_is_non_empty_list(self):
        assert isinstance(DEFAULT_IGNORE_PATTERNS, list)
        assert len(DEFAULT_IGNORE_PATTERNS) > 0

    def test_contains_build_artifacts(self):
        for name in ("node_modules", "__pycache__", ".git"):
            assert name in DEFAULT_IGNORE_PATTERNS, f"Missing: {name}"

    def test_contains_os_artifacts(self):
        assert ".DS_Store" in DEFAULT_IGNORE_PATTERNS
        assert "*.pyc" in DEFAULT_IGNORE_PATTERNS

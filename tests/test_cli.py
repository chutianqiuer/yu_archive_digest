from click.testing import CliRunner
from archive_digest.cli import cli


def test_cli_digests_zip(sample_zip, tmp_path):
    out = tmp_path / "output.txt"
    runner = CliRunner()
    result = runner.invoke(cli, ["digest", str(sample_zip), "-o", str(out)])
    assert result.exit_code == 0, result.output
    assert out.exists()
    content = out.read_text()
    assert "src/main.py" in content
    assert "print('hello')" in content


def test_cli_rejects_missing_file():
    runner = CliRunner()
    result = runner.invoke(cli, ["digest", "/nonexistent/file.zip"])
    assert result.exit_code != 0


def test_cli_supports_custom_ignore(tmp_path, sample_zip):
    out = tmp_path / "output.txt"
    runner = CliRunner()
    result = runner.invoke(cli, [
        "digest", str(sample_zip),
        "--ignore", "README.md",
        "-o", str(out),
    ])
    assert result.exit_code == 0, result.output
    content = out.read_text()
    assert "README.md" not in content


def test_cli_stdout_output(sample_zip):
    runner = CliRunner()
    result = runner.invoke(cli, ["digest", str(sample_zip), "-o", "-"])
    assert result.exit_code == 0
    assert "src/main.py" in result.output

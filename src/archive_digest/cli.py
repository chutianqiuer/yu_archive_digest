from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import click

from archive_digest.core import extract_archive, filter_files, generate_digest


@click.group()
def cli():
    """archive-digest: Turn code archives into LLM-friendly text."""


@cli.command()
@click.argument("archive", type=click.Path(exists=True, path_type=Path))
@click.option("-o", "--output", default="digest.txt", help="Output file path (use '-' for stdout)")
@click.option("-i", "--ignore", multiple=True, help="Additional ignore patterns (gitwildmatch)")
@click.option("--gitignore", type=click.Path(exists=True, path_type=Path), help="Path to .gitignore file")
def digest(archive: Path, output: str, ignore: tuple[str, ...], gitignore: Path | None) -> None:
    """Digest a code archive into a single text file (gitingest style)."""
    gitignore_patterns: list[str] = []
    if gitignore:
        gitignore_patterns = [
            line.strip()
            for line in gitignore.read_text().splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]

    try:
        files = asyncio.run(extract_archive(archive))
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        raise SystemExit(1)

    custom = list(ignore) if ignore else None
    filtered = filter_files(files, gitignore_patterns=gitignore_patterns, custom_patterns=custom)
    dg = generate_digest(filtered)

    if output == "-":
        click.echo(dg)
    else:
        Path(output).write_text(dg)
        click.echo(f"✓ Digest written to {output} ({len(filtered)} files)")


@cli.command()
@click.option("--host", default="0.0.0.0", help="Bind host")
@click.option("--port", default=8000, type=int, help="Bind port")
def serve(host: str, port: int) -> None:
    """Start the FastAPI web server."""
    import uvicorn
    click.echo(f"🚀 archive-digest server on http://{host}:{port}")
    uvicorn.run("archive_digest.server:app", host=host, port=port, reload=False)

#!/usr/bin/env python3
"""Repository checks run by CI (standard library only).

1. Every local link in an HTML page (href, src, poster, data) points at a file that exists,
   with the exact case (the live web server is case-sensitive).
2. Every Python file compiles.
3. Every .jar is a valid archive with a plugin.yml.

Run: python3 tests/check_repo.py   (exit code 1 lists every problem)
"""
import os
import py_compile
import re
import sys
import tempfile
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", "node_modules", ".venv"}

LINK_ATTRS = {"href", "src", "poster", "data"}


def files():
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            yield Path(dirpath) / name


def exists_exact(path: Path) -> bool:
    """True if path exists with exactly this case, each part checked against its folder."""
    try:
        rel = path.resolve().relative_to(ROOT)
    except ValueError:
        return False
    here = ROOT
    for part in rel.parts:
        if not here.is_dir() or part not in os.listdir(here):
            return False
        here = here / part
    return True


class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name in LINK_ATTRS and value:
                self.links.append((tag, value.strip()))
            elif name == "srcset" and value:
                self.links.extend((tag, part.strip().split(" ")[0]) for part in value.split(","))


def check_html(page: Path, problems: list):
    parser = Links()
    parser.feed(page.read_text(encoding="utf-8", errors="replace"))
    for tag, link in parser.links:
        parts = urlsplit(link)
        if parts.scheme or parts.netloc or not parts.path or link.startswith(("#", "{{", "${")):
            continue  # external, mailto:, tel:, data:, javascript:, in-page anchors, templates
        target = unquote(parts.path)
        base = ROOT if target.startswith("/") else page.parent
        path = base / target.lstrip("/")
        if target.endswith("/") or path.is_dir():
            path = path / "index.html"
        if not exists_exact(path):
            problems.append(f"{page.relative_to(ROOT)}: <{tag}> link '{link}' points at a missing file")


def check_python(source: Path, problems: list):
    with tempfile.TemporaryDirectory() as tmp:
        try:
            py_compile.compile(str(source), cfile=os.path.join(tmp, "out.pyc"), doraise=True)
        except py_compile.PyCompileError as exc:
            problems.append(f"{source.relative_to(ROOT)}: does not compile: {exc.msg.strip()}")


def check_jar(jar: Path, problems: list):
    try:
        with zipfile.ZipFile(jar) as archive:
            if archive.testzip() is not None:
                problems.append(f"{jar.relative_to(ROOT)}: corrupt entry")
            elif "plugin.yml" not in archive.namelist():
                problems.append(f"{jar.relative_to(ROOT)}: no plugin.yml")
    except zipfile.BadZipFile:
        problems.append(f"{jar.relative_to(ROOT)}: not a valid jar")



def main() -> int:
    problems = []
    for path in files():
        suffix = path.suffix.lower()
        if suffix in (".html", ".htm"):
            check_html(path, problems)
        elif suffix == ".py":
            check_python(path, problems)
        elif suffix == ".jar":
            check_jar(path, problems)
    for problem in problems:
        print(problem)
    print(f"{len(problems)} problem(s)" if problems else "all checks passed")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

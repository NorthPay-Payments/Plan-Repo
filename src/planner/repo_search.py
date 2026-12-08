"""Read-only repository search tool. The Planner can look, never touch."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

MAX_FILE_BYTES = 200_000
# defs and classes at any depth; assignments at module or class level (indent <= 4), which is
# where in-memory stores and route tables live (Target_Repo: `payments = {}` on the handler).
_DEF = re.compile(r"^\s*(async\s+def|def|class)\s+\w|^ {0,4}[A-Za-z_]\w*\s*(:[^=]*)?=[^=]")
TEXT_SUFFIXES = {".py", ".md", ".txt", ".toml", ".cfg", ".ini", ".json", ".yaml", ".yml", ".sql"}


class RepoAccessError(Exception):
    pass


@dataclass(frozen=True)
class Hit:
    path: str
    line: int
    text: str


class RepoSearch:
    def __init__(self, root: str | Path, read_paths: list[str]):
        self.root = Path(root).resolve()
        if not self.root.is_dir():
            raise RepoAccessError(f"repository not found: {root}")
        self.read_paths = [p.rstrip("/") for p in read_paths]

    def _allowed(self, rel: str) -> bool:
        return any(rel == p or rel.startswith(p + "/") for p in self.read_paths)

    def _resolve(self, rel: str) -> Path:
        path = (self.root / rel).resolve()
        if not path.is_relative_to(self.root):
            raise RepoAccessError(f"path escapes repository: {rel}")
        if not self._allowed(path.relative_to(self.root).as_posix()):
            raise RepoAccessError(f"path not in read_paths: {rel}")
        return path

    def files(self) -> list[str]:
        out = []
        for p in sorted(self.root.rglob("*")):
            if p.is_symlink() or not p.is_file() or p.suffix not in TEXT_SUFFIXES:
                continue
            rel = p.relative_to(self.root).as_posix()
            if self._allowed(rel) and "/." not in "/" + rel:
                out.append(rel)
        return out

    def read(self, rel: str, max_bytes: int = MAX_FILE_BYTES) -> str:
        path = self._resolve(rel)
        if path.is_symlink() or not path.is_file():
            raise RepoAccessError(f"not a regular file: {rel}")
        return path.read_bytes()[:max_bytes].decode("utf-8", errors="replace")

    def search(self, terms: list[str], max_hits: int = 25) -> list[Hit]:
        terms = [t for t in terms if t.strip()]
        if not terms:
            return []
        pat = re.compile("|".join(re.escape(t) for t in terms), re.I)
        hits: list[Hit] = []
        for rel in self.files():
            for n, line in enumerate(self.read(rel).splitlines(), 1):
                if pat.search(line):
                    hits.append(Hit(rel, n, line.strip()[:200]))
                    if len(hits) >= max_hits:
                        return hits
        return hits

    def outline(self, max_lines_per_file: int = 40) -> list[str]:
        """Every function, class and module-level name in the readable Python files, by line.

        Search hits alone let the model guess the layout: on Target_Repo (one app.py) gemini
        planned files like app/api.py and alembic migrations because it never saw how the code
        was organised. The outline is small and shows the real structure.
        """
        out = []
        for rel in self.files():
            if not rel.endswith(".py"):
                continue
            defs = [f"{rel}:{n}: {line.strip()[:120]}"
                    for n, line in enumerate(self.read(rel).splitlines(), 1)
                    if _DEF.match(line)]
            out += defs[:max_lines_per_file]
        return out

    def context_block(self, terms: list[str], max_chars: int = 9000) -> tuple[str, list[str]]:
        """Return (prompt-ready context, list of files referenced)."""
        lines = [f"Files: {', '.join(self.files())}"]
        outline = self.outline()
        if outline:
            lines += ["Code outline (every def, class and module-level name):", *outline]
        hits = self.search(terms)
        if hits:
            lines.append("Lines matching the ticket's search terms:")
        for h in hits:
            lines.append(f"{h.path}:{h.line}: {h.text}")
        text = "\n".join(lines)
        files = sorted({h.path for h in hits} | {o.split(":", 1)[0] for o in outline})
        return text[:max_chars], files

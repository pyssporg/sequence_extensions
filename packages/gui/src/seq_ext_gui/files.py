"""Project-root-confined browsing of flow modules and text artifacts."""

from __future__ import annotations

import stat
from pathlib import Path

from .contracts import FileContent, FileEntry, TreeResponse

TREE_SUFFIXES = {".py", ".json", ".jsonl", ".md", ".csv"}
MAX_FILE_BYTES = 1024 * 1024
SKIP_DIRS = {"__pycache__", ".git", ".venv", ".seq_ext_gui"}


class ProjectFiles:
    """All paths are resolved and confined to a single project root."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root).expanduser().resolve()

    def set_root(self, root: Path) -> None:
        self.root = Path(root).expanduser().resolve()

    def confine(self, path: str | Path | None, *, must_exist: bool = False) -> Path:
        raw = Path(path) if path not in (None, "") else Path()
        candidate = raw if raw.is_absolute() else self.root / raw
        try:
            resolved = candidate.resolve()
        except OSError as exc:
            raise ValueError(f"cannot resolve path {path!r}: {exc}") from exc
        if resolved != self.root and not resolved.is_relative_to(self.root):
            raise ValueError(f"path is outside the project root: {path!r}")
        if must_exist and not resolved.exists():
            raise ValueError(f"path does not exist: {path!r}")
        return resolved

    def relative(self, path: Path) -> str:
        rel = path.relative_to(self.root)
        return "" if rel == Path(".") else rel.as_posix()

    def tree(self, path: str | Path | None = "") -> TreeResponse:
        directory = self.confine(path, must_exist=True)
        if not directory.is_dir():
            raise ValueError(f"not a directory: {path!r}")

        dirs: list[FileEntry] = []
        files: list[FileEntry] = []
        for child in directory.iterdir():
            name = child.name
            if name.startswith("."):
                continue
            if child.is_dir():
                if name in SKIP_DIRS:
                    continue
                try:
                    if not child.resolve().is_relative_to(self.root):
                        continue
                    stat = child.stat()
                except OSError:
                    continue
                dirs.append(
                    FileEntry(
                        path=self.relative(child),
                        name=name,
                        kind="dir",
                        mtime=stat.st_mtime,
                    )
                )
                continue
            if child.suffix.lower() not in TREE_SUFFIXES:
                continue
            try:
                if not child.resolve().is_relative_to(self.root):
                    continue
                stat = child.stat()
            except OSError:
                continue
            files.append(
                FileEntry(
                    path=self.relative(child),
                    name=name,
                    kind="file",
                    size=stat.st_size,
                    mtime=stat.st_mtime,
                )
            )

        dirs.sort(key=lambda entry: (entry.name.lower(), entry.name))
        files.sort(key=lambda entry: (entry.name.lower(), entry.name))
        return TreeResponse(
            root=str(self.root),
            path=self.relative(directory),
            entries=dirs + files,
        )

    def read(self, path: str | Path) -> FileContent:
        target = self.confine(path, must_exist=True)
        if target.suffix.lower() not in TREE_SUFFIXES:
            supported = ", ".join(sorted(TREE_SUFFIXES))
            raise ValueError(f"unsupported text file {path!r}; supported extensions: {supported}")
        try:
            metadata = target.stat()
        except OSError as exc:
            raise ValueError(f"cannot read file {path!r}: {exc}") from exc
        if not stat.S_ISREG(metadata.st_mode):
            raise ValueError(f"not a regular file: {path!r}")
        if metadata.st_size > MAX_FILE_BYTES:
            raise ValueError(f"file exceeds {MAX_FILE_BYTES} byte limit: {path!r}")
        try:
            with target.open("rb") as handle:
                data = handle.read(MAX_FILE_BYTES + 1)
        except OSError as exc:
            raise ValueError(f"cannot read file {path!r}: {exc}") from exc
        if len(data) > MAX_FILE_BYTES:
            raise ValueError(f"file exceeds {MAX_FILE_BYTES} byte limit: {path!r}")
        if b"\x00" in data:
            raise ValueError(f"binary file is not readable: {path!r}")
        try:
            content = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(f"file is not valid UTF-8: {path!r}") from exc
        return FileContent(path=self.relative(target), content=content)

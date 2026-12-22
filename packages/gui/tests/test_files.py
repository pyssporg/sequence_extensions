"""Tests for project-root-confined file access."""

from __future__ import annotations

from pathlib import Path

import pytest

from seq_ext_gui.files import ProjectFiles


@pytest.fixture
def root(tmp_path: Path) -> Path:
    project = tmp_path / "project"
    project.mkdir()
    (project / "flow.py").write_text("x = 1\n", encoding="utf-8")
    (project / "plan.json").write_text('{"schema": "flow-plan/3"}\n', encoding="utf-8")
    (project / "README.md").write_text("# Example\n", encoding="utf-8")
    (project / "measurements.csv").write_text("time,value\n0,1\n", encoding="utf-8")
    (project / "run.jsonl").write_text('{"record": "run_end"}\n', encoding="utf-8")
    (project / "legacy.toml").write_text("value = 1\n", encoding="utf-8")
    return project


@pytest.fixture
def files(root: Path) -> ProjectFiles:
    return ProjectFiles(root)


def test_tree_filters_and_sorts(files: ProjectFiles, root: Path) -> None:
    for name in ("a_dir", "B_dir", ".hidden_dir", "__pycache__", ".git", ".venv", "runs"):
        (root / name).mkdir()
    (root / "runs" / "previous.jsonl").write_text("{}\n", encoding="utf-8")
    (root / ".seq_ext_gui").mkdir()
    (root / "z.py").write_text("z = 1\n", encoding="utf-8")
    (root / "A.py").write_text("a = 1\n", encoding="utf-8")
    (root / "notes.txt").write_text("ignored\n", encoding="utf-8")
    (root / ".hidden.py").write_text("hidden = 1\n", encoding="utf-8")

    tree = files.tree("")

    assert tree.root == str(root.resolve())
    assert tree.path == ""
    entries = [(entry.kind, entry.name) for entry in tree.entries]
    assert entries == [
        ("dir", "a_dir"),
        ("dir", "B_dir"),
        ("dir", "runs"),
        ("file", "A.py"),
        ("file", "flow.py"),
        ("file", "measurements.csv"),
        ("file", "plan.json"),
        ("file", "README.md"),
        ("file", "run.jsonl"),
        ("file", "z.py"),
    ]
    assert all(not entry.path.startswith("/") for entry in tree.entries)


def test_tree_rejects_traversal(files: ProjectFiles) -> None:
    with pytest.raises(ValueError):
        files.tree("..")
    with pytest.raises(ValueError):
        files.tree("../sibling")


def test_absolute_paths_confined_to_root(files: ProjectFiles, root: Path, tmp_path: Path) -> None:
    (tmp_path / "outside.txt").write_text("secret\n", encoding="utf-8")
    with pytest.raises(ValueError):
        files.read(tmp_path / "outside.txt")
    with pytest.raises(ValueError):
        files.read("../outside.txt")
    assert files.confine("flow.py") == root.resolve() / "flow.py"


def test_symlink_escape_rejected(files: ProjectFiles, root: Path, tmp_path: Path) -> None:
    outside = tmp_path / "outside.py"
    outside.write_text("secret = 1\n", encoding="utf-8")
    (root / "link.py").symlink_to(outside)
    with pytest.raises(ValueError):
        files.read("link.py")


def test_read_rejects_non_text_and_directories(files: ProjectFiles, root: Path) -> None:
    (root / "notes.txt").write_text("ignored\n", encoding="utf-8")
    with pytest.raises(ValueError):
        files.read("notes.txt")
    with pytest.raises(ValueError):
        files.read("legacy.toml")
    with pytest.raises(ValueError):
        files.read("missing.py")
    with pytest.raises(ValueError):
        files.read(".")


def test_json_plan_is_readable_and_writes_are_gone(files: ProjectFiles) -> None:
    assert files.read("plan.json").content == '{"schema": "flow-plan/3"}\n'
    assert files.read("plan.json").path == "plan.json"
    assert not hasattr(files, "write")


def test_text_artifacts_are_readable(files: ProjectFiles) -> None:
    assert files.read("README.md").content == "# Example\n"
    assert files.read("measurements.csv").content == "time,value\n0,1\n"
    assert files.read("run.jsonl").content == '{"record": "run_end"}\n'


@pytest.mark.parametrize("data", [b"\xff\xfe\x00", b"text\x00binary"])
def test_read_rejects_binary(files: ProjectFiles, root: Path, data: bytes) -> None:
    (root / "binary.csv").write_bytes(data)

    with pytest.raises(ValueError, match="binary|UTF-8"):
        files.read("binary.csv")


def test_read_rejects_oversized_files(
    files: ProjectFiles, root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("seq_ext_gui.files.MAX_FILE_BYTES", 8)
    (root / "large.md").write_text("123456789", encoding="utf-8")

    with pytest.raises(ValueError, match="8 byte limit"):
        files.read("large.md")

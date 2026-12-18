"""Import boundaries and public facade shape enforced by AST inspection."""

import ast
import importlib.util
from pathlib import Path

FUTURES = "sequence_extensions.futures"
INTERNAL = f"{FUTURES}._internal"


def _workspace_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "packages" / "futures" / "src").is_dir():
            return parent
    raise AssertionError("workspace root not found")


def _futures_source() -> Path:
    return _workspace_root() / "packages" / "futures" / "src" / "sequence_extensions" / "futures"


def _module_name(path: Path, source_root: Path) -> str:
    parts = list(path.relative_to(source_root).with_suffix("").parts)
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def _resolved_imports(path: Path, source_root: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    package = _module_name(path, source_root)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                parts = package.split(".")
                parts = parts[: len(parts) - (node.level - 1)]
                base = ".".join(parts)
                if node.module:
                    base = f"{base}.{node.module}" if base else node.module
            else:
                base = node.module or ""
            if base:
                yield base
            for alias in node.names:
                if alias.name != "*":
                    yield f"{base}.{alias.name}" if base else alias.name


def _absolute_imports(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            base = node.module or ""
            if base:
                yield base
            for alias in node.names:
                if alias.name != "*":
                    yield f"{base}.{alias.name}" if base else alias.name


def _is_public_futures_module(name: str) -> bool:
    if name == FUTURES:
        return True
    if not name.startswith(f"{FUTURES}."):
        return False
    return not (name == INTERNAL or name.startswith(f"{INTERNAL}."))


def test_internal_modules_import_no_public_futures_module():
    root = _futures_source()
    source_root = root.parent
    offenders = []
    for path in sorted((root / "_internal").glob("*.py")):
        for name in _resolved_imports(path, source_root):
            if _is_public_futures_module(name):
                offenders.append(f"{path.name}: {name}")
    assert offenders == []


def test_public_surface_import_directions_hold():
    root = _futures_source()
    source_root = root.parent
    future_imports = set(_resolved_imports(root / "recursive_future.py", source_root))
    graph_imports = set(_resolved_imports(root / "recursive_graph.py", source_root))
    assert not any(
        name == f"{FUTURES}.recursive_graph" or name.startswith(f"{FUTURES}.recursive_graph.")
        for name in future_imports
    )
    assert not any(
        name == f"{FUTURES}.recursive_pool" or name.startswith(f"{FUTURES}.recursive_pool.")
        for name in future_imports
    )
    assert not any(
        name == f"{FUTURES}.recursive_pool" or name.startswith(f"{FUTURES}.recursive_pool.")
        for name in graph_imports
    )


def test_workspace_consumers_do_not_import_futures_internal():
    packages = _workspace_root() / "packages"
    futures_package = packages / "futures"
    offenders = []
    for path in sorted(packages.rglob("*.py")):
        if futures_package in path.parents:
            continue
        for name in _absolute_imports(path):
            if name == INTERNAL or name.startswith(f"{INTERNAL}."):
                offenders.append(f"{path.relative_to(packages)}: {name}")
    assert offenders == []


def test_facade_exposes_no_legacy_mechanics_or_shape_modules():
    import sequence_extensions.futures as futures

    assert "mechanics" not in futures.__all__
    assert "shape" not in futures.__all__
    assert not hasattr(futures, "mechanics")
    assert not hasattr(futures, "shape")
    for package in (FUTURES, "sequence_extensions"):
        for legacy in ("mechanics", "shape"):
            spec = importlib.util.find_spec(f"{package}.{legacy}")
            assert spec is None, f"{package}.{legacy} should not exist"

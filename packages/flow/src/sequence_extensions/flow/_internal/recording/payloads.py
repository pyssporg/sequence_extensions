"""Per-attempt payload sidecars written beside the run log."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path

from .records import Records
from .serialize import Serialize


class Payloads:
    """Deterministic, collision-safe sidecar files for ``save_payloads``."""

    @staticmethod
    def directory(log_path: Path) -> Path:
        path = Path(log_path)
        return path.parent / f"{path.stem}.payloads"

    @staticmethod
    def required(record: dict) -> bool:
        if record.get("record") != "node" or record.get("status") == "skipped":
            return False
        policy = record.get("policy")
        return isinstance(policy, dict) and policy.get("save_payloads") is True

    @staticmethod
    def identity(record: dict) -> dict:
        return {
            "path": list(record.get("path") or []),
            "node": record.get("node"),
            "instance": record.get("instance"),
            "attempt": record.get("attempt"),
            "parent_attempt": record.get("parent_attempt"),
        }

    @staticmethod
    def filename(record: dict) -> str:
        identity = Payloads.identity(record)
        canonical = json.dumps(
            identity, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str
        )
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:12]
        path_parts = identity["path"] or [identity["node"]]
        readable = [Records.safe_name(str(part)) for part in path_parts]
        readable.append(f"i{identity['instance']}")
        readable.append(f"a{identity['attempt']}")
        parent = identity["parent_attempt"]
        readable.append("r" if parent is None else f"p{parent}")
        return f"{'-'.join(readable)}-{digest}.json"

    @staticmethod
    def document(record: dict, *, deterministic: bool) -> dict:
        payload = {
            "args": record.get("args", []),
            "kwargs": record.get("kwargs", {}),
        }
        if record.get("status") == "ok":
            payload["result"] = record.get("result")
        elif "error" in record:
            payload["error"] = record["error"]
        if deterministic:
            payload = Serialize.sort_nested(payload)
        return payload

    @staticmethod
    def write(log_path: Path, record: dict, *, deterministic: bool = False) -> dict:
        directory = Payloads.directory(log_path)
        directory.mkdir(parents=True, exist_ok=True)
        target = directory / Payloads.filename(record)
        payload = Payloads.document(record, deterministic=deterministic)
        data = Serialize.json_bytes(payload)
        digest = hashlib.sha256(data).hexdigest()
        fd, temp_name = tempfile.mkstemp(
            dir=str(directory), prefix=f".{target.name}.", suffix=".tmp"
        )
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
            os.replace(temp_name, target)
        except BaseException:
            try:
                os.unlink(temp_name)
            except OSError:
                pass
            raise
        relative = target.relative_to(Path(log_path).parent).as_posix()
        return {"path": relative, "sha256": digest}

    @staticmethod
    def clear(log_path: Path) -> None:
        shutil.rmtree(Payloads.directory(log_path), ignore_errors=True)

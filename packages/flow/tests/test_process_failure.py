"""Process failure transport: worker death, unpicklable errors, child kill."""

from __future__ import annotations

import multiprocessing
import os
import pickle
import time
from pathlib import Path

import pytest

from packages.flow.tests._support import construct_node
from sequence_extensions.flow import FlowExecutor, RunLog, node


def _read_log(log_dir):
    return RunLog.records(next(Path(log_dir).glob("*.jsonl")))


@node(retries=0)
def _kills_worker(x):
    os._exit(1)


class _UnpicklableError(Exception):
    def __reduce__(self):
        raise TypeError("cannot pickle _UnpicklableError")


@node(retries=0)
def _raises_unpicklable(x):
    raise _UnpicklableError(f"bad {x}")


@node(retries=0, timeout=0.1)
def _slow_then_mark(x, marker):
    time.sleep(0.35)
    Path(marker).write_text("body ran")
    return x


@node
def _crash_root():
    return _kills_worker(1)


@node
def _unpicklable_root():
    return _raises_unpicklable(1)


@node
def _slow_root(marker):
    return _slow_then_mark(1, marker)


def test_worker_crash_fails_run_and_log_is_complete(tmp_path):
    with FlowExecutor(process_workers=1, log=tmp_path) as flow:
        with pytest.raises((ChildProcessError, OSError, RuntimeError, pickle.PicklingError)):
            flow.run(construct_node(flow, _crash_root))
    recs = _read_log(tmp_path)
    assert recs[-1]["record"] == "run_end" and recs[-1]["status"] == "error"
    assert any(r.get("node") == "_kills_worker" for r in recs if r["record"] == "node")


def test_unpicklable_exception_fails_run_and_returns(tmp_path):
    with FlowExecutor(process_workers=1, log=tmp_path) as flow:
        with pytest.raises((ChildProcessError, OSError, RuntimeError, pickle.PicklingError)):
            flow.run(construct_node(flow, _unpicklable_root))
    recs = _read_log(tmp_path)
    assert recs[-1]["record"] == "run_end" and recs[-1]["status"] == "error"


def test_process_timeout_kills_child_and_parent_records_timeout(tmp_path):
    marker = tmp_path / "late-body"
    before = {p.pid for p in multiprocessing.active_children()}
    with FlowExecutor(process_workers=1, log=tmp_path) as flow:
        with pytest.raises(TimeoutError):
            flow.run(construct_node(flow, _slow_root, str(marker)))
    assert not ({p.pid for p in multiprocessing.active_children()} - before)
    time.sleep(0.4)
    assert not marker.exists()
    records = _read_log(tmp_path)
    timed = next(r for r in records if r.get("node") == "_slow_then_mark")
    assert timed["status"] == "timeout" and timed["attempt"] == 1
    assert timed["error"]["type"] == "TimeoutError"
    assert timed["policy"]["timeout"] == 0.1
    assert records[-1]["record"] == "run_end"

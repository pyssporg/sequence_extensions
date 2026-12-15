"""The runnable examples are part of the test suite.

Every runnable example under ``packages/futures/examples/`` is executed here and
checked against the behaviour the usage documentation promises.  An example
with a ``main()`` runs in-process; a CLI example would run as a subprocess.  If
an example drifts from the library, these tests fail before the documentation
can rot.
"""

from __future__ import annotations

from packages.futures.examples import graph_futures


def test_graph_futures_example(capsys):
    result = graph_futures.main()
    out = capsys.readouterr().out

    assert result == {
        "diamond": 50,
        "chained": 20,
        "plain_future": 20,
        "error": "ZeroDivisionError",
        "timeout": "TimeoutError",
    }
    assert "diamond:  50" in out
    assert "chained:  20" in out
    assert "plain:    20" in out
    assert "node error: ZeroDivisionError" in out
    assert "timeout:    TimeoutError" in out

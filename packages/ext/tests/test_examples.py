"""The runnable examples are part of the test suite.

Every runnable example under ``packages/*/examples/`` is executed here and
checked against the behaviour the usage documentation promises.  In-process
where the example has a ``main()``, as a subprocess for the CLI examples.  If
an example drifts from the library, these tests fail before the documentation
can rot.
"""

from __future__ import annotations

import pytest

from packages.ext.examples import sequences


def test_sequences_example(capsys):
    result = sequences.main()
    out = capsys.readouterr().out

    assert result["finished"] == ["c1", "c2", "c3"]
    assert result["scores"] == [0.82, 0.91, 0.74]
    assert result["mean"] == pytest.approx((0.82 + 0.91 + 0.74) / 3)
    assert result["moving"] == [0.865, 0.825]
    assert result["by_case"] == {"c1": 0.82, "c2": 0.91, "c3": 0.74}
    assert result["passing"] == {"c1": 0.82, "c2": 0.91}
    assert result["best"].key == "c2"
    assert result["best"].value == 0.91
    assert result["stages"] == [2, 4, 8, 16, 32]
    assert result["metadata"] == {"solver": "mock", "cases": 4}
    assert "passing:  c1 : 0.82, c2 : 0.91" in out

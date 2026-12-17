"""Small ``gen_ext`` examples: one function per minimal operation."""

from __future__ import annotations

from sequence_extensions import gen_ext


def doubling_stages(start: int, limit: int) -> list[int]:
    """Yield doubled values from ``start`` while the next value stays below ``limit``."""
    walk = gen_ext.iterate(
        start,
        lambda value: value * 2,
        continue_when=lambda value: value < limit,
    )
    return gen_ext.to_list(walk)

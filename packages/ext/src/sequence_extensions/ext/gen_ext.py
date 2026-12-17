"""Generator utilities for sequence_extensions."""

from collections.abc import Callable, Iterable, Iterator
from typing import TypeVar

T = TypeVar("T")


class gen_ext:
    """Static helper functions for working with generators and iterables."""

    @staticmethod
    def to_list(generator: Iterable[T]) -> list[T]:
        """Convert an iterable into a plain list.

        Args:
            generator: Any iterable (generator, list, tuple, ...).

        Returns:
            A plain ``list`` containing all items from the iterable.
        """
        return list(generator)

    @staticmethod
    def iterate(
        item: T,
        next_func: Callable[[T], T],
        continue_when: Callable[[T], bool] | None = None,
    ) -> Iterator[T]:
        """Iteratively walk a chain of items, yielding each next item.

        Starting from ``item``, repeatedly applies ``next_func`` to obtain the
        next item and yields it. The walk continues while ``continue_when``
        returns True for the next item, or forever if ``continue_when`` is
        None.

        Args:
            item: The starting item (not yielded itself).
            next_func: Function mapping the current item to the next item.
            continue_when: Continue predicate on the *next* item: return True
                to continue, False to stop. Default None means never stop —
                callers must always pass a continue_when, or bound the walk
                with itertools.islice/takewhile.

        Returns:
            An iterator over the yielded items.
        """
        while True:
            try:
                item = next_func(item)
            except StopIteration:
                return
            if continue_when is not None and not continue_when(item):
                return
            yield item

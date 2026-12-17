"""Batch helpers over plain futures: cancel what is pending, drain the rest."""

import concurrent.futures


class Fanout:
    """Batch cancellation and draining over plain futures."""

    @staticmethod
    def cancel_pending(futures) -> int:
        """Cancel every not-done future and return how many were cancelled.

        A future that settles while the cancel is attempted (the cancellation
        race) is skipped without raising.
        """
        cancelled = 0
        for future in futures:
            if future.done():
                continue
            try:
                if future.cancel():
                    cancelled += 1
            except concurrent.futures.InvalidStateError:
                pass
        return cancelled

    @staticmethod
    def wait_all_ignoring_errors(futures) -> None:
        """Wait for every future, swallowing the failures already recorded.

        An exception or cancellation is dropped here on purpose: the caller holds
        the outcome somewhere else (a run log, a verdict) and only needs every
        future settled before it returns.
        """
        for future in futures:
            try:
                future.result()
            except Exception:
                pass

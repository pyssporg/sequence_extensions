"""Transient ownership claims for steps reached by pool evaluations."""

import threading
import weakref


class ClaimWaiter:
    """One registered wait for a step claim to be released."""

    __slots__ = ("step", "_callback", "_active")

    def __init__(self, step, callback):
        self.step = step
        self._callback = callback
        self._active = True

    def cancel(self) -> None:
        StepClaims._cancel_waiter(self)


class StepClaims:
    """Process-wide claims held by pool evaluations; direct runs never claim."""

    _lock = threading.Lock()
    _owners = weakref.WeakKeyDictionary()
    _waiters = weakref.WeakKeyDictionary()

    @classmethod
    def claim(cls, step, owner) -> bool:
        with cls._lock:
            current = cls._owners.get(step)
            if current is None:
                cls._owners[step] = owner
                return True
            return current is owner

    @classmethod
    def claim_or_wait(cls, step, owner, on_release):
        """Atomically claim ``step`` or register a release callback.

        Returns ``(True, None)`` when the claim was acquired, otherwise
        ``(False, waiter)``.  Check-and-register happens under the same lock as
        release, so a release cannot slip between the check and the wait.
        """
        with cls._lock:
            current = cls._owners.get(step)
            if current is None:
                cls._owners[step] = owner
                return True, None
            if current is owner:
                return True, None
            waiter = ClaimWaiter(step, on_release)
            cls._waiters.setdefault(step, []).append(waiter)
            return False, waiter

    @classmethod
    def release(cls, step, owner):
        """Release ``step`` and return waiters' callbacks to run outside the lock."""
        callbacks = []
        with cls._lock:
            if cls._owners.get(step) is owner:
                cls._owners.pop(step, None)
                waiters = cls._waiters.pop(step, None)
                if waiters:
                    for waiter in waiters:
                        if waiter._active:
                            waiter._active = False
                            callbacks.append(waiter._callback)
        return tuple(callbacks)

    @classmethod
    def _cancel_waiter(cls, waiter) -> None:
        with cls._lock:
            if not waiter._active:
                return
            waiter._active = False
            waiters = cls._waiters.get(waiter.step)
            if waiters is not None:
                try:
                    waiters.remove(waiter)
                except ValueError:
                    pass
                if not waiters:
                    cls._waiters.pop(waiter.step, None)

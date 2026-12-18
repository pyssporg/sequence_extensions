"""Transient ownership claims for steps reached by pool evaluations."""

import threading
import weakref


class StepClaims:
    """Process-wide claims held by pool evaluations; direct runs never claim."""

    _lock = threading.Lock()
    _owners = weakref.WeakKeyDictionary()

    @classmethod
    def claim(cls, step, owner) -> bool:
        with cls._lock:
            current = cls._owners.get(step)
            if current is None:
                cls._owners[step] = owner
                return True
            return current is owner

    @classmethod
    def release(cls, step, owner) -> None:
        with cls._lock:
            if cls._owners.get(step) is owner:
                cls._owners.pop(step, None)

    @classmethod
    def owner(cls, step):
        with cls._lock:
            return cls._owners.get(step)

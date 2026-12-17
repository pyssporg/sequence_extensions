"""Turn a raised ``Exception`` into a returned value: ``ErrorValue`` and the wrapper."""

import functools
from dataclasses import dataclass


@dataclass(frozen=True)
class ErrorValue:
    """A raised ``Exception`` converted to a plain, picklable value."""

    type: str
    message: str

    @staticmethod
    def wrap(fn, *, on_error=None):
        """Return a wrapper that turns a raised ``Exception`` into a returned value.

        A ``BaseException`` that is not an ``Exception`` (``SystemExit``,
        ``KeyboardInterrupt``) still propagates, matching the library's
        normalisation rule.  With ``on_error`` the value is ``on_error(exc)``;
        otherwise it is a small frozen, picklable :class:`ErrorValue`.  The
        wrapper keeps ``fn``'s visible name and metadata.
        """
        if not callable(fn):
            raise TypeError(f"fn must be callable, got {type(fn).__name__}")
        if on_error is not None and not callable(on_error):
            raise TypeError(f"on_error must be callable, got {type(on_error).__name__}")

        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            try:
                return fn(*args, **kwargs)
            except Exception as exc:
                if on_error is not None:
                    return on_error(exc)
                return ErrorValue(type=type(exc).__name__, message=str(exc))

        return wrapper

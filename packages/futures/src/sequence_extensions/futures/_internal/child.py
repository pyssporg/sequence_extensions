"""Child-process side of the process attempt engine: spawn context, IPC, stop."""

import concurrent.futures
import multiprocessing
import pickle
from multiprocessing.reduction import ForkingPickler

from .core import FutureBase
from .outcome import normalise_exception

SPAWN = multiprocessing.get_context("spawn")
TERMINATE_GRACE = 0.2
REAP_GRACE = 0.5


class ChildProcess:
    """Child-side process entry point, messaging, and termination."""

    @staticmethod
    def portable_exception(exc):
        exc = normalise_exception(exc)
        try:
            pickle.dumps(exc)
        except Exception:
            return pickle.PicklingError(
                f"{type(exc).__qualname__} was raised in the child but cannot cross a "
                f"process boundary: {exc!r}"
            )
        return exc

    @staticmethod
    def send(conn, message) -> None:
        try:
            conn.send(message)
        except Exception:
            pass

    @staticmethod
    def child_entry(conn, payload) -> None:
        # Startup deserialisation failures stay on the child-exit error path.
        fn, args, kwargs = ForkingPickler.loads(payload)
        try:
            value = fn(*args, **kwargs)
            if isinstance(value, (FutureBase, concurrent.futures.Future)):
                raise TypeError(
                    "a step body run in process mode must return a picklable value, not a future"
                )
        except BaseException as exc:
            ChildProcess.send(conn, ("error", ChildProcess.portable_exception(exc)))
            return
        try:
            conn.send(("ok", value))
        except Exception:
            ChildProcess.send(
                conn,
                (
                    "error",
                    pickle.PicklingError(
                        f"the result ({type(value).__qualname__}) cannot cross a "
                        f"process boundary"
                    ),
                ),
            )

    @staticmethod
    def terminate(proc) -> None:
        try:
            proc.terminate()
        except (ProcessLookupError, OSError):
            pass
        proc.join(TERMINATE_GRACE)
        if proc.is_alive():
            try:
                proc.kill()
            except (ProcessLookupError, OSError):
                pass
            proc.join()

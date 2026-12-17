"""Child-process side of the process attempt engine: spawn context, IPC, stop."""

import multiprocessing
import pickle

from .settlement import Settlement

# A fresh interpreter per child: portable, and safe in a process that also runs
# threads, unlike the fork default on Linux.
SPAWN = multiprocessing.get_context("spawn")

# Seconds a child gets to exit after SIGTERM before it gets SIGKILL, and to
# finish interpreter shutdown after it has sent its message.
TERMINATE_GRACE = 0.2
REAP_GRACE = 0.5


class ChildProcess:
    """Child-side process entry point, messaging, and termination."""

    @staticmethod
    def portable_exception(exc):
        """Return an ordinary, picklable exception for the trip home.

        The graph settlement rule turns a ``BaseException`` into an ordinary one,
        because a ``SystemExit`` from a child would end the caller. An exception
        that still cannot be pickled is replaced by one that names it, so the
        caller learns the type and message instead of getting a transport error.
        """
        exc = Settlement.normalise_exception(exc)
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
        """Send one message; a parent that is gone is not an error worth raising."""
        try:
            conn.send(message)
        except Exception:
            pass

    @staticmethod
    def child_entry(conn, fn, args, kwargs) -> None:
        """Child-process entry point: run ``fn`` and send exactly one message."""
        try:
            value = fn(*args, **kwargs)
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
        """Stop ``proc``: SIGTERM, a short grace period, then SIGKILL."""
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

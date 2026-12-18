"""Flow-local exception normalisation for its own catches and records."""


def normalise_exception(exc) -> Exception:
    if isinstance(exc, Exception):
        return exc
    return RuntimeError(f"{type(exc).__qualname__}: {exc}")

"""Node argument rules: reserved names, positional layout, dependency discovery."""

# Keyword names a function argument may not use: the constructor's reserved
# policy options and every lifecycle hook.
RESERVED_KWARGS = frozenset(
    {
        "process",
        "policy",
        "timeout",
        "retries",
        "retry_delay",
        "on_attempt",
        "on_start",
        "on_end",
        "on_error",
        "guard",
    }
)


class Arguments:
    """Argument layout, reserved-name rejection, and dependency discovery."""

    @staticmethod
    def reject_reserved(kwargs) -> None:
        """Raise ``TypeError`` when ``kwargs`` uses a reserved attempt keyword."""
        reserved = RESERVED_KWARGS.intersection(kwargs)
        if reserved:
            names = ", ".join(sorted(reserved))
            raise TypeError(f"argument name(s) reserved for attempt options: {names}")

    @staticmethod
    def build_arguments(positional, kwargs) -> dict:
        """Lay arguments out for storage: positional values under integer keys first."""
        return {**{i: arg for i, arg in enumerate(positional)}, **kwargs}

    @staticmethod
    def dependencies_of(arguments, predicate) -> list:
        """Return the values in ``arguments`` that ``predicate`` calls dependencies."""
        return [value for value in arguments.values() if predicate(value)]

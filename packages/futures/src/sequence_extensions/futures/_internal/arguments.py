"""Node argument rules: reserved names, positional layout, dependency discovery."""

import inspect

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

    @staticmethod
    def merge_named(function, arguments, named) -> dict:
        """Merge named overrides into ``arguments`` using ``function``'s signature.

        A name that matches an existing positional slot replaces that slot;
        otherwise an existing keyword slot is replaced, or a keyword is added.
        Positional-only, positional-or-keyword, keyword-only, ``**kwargs``, and
        uninspectable callables are handled; an unknown name on a function
        without ``**kwargs`` raises ``TypeError`` naming the parameter.  A
        positional slot and same-named keyword are never left duplicated.
        """
        merged = dict(arguments)
        if not named:
            return merged

        try:
            signature = inspect.signature(function)
        except (TypeError, ValueError):
            # An uninspectable callable cannot tell us its parameter names;
            # treat named overrides as keywords and let the call decide.
            for name, value in named.items():
                merged[name] = value
            return merged

        positional_index = {}
        kinds = {}
        has_var_kwargs = False
        position = 0
        for parameter in signature.parameters.values():
            kinds[parameter.name] = parameter.kind
            if parameter.kind in (
                inspect.Parameter.POSITIONAL_ONLY,
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
            ):
                positional_index[parameter.name] = position
                position += 1
            elif parameter.kind is inspect.Parameter.VAR_KEYWORD:
                has_var_kwargs = True

        for name, value in named.items():
            kind = kinds.get(name)
            if kind is None:
                if not has_var_kwargs:
                    function_name = getattr(function, "__name__", None)
                    owner = (
                        f"function {function_name!r}" if function_name else "the function"
                    )
                    raise TypeError(f"{owner} does not accept parameter {name!r}")
                merged[name] = value
                continue
            if kind is inspect.Parameter.POSITIONAL_ONLY:
                index = positional_index[name]
                int_keys = [key for key in merged if isinstance(key, int)]
                next_slot = max(int_keys) + 1 if int_keys else 0
                if index in merged or index == next_slot:
                    merged[index] = value
                else:
                    raise TypeError(
                        f"positional-only parameter {name!r} cannot be overridden by "
                        "name without an existing positional slot"
                    )
                merged.pop(name, None)
            elif kind is inspect.Parameter.POSITIONAL_OR_KEYWORD:
                index = positional_index[name]
                if index in merged:
                    merged[index] = value
                    merged.pop(name, None)
                else:
                    merged[name] = value
            elif kind is inspect.Parameter.KEYWORD_ONLY:
                merged[name] = value
            elif kind is inspect.Parameter.VAR_KEYWORD:
                merged[name] = value
            else:  # VAR_POSITIONAL: only usable as a keyword if **kwargs exists
                if not has_var_kwargs:
                    raise TypeError(f"function does not accept parameter {name!r} as keyword")
                merged[name] = value
        return merged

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
    def _parameter_layout(function):
        """Return ``(kinds, positional_index, has_var_kwargs)`` or ``None``.

        ``None`` means the callable's signature cannot be inspected.
        """
        try:
            signature = inspect.signature(function)
        except (TypeError, ValueError):
            return None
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
        return kinds, positional_index, has_var_kwargs

    @staticmethod
    def describe_parameters(function) -> tuple:
        """Return parameter descriptors for callable ``function``."""
        try:
            signature = inspect.signature(function)
        except (TypeError, ValueError):
            return ()
        out = []
        position = 0
        for parameter in signature.parameters.values():
            annotation = parameter.annotation
            type_name = (
                getattr(annotation, "__name__", str(annotation))
                if annotation is not inspect.Parameter.empty
                else ""
            )
            positional = parameter.kind in (
                inspect.Parameter.POSITIONAL_ONLY,
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
            )
            has_default = parameter.default is not inspect.Parameter.empty
            out.append(
                {
                    "name": parameter.name,
                    "kind": parameter.kind.name.lower(),
                    "type": type_name,
                    "has_default": has_default,
                    "default": parameter.default if has_default else None,
                    "required": not has_default,
                    "positional_index": position if positional else None,
                }
            )
            if positional:
                position += 1
        return tuple(out)

    @staticmethod
    def bound_parameters(function, arguments) -> dict:
        """Map supplied argument slots to parameter names for ``function``."""
        layout = Arguments._parameter_layout(function)
        if layout is None:
            return {key: value for key, value in arguments.items() if not isinstance(key, int)}
        kinds, positional_index, has_var_kwargs = layout
        positional_names = sorted(positional_index, key=positional_index.get)
        bound = {}
        for key, value in arguments.items():
            if isinstance(key, int):
                if 0 <= key < len(positional_names):
                    bound[positional_names[key]] = value
            elif key in kinds or has_var_kwargs:
                bound[key] = value
        return bound

    @staticmethod
    def _unknown_parameter_error(function, name) -> TypeError:
        function_name = getattr(function, "__name__", None)
        owner = f"function {function_name!r}" if function_name else "the function"
        return TypeError(f"{owner} does not accept parameter {name!r}")

    @staticmethod
    def _restore_keyword(arguments, default_arguments, name) -> dict:
        if name in default_arguments:
            arguments[name] = default_arguments[name]
        else:
            arguments.pop(name, None)
        return arguments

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

        layout = Arguments._parameter_layout(function)
        if layout is None:
            # An uninspectable callable cannot tell us its parameter names;
            # treat named overrides as keywords and let the call decide.
            for name, value in named.items():
                merged[name] = value
            return merged
        kinds, positional_index, has_var_kwargs = layout

        for name, value in named.items():
            kind = kinds.get(name)
            if kind is None:
                if not has_var_kwargs:
                    raise Arguments._unknown_parameter_error(function, name)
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

    @staticmethod
    def reset_named(function, arguments, default_arguments, name) -> dict:
        """Restore one named parameter in ``arguments`` to its baseline layout.

        An explicitly supplied input returns to its construction-time value in
        its original positional or keyword slot.  A function-default variable
        loses the override keyword so the Python default applies again.  An
        unknown name without ``**kwargs`` raises ``TypeError`` matching
        :meth:`merge_named`; a positional-only parameter with no active slot is
        a no-op for reset.
        """
        reset = dict(arguments)
        layout = Arguments._parameter_layout(function)
        if layout is None:
            return Arguments._restore_keyword(reset, default_arguments, name)
        kinds, positional_index, has_var_kwargs = layout
        kind = kinds.get(name)
        if kind is None:
            if not has_var_kwargs:
                raise Arguments._unknown_parameter_error(function, name)
            return Arguments._restore_keyword(reset, default_arguments, name)
        if kind is inspect.Parameter.POSITIONAL_ONLY:
            index = positional_index[name]
            if index in default_arguments:
                reset[index] = default_arguments[index]
                reset.pop(name, None)
            elif name in default_arguments:
                reset[name] = default_arguments[name]
                reset.pop(index, None)
            else:
                reset.pop(index, None)
                reset.pop(name, None)
            return reset
        if kind is inspect.Parameter.POSITIONAL_OR_KEYWORD:
            index = positional_index[name]
            if index in default_arguments:
                reset[index] = default_arguments[index]
                reset.pop(name, None)
            elif name in default_arguments:
                reset[name] = default_arguments[name]
                reset.pop(index, None)
            else:
                reset.pop(index, None)
                reset.pop(name, None)
            return reset
        if kind in (inspect.Parameter.KEYWORD_ONLY, inspect.Parameter.VAR_KEYWORD):
            return Arguments._restore_keyword(reset, default_arguments, name)
        if not has_var_kwargs:
            raise TypeError(f"function does not accept parameter {name!r} as keyword")
        return Arguments._restore_keyword(reset, default_arguments, name)

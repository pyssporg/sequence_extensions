"""Public error types for the futures package."""


class CycleError(ValueError):
    """A dependency graph is cyclic and can never finish."""


class UnavailableInputError(RuntimeError):
    """A direct step run received a future input that is not a settled value."""


class BusyStepError(RuntimeError):
    """A pool evaluation reached a step already owned by another evaluation."""

    def __init__(self, step):
        name = getattr(step, "name", type(step).__name__)
        super().__init__(f"step {name!r} is already being evaluated by another evaluation")
        self.step = step

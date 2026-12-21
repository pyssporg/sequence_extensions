"""Process-boundary result envelope shared by flow execution paths."""

from __future__ import annotations

import concurrent.futures
from dataclasses import dataclass


@dataclass
class ResolvedOutcome:
    """One occurrence's resolved outcome derived from its future result."""

    status: str
    value: object = None
    error: BaseException | None = None
    origin: object | None = None

    def result(self):
        if self.status == "ok":
            return self.value
        if self.status == "error":
            raise self.error
        raise concurrent.futures.CancelledError()


@dataclass
class ChildResult:
    value: object
    records: list
    draft: dict

    def __reduce__(self):
        return (ChildResult, (self.value, self.records, self.draft))

    @staticmethod
    def unwrap(value):
        while isinstance(value, ChildResult):
            value = value.value
        return value


class ChildFailure(Exception):
    def __init__(self, error, records, draft):
        super().__init__(str(error))
        self.error = error
        self.records = records
        self.draft = draft

    def __reduce__(self):
        return (ChildFailure, (self.error, self.records, self.draft))

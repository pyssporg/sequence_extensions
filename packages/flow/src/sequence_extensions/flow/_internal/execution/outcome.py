"""Process-boundary result envelope shared by flow execution paths."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class PartialResult:
    value: object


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

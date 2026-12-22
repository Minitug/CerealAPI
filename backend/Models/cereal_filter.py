from dataclasses import dataclass
from decimal import Decimal
from enum import Enum


class FilterOperator(Enum):
    EQ = "="
    NE = "!="
    GT = ">"
    GTE = ">="
    LT = "<"
    LTE = "<="


class SortDirection(Enum):
    ASC = "ASC"
    DESC = "DESC"


@dataclass(frozen=True)
class CerealFilter:
    field: str
    operator: FilterOperator
    value: str | int | Decimal


@dataclass(frozen=True)
class CerealSort:
    field: str = "cereal_id"
    direction: SortDirection = SortDirection.ASC

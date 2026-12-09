from unittest.mock import MagicMock, patch

import pytest

from backend.Models.cereal_filter import (
    CerealFilter,
    CerealSort,
    FilterOperator,
    SortDirection
)
from backend.Repositories.cereal_repository import CerealRepository


@pytest.fixture
def repository():
    return CerealRepository()


@pytest.fixture
def cursor():
    with patch(
        "backend.Repositories.cereal_repository.get_connection"
    ) as mock_connection:
        connection = mock_connection.return_value
        cursor = MagicMock()

        connection.cursor.return_value = cursor
        cursor.__iter__.return_value = iter([])

        yield cursor


def test_get_all_without_filters(repository, cursor):
    repository.get_all()

    cursor.execute.assert_called_once_with(
        "SELECT * FROM dbo.Cereals ORDER BY CerealID ASC",
        []
    )


def test_get_all_with_single_filter(repository, cursor):
    filters = [
        CerealFilter("fat", FilterOperator.EQ, 0)
    ]

    repository.get_all(filters)

    cursor.execute.assert_called_once_with(
        "SELECT * FROM dbo.Cereals "
        "WHERE Fat = ? "
        "ORDER BY CerealID ASC",
        [0]
    )


def test_get_all_with_multiple_filters(repository, cursor):
    filters = [
        CerealFilter("fat", FilterOperator.EQ, 0),
        CerealFilter("calories", FilterOperator.LTE, 100)
    ]

    repository.get_all(filters)

    cursor.execute.assert_called_once_with(
        "SELECT * FROM dbo.Cereals "
        "WHERE Fat = ? AND Calories <= ? "
        "ORDER BY CerealID ASC",
        [0, 100]
    )

def test_get_all_with_sorting(repository, cursor):
    sorting = CerealSort("rating", SortDirection.DESC)

    repository.get_all(sorting=sorting)

    cursor.execute.assert_called_once_with(
        "SELECT * FROM dbo.Cereals "
        "ORDER BY Rating DESC, CerealID ASC",
        []
    )

@pytest.mark.parametrize(
    "operator, expected_sql",
    [
        (FilterOperator.EQ, "="),
        (FilterOperator.NE, "!="),
        (FilterOperator.GT, ">"),
        (FilterOperator.GTE, ">="),
        (FilterOperator.LT, "<"),
        (FilterOperator.LTE, "<=")
    ]
)
def test_get_all_comparison_operators(
    repository, cursor, operator, expected_sql
):
    filters = [
        CerealFilter("calories", operator, 100)
    ]

    repository.get_all(filters)

    cursor.execute.assert_called_once_with(
        f"SELECT * FROM dbo.Cereals "
        f"WHERE Calories {expected_sql} ? "
        f"ORDER BY CerealID ASC",
        [100]
    )

def test_get_all_parameterises_malicious_input(repository, cursor):
    malicious_value = "' OR 1=1 --"

    filters = [
        CerealFilter("name", FilterOperator.EQ, malicious_value)
    ]

    repository.get_all(filters)

    cursor.execute.assert_called_once_with(
        "SELECT * FROM dbo.Cereals "
        "WHERE Name = ? "
        "ORDER BY CerealID ASC",
        [malicious_value]
    )
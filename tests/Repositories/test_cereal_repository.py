from unittest.mock import MagicMock, patch

import pytest

from backend.Models.cereal_filter import (
    CerealFilter,
    CerealSort,
    FilterOperator,
    SortDirection
)
from backend.Repositories.cereal_repository import CerealRepository


EXPECTED_SELECT = (
    "SELECT c.*, "
    "m.Name AS ManufacturerName, "
    "ct.Name AS CerealTypeName "
    "FROM dbo.Cereals AS c "
    "INNER JOIN dbo.Manufacturers AS m "
    "ON c.ManufacturerID = m.ManufacturerID "
    "INNER JOIN dbo.CerealTypes AS ct "
    "ON c.CerealTypeID = ct.CerealTypeID"
)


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

    assert_query(
        cursor,
        EXPECTED_SELECT + " ORDER BY c.CerealID ASC",
        []
    )


def test_get_all_with_single_filter(repository, cursor):
    filters = [
        CerealFilter("fat", FilterOperator.EQ, 0)
    ]

    repository.get_all(filters)

    assert_query(
        cursor,
        EXPECTED_SELECT +
        " WHERE c.Fat = ?"
        " ORDER BY c.CerealID ASC",
        [0]
    )


def test_get_all_with_multiple_filters(repository, cursor):
    filters = [
        CerealFilter("fat", FilterOperator.EQ, 0),
        CerealFilter("calories", FilterOperator.LTE, 100)
    ]

    repository.get_all(filters)

    assert_query(
        cursor,
        EXPECTED_SELECT +
        " WHERE c.Fat = ? AND c.Calories <= ?"
        " ORDER BY c.CerealID ASC",
        [0, 100]
    )

def test_get_all_with_sorting(repository, cursor):
    sorting = CerealSort("rating", SortDirection.DESC)

    repository.get_all(sorting=sorting)

    assert_query(
        cursor,
        EXPECTED_SELECT +
        " ORDER BY c.Rating DESC, c.CerealID ASC",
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

    assert_query(
        cursor,
        EXPECTED_SELECT +
        f" WHERE c.Calories {expected_sql} ?"
        " ORDER BY c.CerealID ASC",
        [100]
    )


def test_get_all_parameterises_malicious_input(repository, cursor):
    malicious_value = "' OR 1=1 --"

    filters = [
        CerealFilter("name", FilterOperator.EQ, malicious_value)
    ]

    repository.get_all(filters)

    assert_query(
        cursor,
        EXPECTED_SELECT +
        " WHERE c.Name = ?"
        " ORDER BY c.CerealID ASC",
        [malicious_value]
    )


def assert_query(cursor, expected_sql, expected_parameters):
    cursor.execute.assert_called_once()

    query, parameters = cursor.execute.call_args.args

    assert " ".join(query.split()) == " ".join(expected_sql.split())
    assert parameters == expected_parameters


@pytest.mark.parametrize(
    "field, value, column",
    [
        ("manufacturer_name", "Nabisco", "m.Name"),
        ("cereal_type_name", "Cold", "ct.Name")
    ]
)
def test_get_all_filter_by_lookup_name(
    repository, cursor, field, value, column
):
    filters = [
        CerealFilter(field, FilterOperator.EQ, value)
    ]

    repository.get_all(filters)

    assert_query(
        cursor,
        EXPECTED_SELECT +
        f" WHERE {column} = ?"
        " ORDER BY c.CerealID ASC",
        [value]
    )


@pytest.mark.parametrize(
    "field, column",
    [
        ("manufacturer_name", "m.Name"),
        ("cereal_type_name", "ct.Name")
    ]
)
def test_get_all_sort_by_lookup_name(
    repository, cursor, field, column
):
    sorting = CerealSort(field, SortDirection.DESC)

    repository.get_all(sorting=sorting)

    assert_query(
        cursor,
        EXPECTED_SELECT +
        f" ORDER BY {column} DESC, c.CerealID ASC",
        []
    )


def test_get_image_filename(repository, cursor):
    cursor.fetchone.return_value = MagicMock(
        ImageFilename="100% Bran.jpg"
    )

    result = repository.get_image_filename(1)

    assert result == "100% Bran.jpg"

    assert_query(
        cursor,
        "SELECT ImageFilename FROM dbo.Cereals WHERE CerealID = ?",
        (1,)
    )


def test_get_image_filename_without_image(repository, cursor):
    cursor.fetchone.return_value = MagicMock(
        ImageFilename=None
    )

    result = repository.get_image_filename(1)

    assert result is None


def test_get_image_filename_unknown_cereal(repository, cursor):
    cursor.fetchone.return_value = None

    result = repository.get_image_filename(999999)

    assert result is None


def test_update_image_filenames(repository):
    images = {
        "100% Bran": "100% Bran.jpg",
        "Cheerios": "Cheerios.jpg"
    }

    with patch(
        "backend.Repositories.cereal_repository.get_connection"
    ) as mock_connection:
        connection = mock_connection.return_value
        cursor = connection.cursor.return_value
        cursor.rowcount = 1

        result = repository.update_image_filenames(images)

        assert result == 2
        assert cursor.execute.call_count == 2

        for executed_call, (name, filename) in zip(
            cursor.execute.call_args_list,
            images.items()
        ):
            query, parameters = executed_call.args

            assert " ".join(query.split()) == (
                "UPDATE dbo.Cereals "
                "SET ImageFilename = ? "
                "WHERE Name = ?"
            )

            assert parameters == (filename, name)

        connection.commit.assert_called_once()
        connection.rollback.assert_not_called()


def test_update_image_filenames_rollback(repository):
    images = {
        "100% Bran": "100% Bran.jpg",
        "Cheerios": "Cheerios.jpg"
    }

    with patch(
        "backend.Repositories.cereal_repository.get_connection"
    ) as mock_connection:
        connection = mock_connection.return_value
        cursor = connection.cursor.return_value
        cursor.rowcount = 1

        cursor.execute.side_effect = [
            None,
            RuntimeError("Database error")
        ]

        with pytest.raises(RuntimeError, match="Database error"):
            repository.update_image_filenames(images)

        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()
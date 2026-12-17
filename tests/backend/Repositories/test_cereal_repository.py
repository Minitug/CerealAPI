from unittest.mock import MagicMock, patch
from unittest.mock import call
from backend.Models.cereal import Cereal
from types import SimpleNamespace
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


def test_get_manufacturer_ids(repository, cursor):
    cursor.__iter__.return_value = iter([
        MagicMock(Code="K", ManufacturerID=1),
        MagicMock(Code="G", ManufacturerID=2)
    ])

    result = repository.get_manufacturer_ids()

    assert result == {"K": 1, "G": 2}

    cursor.execute.assert_called_once()
    sql = cursor.execute.call_args.args[0]

    assert " ".join(sql.split()) == (
        "SELECT Code, ManufacturerID "
        "FROM dbo.Manufacturers"
    )


def test_get_manufacturer_ids_empty(repository, cursor):
    result = repository.get_manufacturer_ids()

    assert result == {}


def test_get_cereal_type_ids(repository, cursor):
    cursor.__iter__.return_value = iter([
        MagicMock(Code="C", CerealTypeID=1),
        MagicMock(Code="H", CerealTypeID=2)
    ])

    result = repository.get_cereal_type_ids()

    assert result == {"C": 1, "H": 2}

    cursor.execute.assert_called_once()
    sql = cursor.execute.call_args.args[0]

    assert " ".join(sql.split()) == (
        "SELECT Code, CerealTypeID "
        "FROM dbo.CerealTypes"
    )


def test_get_cereal_type_ids_empty(repository, cursor):
    result = repository.get_cereal_type_ids()

    assert result == {}


@pytest.mark.parametrize("rowcount, expected_calls", [
    (1, 1),
    (0, 2)
])
def test_upsert_cereals(
    repository, cereal_data, rowcount, expected_calls
):
    cereal = Cereal(**cereal_data)

    with patch(
        "backend.Repositories.cereal_repository.get_connection"
    ) as mock_connection:
        connection = mock_connection.return_value
        cursor = connection.cursor.return_value
        cursor.rowcount = rowcount

        repository.upsert_cereals([cereal])

        assert cursor.execute.call_count == expected_calls

        update_sql, update_params = cursor.execute.call_args_list[0].args

        assert "UPDATE dbo.Cereals" in update_sql

        assert update_params == (
            cereal.cereal_type_id,
            cereal.calories,
            cereal.protein,
            cereal.fat,
            cereal.sodium,
            cereal.fiber,
            cereal.carbohydrates,
            cereal.sugars,
            cereal.potassium,
            cereal.vitamins,
            cereal.shelf,
            cereal.weight,
            cereal.cups,
            cereal.rating,
            cereal.manufacturer_id,
            cereal.name
        )

        if rowcount == 0:
            insert_sql, insert_params = (
                cursor.execute.call_args_list[1].args
            )

            assert "INSERT INTO dbo.Cereals" in insert_sql

            assert insert_params == (
                cereal.manufacturer_id,
                cereal.cereal_type_id,
                cereal.name,
                *update_params[1:-2]
            )

        connection.commit.assert_called_once()
        connection.rollback.assert_not_called()
        connection.close.assert_called_once()


def test_upsert_cereals_rollback(repository, cereal_data):
    cereal = Cereal(**cereal_data)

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
            repository.upsert_cereals([cereal, cereal])

        assert cursor.execute.call_count == 2

        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()
        connection.close.assert_called_once()


def test_upsert_cereals_empty(repository):
    with patch(
        "backend.Repositories.cereal_repository.get_connection"
    ) as mock_connection:
        connection = mock_connection.return_value
        cursor = connection.cursor.return_value

        repository.upsert_cereals([])

        cursor.execute.assert_not_called()
        connection.commit.assert_called_once()
        connection.rollback.assert_not_called()


@pytest.fixture
def cereal_row(cereal_data):
    return SimpleNamespace(
        CerealID=1,
        ManufacturerID=cereal_data["manufacturer_id"],
        CerealTypeID=cereal_data["cereal_type_id"],
        Name=cereal_data["name"],
        Calories=cereal_data["calories"],
        Protein=cereal_data["protein"],
        Fat=cereal_data["fat"],
        Sodium=cereal_data["sodium"],
        Fiber=cereal_data["fiber"],
        Carbohydrates=cereal_data["carbohydrates"],
        Sugars=cereal_data["sugars"],
        Potassium=cereal_data["potassium"],
        Vitamins=cereal_data["vitamins"],
        Shelf=cereal_data["shelf"],
        Weight=cereal_data["weight"],
        Cups=cereal_data["cups"],
        Rating=cereal_data["rating"],
        ManufacturerName="Nabisco",
        CerealTypeName="Cold"
    )


def test_get_by_id(repository, cursor, cereal_row, cereal_data):
    cursor.fetchone.return_value = cereal_row

    result = repository.get_by_id(1)

    assert result == Cereal(
        **cereal_data,
        cereal_id=1,
        manufacturer_name="Nabisco",
        cereal_type_name="Cold"
    )

    assert_query(
        cursor,
        EXPECTED_SELECT + " WHERE c.CerealID = ?",
        (1,)
    )


def test_get_by_id_not_found(repository, cursor):
    cursor.fetchone.return_value = None

    result = repository.get_by_id(999999)

    assert result is None

    assert_query(
        cursor,
        EXPECTED_SELECT + " WHERE c.CerealID = ?",
        (999999,)
    )


def test_create(repository, cereal_data, cereal_row):
    cereal = Cereal(**cereal_data)

    with patch(
        "backend.Repositories.cereal_repository.get_connection"
    ) as mock_connection:
        connection = mock_connection.return_value
        cursor = connection.cursor.return_value

        cursor.fetchone.side_effect = [
            SimpleNamespace(CerealID=1),
            cereal_row
        ]

        result = repository.create(cereal)

        assert result == Cereal(
            **cereal_data,
            cereal_id=1,
            manufacturer_name="Nabisco",
            cereal_type_name="Cold"
        )

        assert cursor.execute.call_count == 2

        insert_sql, insert_params = (
            cursor.execute.call_args_list[0].args
        )

        assert "INSERT INTO dbo.Cereals" in insert_sql
        assert "OUTPUT INSERTED.*" in insert_sql

        assert insert_params == (
            cereal.manufacturer_id,
            cereal.cereal_type_id,
            cereal.name,
            cereal.calories,
            cereal.protein,
            cereal.fat,
            cereal.sodium,
            cereal.fiber,
            cereal.carbohydrates,
            cereal.sugars,
            cereal.potassium,
            cereal.vitamins,
            cereal.shelf,
            cereal.weight,
            cereal.cups,
            cereal.rating
        )

        select_sql, select_params = (
            cursor.execute.call_args_list[1].args
        )

        assert " ".join(select_sql.split()) == (
            EXPECTED_SELECT + " WHERE c.CerealID = ?"
        )
        assert select_params == (1,)

        connection.commit.assert_called_once()
        connection.rollback.assert_not_called()
        connection.close.assert_called_once()


@pytest.mark.parametrize("rows, expected_error, expected_calls", [
    (
        [None],
        "Failed to create cereal.",
        1
    ),
    (
        [SimpleNamespace(CerealID=1), None],
        "Failed to retrieve created cereal.",
        2
    )
])
def test_create_missing_row(
    repository, cereal_data, rows,
    expected_error, expected_calls
):
    cereal = Cereal(**cereal_data)

    with patch(
        "backend.Repositories.cereal_repository.get_connection"
    ) as mock_connection:
        connection = mock_connection.return_value
        cursor = connection.cursor.return_value
        cursor.fetchone.side_effect = rows

        with pytest.raises(RuntimeError, match=expected_error):
            repository.create(cereal)

        assert cursor.execute.call_count == expected_calls

        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()
        connection.close.assert_called_once()


def test_create_database_error(repository, cereal_data):
    cereal = Cereal(**cereal_data)

    with patch(
        "backend.Repositories.cereal_repository.get_connection"
    ) as mock_connection:
        connection = mock_connection.return_value
        cursor = connection.cursor.return_value

        cursor.execute.side_effect = RuntimeError("Database error")

        with pytest.raises(RuntimeError, match="Database error"):
            repository.create(cereal)

        cursor.fetchone.assert_not_called()

        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()
        connection.close.assert_called_once()


def test_update(repository, cereal_data, cereal_row):
    cereal = Cereal(**cereal_data)

    with patch(
        "backend.Repositories.cereal_repository.get_connection"
    ) as mock_connection:
        connection = mock_connection.return_value
        cursor = connection.cursor.return_value

        cursor.fetchone.side_effect = [
            SimpleNamespace(CerealID=1),
            cereal_row
        ]

        result = repository.update(1, cereal)

        assert result == Cereal(
            **cereal_data,
            cereal_id=1,
            manufacturer_name="Nabisco",
            cereal_type_name="Cold"
        )

        assert cursor.execute.call_count == 2

        update_sql, update_params = (
            cursor.execute.call_args_list[0].args
        )

        assert "UPDATE dbo.Cereals" in update_sql
        assert "OUTPUT INSERTED.*" in update_sql
        assert "WHERE CerealID = ?" in update_sql

        assert update_params == (
            cereal.manufacturer_id,
            cereal.cereal_type_id,
            cereal.name,
            cereal.calories,
            cereal.protein,
            cereal.fat,
            cereal.sodium,
            cereal.fiber,
            cereal.carbohydrates,
            cereal.sugars,
            cereal.potassium,
            cereal.vitamins,
            cereal.shelf,
            cereal.weight,
            cereal.cups,
            cereal.rating,
            1
        )

        select_sql, select_params = (
            cursor.execute.call_args_list[1].args
        )

        assert " ".join(select_sql.split()) == (
            EXPECTED_SELECT + " WHERE c.CerealID = ?"
        )
        assert select_params == (1,)

        connection.commit.assert_called_once()
        connection.rollback.assert_not_called()
        connection.close.assert_called_once()


def test_update_not_found(repository, cereal_data):
    cereal = Cereal(**cereal_data)

    with patch(
        "backend.Repositories.cereal_repository.get_connection"
    ) as mock_connection:
        connection = mock_connection.return_value
        cursor = connection.cursor.return_value

        cursor.fetchone.return_value = None

        result = repository.update(999999, cereal)

        assert result is None

        cursor.execute.assert_called_once()
        cursor.fetchone.assert_called_once()

        assert cursor.execute.call_args.args[1][-1] == 999999

        connection.commit.assert_called_once()
        connection.rollback.assert_not_called()
        connection.close.assert_called_once()


def test_update_missing_row(repository, cereal_data):
    cereal = Cereal(**cereal_data)

    with patch(
        "backend.Repositories.cereal_repository.get_connection"
    ) as mock_connection:
        connection = mock_connection.return_value
        cursor = connection.cursor.return_value

        cursor.fetchone.side_effect = [
            SimpleNamespace(CerealID=1),
            None
        ]

        with pytest.raises(
            RuntimeError,
            match="Failed to retrieve updated cereal."
        ):
            repository.update(1, cereal)

        assert cursor.execute.call_count == 2

        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()
        connection.close.assert_called_once()


def test_update_database_error(repository, cereal_data):
    cereal = Cereal(**cereal_data)

    with patch(
        "backend.Repositories.cereal_repository.get_connection"
    ) as mock_connection:
        connection = mock_connection.return_value
        cursor = connection.cursor.return_value

        cursor.execute.side_effect = RuntimeError("Database error")

        with pytest.raises(RuntimeError, match="Database error"):
            repository.update(1, cereal)

        cursor.fetchone.assert_not_called()

        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()
        connection.close.assert_called_once()


@pytest.mark.parametrize("cereal_id, rowcount, expected", [
    (1, 1, True),
    (999999, 0, False)
])
def test_delete(repository, cereal_id, rowcount, expected):
    with patch(
        "backend.Repositories.cereal_repository.get_connection"
    ) as mock_connection:
        connection = mock_connection.return_value
        cursor = connection.cursor.return_value
        cursor.rowcount = rowcount

        result = repository.delete(cereal_id)

        assert result is expected

        assert_query(
            cursor,
            "DELETE FROM dbo.Cereals WHERE CerealID = ?",
            (cereal_id,)
        )

        connection.commit.assert_called_once()
        connection.rollback.assert_not_called()
        connection.close.assert_called_once()


def test_delete_database_error(repository):
    with patch(
        "backend.Repositories.cereal_repository.get_connection"
    ) as mock_connection:
        connection = mock_connection.return_value
        cursor = connection.cursor.return_value

        cursor.execute.side_effect = RuntimeError("Database error")

        with pytest.raises(RuntimeError, match="Database error"):
            repository.delete(1)

        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()
        connection.close.assert_called_once()
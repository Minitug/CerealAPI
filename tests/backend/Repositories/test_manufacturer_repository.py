from unittest.mock import MagicMock, patch

from backend.Models.manufacturer import Manufacturer
from backend.Repositories.manufacturer_repository import ManufacturerRepository


def test_get_all():
    with patch(
        "backend.Repositories.manufacturer_repository.get_connection"
    ) as mock_connection:
        cursor = mock_connection.return_value.cursor.return_value

        row = MagicMock()
        row.ManufacturerID = 4
        row.Code = "N"
        row.Name = "Nabisco"

        cursor.__iter__.return_value = iter([row])

        results = ManufacturerRepository().get_all()

        assert results == [
            Manufacturer(
                manufacturer_id=4,
                code="N",
                name="Nabisco"
            )
        ]

        cursor.execute.assert_called_once()

        query = cursor.execute.call_args.args[0]

        assert " ".join(query.split()) == (
            "SELECT ManufacturerID, Code, Name "
            "FROM dbo.Manufacturers "
            "ORDER BY Name ASC"
        )


def test_get_all_empty():
    with patch(
        "backend.Repositories.manufacturer_repository.get_connection"
    ) as mock_connection:
        cursor = mock_connection.return_value.cursor.return_value
        cursor.__iter__.return_value = iter([])

        assert ManufacturerRepository().get_all() == []

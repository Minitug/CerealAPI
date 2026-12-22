from unittest.mock import MagicMock, patch

from backend.Models.cereal_type import CerealType
from backend.Repositories.cereal_type_repository import CerealTypeRepository


def test_get_all():
    with patch(
        "backend.Repositories.cereal_type_repository.get_connection"
    ) as mock_connection:
        cursor = mock_connection.return_value.cursor.return_value

        row = MagicMock()
        row.CerealTypeID = 1
        row.Code = "C"
        row.Name = "Cold"

        cursor.__iter__.return_value = iter([row])

        results = CerealTypeRepository().get_all()

        assert results == [
            CerealType(
                cereal_type_id=1,
                code="C",
                name="Cold"
            )
        ]

        cursor.execute.assert_called_once()

        query = cursor.execute.call_args.args[0]

        assert " ".join(query.split()) == (
            "SELECT CerealTypeID, Code, Name "
            "FROM dbo.CerealTypes "
            "ORDER BY Name ASC"
        )


def test_get_all_empty():
    with patch(
        "backend.Repositories.cereal_type_repository.get_connection"
    ) as mock_connection:
        cursor = mock_connection.return_value.cursor.return_value
        cursor.__iter__.return_value = iter([])

        assert CerealTypeRepository().get_all() == []

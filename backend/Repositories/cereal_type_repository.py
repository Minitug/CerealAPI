from contextlib import closing

from backend.Database.connection import get_connection
from backend.Models.cereal_type import CerealType


class CerealTypeRepository:

    def get_all(self) -> list[CerealType]:
        with closing(get_connection()) as conn:
            cursor = conn.cursor()

            cursor.execute("""
                SELECT CerealTypeID, Code, Name
                FROM dbo.CerealTypes
                ORDER BY Name ASC
            """)

            return [
                CerealType(
                    cereal_type_id=row.CerealTypeID,
                    code=row.Code,
                    name=row.Name
                )
                for row in cursor
            ]

from contextlib import closing

from backend.Database.connection import get_connection
from backend.Models.manufacturer import Manufacturer


class ManufacturerRepository:

    def get_all(self) -> list[Manufacturer]:
        with closing(get_connection()) as conn:
            cursor = conn.cursor()

            cursor.execute("""
                SELECT ManufacturerID, Code, Name
                FROM dbo.Manufacturers
                ORDER BY Name ASC
            """)

            return [
                Manufacturer(
                    manufacturer_id=row.ManufacturerID,
                    code=row.Code,
                    name=row.Name
                )
                for row in cursor
            ]

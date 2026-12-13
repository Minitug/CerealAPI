import pyodbc
from contextlib import closing

from backend.Database.connection import get_connection
from backend.Models.cereal import Cereal
from backend.Models.cereal_filter import CerealFilter, CerealSort


class CerealRepository:

    SELECT_CEREALS = """
        SELECT
            c.*,
            m.Name AS ManufacturerName,
            ct.Name AS CerealTypeName
        FROM dbo.Cereals AS c
        INNER JOIN dbo.Manufacturers AS m
            ON c.ManufacturerID = m.ManufacturerID
        INNER JOIN dbo.CerealTypes AS ct
            ON c.CerealTypeID = ct.CerealTypeID
    """

    FILTER_COLUMNS = {
        "cereal_id": "c.CerealID",
        "manufacturer_id": "c.ManufacturerID",
        "manufacturer_name": "m.Name",
        "cereal_type_id": "c.CerealTypeID",
        "cereal_type_name": "ct.Name",
        "name": "c.Name",
        "calories": "c.Calories",
        "protein": "c.Protein",
        "fat": "c.Fat",
        "sodium": "c.Sodium",
        "fiber": "c.Fiber",
        "carbohydrates": "c.Carbohydrates",
        "sugars": "c.Sugars",
        "potassium": "c.Potassium",
        "vitamins": "c.Vitamins",
        "shelf": "c.Shelf",
        "weight": "c.Weight",
        "cups": "c.Cups",
        "rating": "c.Rating"
    }

    def get_manufacturer_ids(self) -> dict[str, int]:
        with closing(get_connection()) as conn:
            cursor = conn.cursor()

            cursor.execute("""
                SELECT Code, ManufacturerID
                FROM dbo.Manufacturers
            """)

            return {row.Code: row.ManufacturerID for row in cursor}

    def get_cereal_type_ids(self) -> dict[str, int]:
        with closing(get_connection()) as conn:
            cursor = conn.cursor()

            cursor.execute("""
                SELECT Code, CerealTypeID
                FROM dbo.CerealTypes
            """)

            return {row.Code: row.CerealTypeID for row in cursor}

    def upsert_cereals(self, cereals: list[Cereal]) -> None:
        with closing(get_connection()) as conn:
            cursor = conn.cursor()

            try:
                for cereal in cereals:
                    self._upsert_cereal(cursor, cereal)

                conn.commit()

            except Exception:
                conn.rollback()
                raise

    def _upsert_cereal(self, cursor, cereal: Cereal) -> None:
        cursor.execute("""
            UPDATE dbo.Cereals WITH (UPDLOCK, SERIALIZABLE)
            SET
                CerealTypeID = ?,
                Calories = ?,
                Protein = ?,
                Fat = ?,
                Sodium = ?,
                Fiber = ?,
                Carbohydrates = ?,
                Sugars = ?,
                Potassium = ?,
                Vitamins = ?,
                Shelf = ?,
                Weight = ?,
                Cups = ?,
                Rating = ?
            WHERE ManufacturerID = ?
                AND Name = ?
        """, (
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
        ))

        if cursor.rowcount == 0:
            cursor.execute("""
                INSERT INTO dbo.Cereals
                (
                    ManufacturerID, CerealTypeID, Name,
                    Calories, Protein, Fat, Sodium,
                    Fiber, Carbohydrates, Sugars,
                    Potassium, Vitamins, Shelf,
                    Weight, Cups, Rating
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?,
                        ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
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
            ))

    
    @staticmethod
    def _map_row(row: pyodbc.Row) -> Cereal:
        return Cereal(
            cereal_id=row.CerealID,
            manufacturer_id=row.ManufacturerID,
            cereal_type_id=row.CerealTypeID,
            name=row.Name,
            calories=row.Calories,
            protein=row.Protein,
            fat=row.Fat,
            sodium=row.Sodium,
            fiber=row.Fiber,
            carbohydrates=row.Carbohydrates,
            sugars=row.Sugars,
            potassium=row.Potassium,
            vitamins=row.Vitamins,
            shelf=row.Shelf,
            weight=row.Weight,
            cups=row.Cups,
            rating=row.Rating,
            manufacturer_name=getattr(row, "ManufacturerName", None),
            cereal_type_name=getattr(row, "CerealTypeName", None)
        )

    def get_all(
        self,
        filters: list[CerealFilter] | None = None,
        sorting: CerealSort | None = None
    ) -> list[Cereal]:

        query = self.SELECT_CEREALS.strip()
        conditions = []
        parameters = []

        for cereal_filter in filters or []:
            column = self.FILTER_COLUMNS[cereal_filter.field]
            operator = cereal_filter.operator.value

            conditions.append(f"{column} {operator} ?")
            parameters.append(cereal_filter.value)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        sorting = sorting or CerealSort()

        sort_column = self.FILTER_COLUMNS[sorting.field]
        sort_direction = sorting.direction.value

        query += f" ORDER BY {sort_column} {sort_direction}"

        if sorting.field != "cereal_id":
            query += ", c.CerealID ASC"

        with closing(get_connection()) as conn:
            cursor = conn.cursor()

            cursor.execute(query, parameters)

            return [self._map_row(row) for row in cursor]

    def get_by_id(self, cereal_id: int) -> Cereal | None:
        with closing(get_connection()) as conn:
            cursor = conn.cursor()

            cursor.execute(
                self.SELECT_CEREALS + " WHERE c.CerealID = ?",
                (cereal_id,)
            )

            row = cursor.fetchone()

            return self._map_row(row) if row is not None else None

    def create(self, cereal: Cereal) -> Cereal:
        with closing(get_connection()) as conn:
            cursor = conn.cursor()

            try:
                cursor.execute("""
                    INSERT INTO dbo.Cereals
                    (
                        ManufacturerID, CerealTypeID, Name,
                        Calories, Protein, Fat, Sodium,
                        Fiber, Carbohydrates, Sugars,
                        Potassium, Vitamins, Shelf,
                        Weight, Cups, Rating
                    )
                    OUTPUT INSERTED.*
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?,
                            ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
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
                ))

                row = cursor.fetchone()

                if row is None:
                    raise RuntimeError("Failed to create cereal.")

                cursor.execute(
                    self.SELECT_CEREALS + " WHERE c.CerealID = ?",
                    (row.CerealID,)
                )

                row = cursor.fetchone()

                if row is None:
                    raise RuntimeError("Failed to retrieve created cereal.")

                created_cereal = self._map_row(row)

                conn.commit()

                return created_cereal

            except Exception:
                conn.rollback()
                raise

    def update(self, cereal_id: int, cereal: Cereal) -> Cereal | None:
        with closing(get_connection()) as conn:
            cursor = conn.cursor()

            try:
                cursor.execute("""
                    UPDATE dbo.Cereals
                    SET
                        ManufacturerID = ?,
                        CerealTypeID = ?,
                        Name = ?,
                        Calories = ?,
                        Protein = ?,
                        Fat = ?,
                        Sodium = ?,
                        Fiber = ?,
                        Carbohydrates = ?,
                        Sugars = ?,
                        Potassium = ?,
                        Vitamins = ?,
                        Shelf = ?,
                        Weight = ?,
                        Cups = ?,
                        Rating = ?
                    OUTPUT INSERTED.*
                    WHERE CerealID = ?
                """, (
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
                    cereal_id
                ))

                row = cursor.fetchone()

                updated_cereal = None

                if row is not None:
                    cursor.execute(
                        self.SELECT_CEREALS + " WHERE c.CerealID = ?",
                        (row.CerealID,)
                    )

                    row = cursor.fetchone()

                    if row is None:
                        raise RuntimeError("Failed to retrieve updated cereal.")

                    updated_cereal = self._map_row(row)

                conn.commit()

                return updated_cereal

            except Exception:
                conn.rollback()
                raise

    def delete(self, cereal_id: int) -> bool:
        with closing(get_connection()) as conn:
            cursor = conn.cursor()

            try:
                cursor.execute("""
                    DELETE FROM dbo.Cereals
                    WHERE CerealID = ?
                """, (cereal_id,))

                deleted = cursor.rowcount > 0

                conn.commit()

                return deleted

            except Exception:
                conn.rollback()
                raise


    def update_image_filenames(self, images: dict[str, str]) -> int:
        with closing(get_connection()) as conn:
            cursor = conn.cursor()
            updated = 0

            try:
                for name, filename in images.items():
                    cursor.execute("""
                        UPDATE dbo.Cereals
                        SET ImageFilename = ?
                        WHERE Name = ?
                    """, (filename, name))

                    updated += cursor.rowcount

                conn.commit()
                return updated

            except Exception:
                conn.rollback()
                raise

    def get_image_filename(self, cereal_id: int) -> str | None:
        with closing(get_connection()) as conn:
            cursor = conn.cursor()

            cursor.execute("""
                SELECT ImageFilename
                FROM dbo.Cereals
                WHERE CerealID = ?
            """, (cereal_id,))

            row = cursor.fetchone()

            if row is None:
                return None

            return row.ImageFilename
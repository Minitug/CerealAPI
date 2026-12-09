import pyodbc
from contextlib import closing

from backend.Database.connection import get_connection
from backend.Models.cereal import Cereal
from backend.Models.cereal_filter import CerealFilter, CerealSort


class CerealRepository:

    FILTER_COLUMNS = {
        "cereal_id": "CerealID",
        "manufacturer_id": "ManufacturerID",
        "cereal_type_id": "CerealTypeID",
        "name": "Name",
        "calories": "Calories",
        "protein": "Protein",
        "fat": "Fat",
        "sodium": "Sodium",
        "fiber": "Fiber",
        "carbohydrates": "Carbohydrates",
        "sugars": "Sugars",
        "potassium": "Potassium",
        "vitamins": "Vitamins",
        "shelf": "Shelf",
        "weight": "Weight",
        "cups": "Cups",
        "rating": "Rating"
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
            rating=row.Rating
        )

    def get_all(
        self,
        filters: list[CerealFilter] | None = None,
        sorting: CerealSort | None = None
    ) -> list[Cereal]:

        query = "SELECT * FROM dbo.Cereals"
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
            query += ", CerealID ASC"

        with closing(get_connection()) as conn:
            cursor = conn.cursor()

            cursor.execute(query, parameters)

            return [self._map_row(row) for row in cursor]

    def get_by_id(self, cereal_id: int) -> Cereal | None:
        with closing(get_connection()) as conn:
            cursor = conn.cursor()

            cursor.execute("""
                SELECT *
                FROM dbo.Cereals
                WHERE CerealID = ?
            """, (cereal_id,))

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

                updated_cereal = self._map_row(row) if row is not None else None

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
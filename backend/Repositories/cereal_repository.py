from contextlib import closing

from backend.Database.connection import get_connection
from backend.Models.cereal import Cereal


class CerealRepository:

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
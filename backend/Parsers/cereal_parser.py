import csv
from decimal import Decimal
from pathlib import Path

from backend.Models.cereal import Cereal
from backend.Repositories.cereal_repository import CerealRepository


class CerealParser:

    def __init__(self, repository: CerealRepository):
        self.repository = repository

    def parse(self, file_path: Path) -> list[Cereal]:
        manufacturer_ids = self.repository.get_manufacturer_ids()
        cereal_type_ids = self.repository.get_cereal_type_ids()

        cereals = []

        with file_path.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file, delimiter=";")

            # Skip the row containing data types.
            next(reader, None)

            for row in reader:
                try:
                    cereal = Cereal(
                        manufacturer_id=manufacturer_ids[row["mfr"]],
                        cereal_type_id=cereal_type_ids[row["type"]],
                        name=row["name"].strip(),

                        calories=int(row["calories"]),
                        protein=int(row["protein"]),
                        fat=int(row["fat"]),
                        sodium=int(row["sodium"]),
                        fiber=Decimal(row["fiber"]),
                        carbohydrates=self._nullable_decimal(row["carbo"]),
                        sugars=self._nullable_int(row["sugars"]),
                        potassium=self._nullable_int(row["potass"]),
                        vitamins=int(row["vitamins"]),

                        shelf=int(row["shelf"]),
                        weight=Decimal(row["weight"]),
                        cups=Decimal(row["cups"]),
                        rating=Decimal(row["rating"])
                    )

                    cereals.append(cereal)

                except (ValueError, KeyError, ArithmeticError) as error:
                    raise ValueError(
                        f"Invalid CSV data on line {reader.line_num}: {error}"
                    ) from error

        return cereals

    def import_csv(self, file_path: Path) -> int:
        cereals = self.parse(file_path)
        self.repository.upsert_cereals(cereals)

        return len(cereals)

    @staticmethod
    def _nullable_int(value: str) -> int | None:
        return None if value.strip() in ("-1", "") else int(value)

    @staticmethod
    def _nullable_decimal(value: str) -> Decimal | None:
        return None if value.strip() in ("-1", "") else Decimal(value)


if __name__ == "__main__":
    import argparse

    argument_parser = argparse.ArgumentParser(
        description="Import cereal products into the database."
    )

    argument_parser.add_argument("file", type=Path)
    args = argument_parser.parse_args()

    parser = CerealParser(CerealRepository())
    count = parser.import_csv(args.file)

    print(f"Successfully imported {count} cereal records.")

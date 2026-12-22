from decimal import Decimal
from unittest.mock import Mock

import pytest

from backend.Parsers.cereal_parser import CerealParser
from backend.Repositories.cereal_repository import CerealRepository


@pytest.fixture
def repository():
    repo = Mock(spec=CerealRepository)

    repo.get_manufacturer_ids.return_value = {"N": 1}
    repo.get_cereal_type_ids.return_value = {"C": 1, "H": 2}

    return repo


@pytest.fixture
def parser(repository):
    return CerealParser(repository)


@pytest.fixture
def csv_file(tmp_path):
    def create_csv(row):
        file_path = tmp_path / "test_cereal.csv"

        header = (
            "name;mfr;type;calories;protein;fat;sodium;"
            "fiber;carbo;sugars;potass;vitamins;shelf;"
            "weight;cups;rating"
        )

        types = (
            "String;Categorical;Categorical;Int;Int;Int;"
            "Int;Float;Float;Int;Int;Int;Int;Float;Float;Float"
        )

        file_path.write_text(
            f"{header}\n{types}\n{row}\n",
            encoding="utf-8"
        )

        return file_path

    return create_csv


def test_parse_valid_csv(parser, csv_file):
    file_path = csv_file(
        "100% Bran;N;C;70;4;1;130;10;5;6;280;25;3;1;0.33;68.402973"
    )

    cereals = parser.parse(file_path)

    assert len(cereals) == 1

    cereal = cereals[0]

    assert cereal.name == "100% Bran"
    assert cereal.manufacturer_id == 1
    assert cereal.cereal_type_id == 1
    assert cereal.calories == 70
    assert cereal.protein == 4
    assert cereal.fat == 1
    assert cereal.sodium == 130
    assert cereal.fiber == Decimal("10")
    assert cereal.carbohydrates == Decimal("5")
    assert cereal.sugars == 6
    assert cereal.potassium == 280
    assert cereal.vitamins == 25
    assert cereal.shelf == 3
    assert cereal.weight == Decimal("1")
    assert cereal.cups == Decimal("0.33")
    assert cereal.rating == Decimal("68.402973")
    assert cereal.cereal_id is None


def test_parse_missing_values(parser, csv_file):
    file_path = csv_file(
        "Test Cereal;N;C;70;4;1;130;10;-1;-1;-1;25;3;1;0.33;50"
    )

    cereal = parser.parse(file_path)[0]

    assert cereal.carbohydrates is None
    assert cereal.sugars is None
    assert cereal.potassium is None


def test_parse_unknown_manufacturer(parser, csv_file):
    file_path = csv_file(
        "Test Cereal;X;C;70;4;1;130;10;5;6;280;25;3;1;0.33;50"
    )

    with pytest.raises(ValueError, match="line 3"):
        parser.parse(file_path)


def test_parse_unknown_cereal_type(parser, csv_file):
    file_path = csv_file(
        "Test Cereal;N;X;70;4;1;130;10;5;6;280;25;3;1;0.33;50"
    )

    with pytest.raises(ValueError, match="line 3"):
        parser.parse(file_path)


def test_parse_invalid_number(parser, csv_file):
    file_path = csv_file(
        "Test Cereal;N;C;invalid;4;1;130;10;5;6;280;25;3;1;0.33;50"
    )

    with pytest.raises(ValueError, match="line 3"):
        parser.parse(file_path)


def test_import_csv(parser, repository, csv_file):
    file_path = csv_file(
        "100% Bran;N;C;70;4;1;130;10;5;6;280;25;3;1;0.33;68.402973"
    )

    count = parser.import_csv(file_path)

    assert count == 1

    repository.upsert_cereals.assert_called_once()

    imported_cereals = repository.upsert_cereals.call_args.args[0]

    assert len(imported_cereals) == 1
    assert imported_cereals[0].name == "100% Bran"

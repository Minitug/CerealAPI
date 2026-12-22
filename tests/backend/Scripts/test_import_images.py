from unittest.mock import Mock

import pytest

from backend.Repositories.cereal_repository import CerealRepository
from backend.Scripts.import_images import import_images


@pytest.fixture
def repository():
    return Mock(spec=CerealRepository)


def test_import_images(repository, tmp_path):
    (tmp_path / "Cheerios.jpg").touch()
    (tmp_path / "Frosted Flakes.png").touch()
    (tmp_path / "All-Bran.jpeg").touch()

    repository.update_image_filenames.return_value = 3

    result = import_images(repository, tmp_path)

    assert result == 3

    repository.update_image_filenames.assert_called_once_with({
        "Cheerios": "Cheerios.jpg",
        "Frosted Flakes": "Frosted Flakes.png",
        "All-Bran": "All-Bran.jpeg"
    })


def test_import_images_ignores_unsupported_files(repository, tmp_path):
    (tmp_path / "Cheerios.jpg").touch()
    (tmp_path / "README.txt").touch()
    (tmp_path / "example.gif").touch()
    (tmp_path / "directory.jpg").mkdir()

    import_images(repository, tmp_path)

    repository.update_image_filenames.assert_called_once_with({
        "Cheerios": "Cheerios.jpg"
    })


def test_import_images_uppercase_extension(repository, tmp_path):
    (tmp_path / "Cheerios.JPG").touch()

    import_images(repository, tmp_path)

    repository.update_image_filenames.assert_called_once_with({
        "Cheerios": "Cheerios.JPG"
    })


def test_import_images_empty_directory(repository, tmp_path):
    repository.update_image_filenames.return_value = 0

    result = import_images(repository, tmp_path)

    assert result == 0
    repository.update_image_filenames.assert_called_once_with({})


def test_import_images_missing_directory(repository, tmp_path):
    directory = tmp_path / "missing"

    with pytest.raises(FileNotFoundError, match="Image directory not found"):
        import_images(repository, directory)

    repository.update_image_filenames.assert_not_called()

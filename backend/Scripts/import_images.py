from pathlib import Path

from backend.Repositories.cereal_repository import CerealRepository


IMAGE_DIRECTORY = Path(__file__).resolve().parents[1] / "Assets" / "Cereals"
SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png"}


def import_images(
    repository: CerealRepository,
    directory: Path
) -> int:
    if not directory.is_dir():
        raise FileNotFoundError(f"Image directory not found: {directory}")

    images = {}

    for file in sorted(directory.iterdir()):
        if not file.is_file():
            continue

        if file.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue

        images[file.stem] = file.name

    return repository.update_image_filenames(images)


def main():
    repository = CerealRepository()
    updated = import_images(repository, IMAGE_DIRECTORY)

    print(f"Updated image filenames for {updated} cereals.")


if __name__ == "__main__":
    main()

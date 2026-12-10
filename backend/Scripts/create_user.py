import argparse
from getpass import getpass

from backend.Repositories.user_repository import UserRepository
from backend.Services.auth_service import AuthService


def main():
    parser = argparse.ArgumentParser(
        description="Create a Cereal API user."
    )
    parser.add_argument("username")
    args = parser.parse_args()

    password = getpass("Enter password: ")
    confirmation = getpass("Confirm password: ")

    if password != confirmation:
        parser.exit(1, "Passwords do not match.\n")

    service = AuthService(UserRepository())

    try:
        user = service.create_user(args.username, password)
    except ValueError as error:
        parser.exit(1, f"{error}\n")

    print(f"User '{user.username}' created successfully.")
    print(f"User ID: {user.user_id}")


if __name__ == "__main__":
    main()
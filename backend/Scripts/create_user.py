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

    service = AuthService(UserRepository())

    try:
        username = service.validate_username(args.username)

        password = getpass("Enter password: ")
        service.validate_password(password)

        confirmation = getpass("Confirm password: ")

        if password != confirmation:
            parser.exit(1, "Passwords do not match.\n")

        user = service.create_user(username, password)

    except ValueError as error:
        parser.exit(1, f"{error}\n")

    print(f"User '{user.username}' created successfully.")
    print(f"User ID: {user.user_id}")


if __name__ == "__main__":
    main()

# Cereal API

A REST API for managing cereal product information, developed using Python, FastAPI and Microsoft SQL Server.

The project focuses on layered architecture, database communication, data validation and automated testing.

## Technologies

- Python 3.14
- FastAPI
- Microsoft SQL Server LocalDB
- T-SQL
- pyodbc
- Pydantic
- pwdlib (Argon2 password hashing)
- pytest
- pytest-cov
- Uvicorn

## Features

### Implemented

- Database creation and initialisation.
- CSV parsing and importing with upsert functionality.
- CRUD operations for cereal products.
- Automatic ID generation.
- Request and response validation.
- Custom exception handling and HTTP status codes.
- Filtering across multiple parameters.
- Advanced comparison operators and sorting.
- Manufacturer and cereal type lookup endpoints.
- HTTP Basic authentication for write operations.
- Secure password hashing using Argon2.
- Command-line user registration.
- Product image importing and retrieval.
- Automated environment setup.
- Automated unit and API testing.

### Planned

- Optional Python desktop GUI using PySide6.

## Project Structure

```text
CerealAPI/
├── backend/
│   ├── Assets/
│   │   └── Cereals/
│   ├── Database/
│   ├── Dependencies/
│   ├── Models/
│   ├── Parsers/
│   ├── Repositories/
│   ├── Routers/
│   ├── Schemas/
│   ├── Scripts/
│   ├── Services/
│   └── main.py
├── tests/
├── cereal.csv
├── requirements.txt
├── Setup.ps1
└── README.md
```

The application follows a layered architecture, separating HTTP request handling, business logic and database operations.

## Prerequisites

- Windows
- Python 3.14
- SQL Server LocalDB (MSSQLLocalDB)
- ODBC Driver 17 for SQL Server (64-bit)
- SQL Server command-line utility (sqlcmd)
- PowerShell

## Getting Started

Clone the repository:

```powershell
git clone https://github.com/Minitug/CerealAPI.git
cd CerealAPI
```

Run the setup script:

```powershell
.\Setup.ps1
```

The setup script:

1. Verifies the required software.
2. Detects a working Python installation using `python` or `py`.
3. Creates a Python virtual environment if needed.
4. Installs project dependencies.
5. Initialises the database.
6. Imports the initial dataset if the Cereals table is empty.
7. Imports product image references into the database.
8. Runs the automated test suite.

Existing cereal records are preserved during subsequent setup runs.

## Running the API

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

The API is available at:

- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint | Description | Authentication |
|---|---|---|---|
| GET | `/api/health` | Check API availability | No |
| GET | `/api/cereals` | Retrieve cereals with optional filtering and sorting | No |
| GET | `/api/cereals/{id}` | Retrieve a specific cereal | No |
| GET | `/api/cereals/{id}/image` | Retrieve a cereal product image | No |
| GET | `/api/manufacturers` | Retrieve manufacturers | No |
| GET | `/api/cereal-types` | Retrieve cereal types | No |
| POST | `/api/cereals` | Create a cereal | Yes |
| PUT | `/api/cereals/{id}` | Update a cereal | Yes |
| DELETE | `/api/cereals/{id}` | Delete a cereal | Yes |


## Filtering and Sorting

The cereal collection endpoint supports filtering through query parameters.
Multiple filters can be combined using AND logic.

### Comparison Operators

| Suffix | Operator | Description |
|---|---|---|
| `_eq` | = | Equal to (default) |
| `_ne` | != | Not equal to |
| `_gt` | > | Greater than |
| `_gte` | >= | Greater than or equal to |
| `_lt` | < | Less than |
| `_lte` | <= | Less than or equal to |

Text fields support equality and inequality comparisons only.

### Examples

Retrieve cereals containing no fat:

```http
GET /api/cereals?fat=0
```

Retrieve cereals containing no fat and at most 100 calories:

```http
GET /api/cereals?fat=0&calories_lte=100
```

Sort cereals by rating in descending order:

```http
GET /api/cereals?sort=rating&order=desc
```

Combine filtering and sorting:

```http
GET /api/cereals?fat=0&calories_lte=100&sort=rating&order=desc
```

Sorting defaults to cereal ID in ascending order.

Invalid filters, operators, values and sorting parameters return
HTTP 422.

## Authentication

The API uses HTTP Basic authentication to protect write operations.

All GET endpoints are publicly accessible, while POST, PUT and DELETE
requests require valid credentials.

### Creating a User

Users can be registered using the command-line utility:

```powershell
.\.venv\Scripts\python.exe -m backend.Scripts.create_user admin
```

The utility prompts for a password and password confirmation.

Registration requirements:

- Usernames must be unique.
- Usernames must contain between 1 and 100 characters.
- Usernames cannot contain colons.
- Passwords must contain at least 8 characters.
- Credentials must contain only ASCII characters.

Passwords are hashed using Argon2 before being stored in the database.

### Authenticating Requests

In Swagger UI, click **Authorize** and enter your username and password.

Missing or invalid credentials result in HTTP 401 Unauthorized.

HTTP Basic authentication should only be used over HTTPS outside
local development.

## Importing Data

Additional cereal data can be imported using the CSV parser:

```powershell
.\.venv\Scripts\python.exe -m backend.Parsers.cereal_parser cereal.csv
```

The parser expects the same structure as the supplied dataset, including the metadata row.

Existing products are identified by their manufacturer and name. Matching products are updated, while new products are inserted.

## Importing Product Images

Product images are stored in `backend/Assets/Cereals/`.

Supported image formats are JPG, JPEG and PNG.

Images are matched to cereal products using their filenames,
excluding the file extension.

Image references are imported automatically during setup but can
also be imported manually:

```powershell
.\.venv\Scripts\python.exe -m backend.Scripts.import_images
```

Images can be retrieved through the following endpoint:

```http
GET /api/cereals/{id}/image
```

If no image is available for the requested cereal, the API returns
HTTP 404 Not Found.

## Testing

The project uses pytest for automated testing and pytest-cov
for measuring code coverage.

Run the automated test suite:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Run the test suite with statement and branch coverage:

```powershell
.\.venv\Scripts\python.exe -m pytest --cov=backend --cov-branch --cov-report=term-missing --cov-report=html
```

The HTML coverage report is generated in `htmlcov/index.html`.

The automated test suite covers:

- CSV parsing and importing.
- Database repository operations and transaction handling.
- Request and response schema validation.
- Business logic and exception handling.
- Filtering and sorting.
- API endpoints and HTTP responses.
- Authentication and user registration.
- Product image importing and retrieval.

### Current Test Status

| Metric | Result |
|---|---:|
| Passing tests | 218 |
| Statement coverage | 96.97% |
| Branch coverage | 96.88% |
| Combined coverage | 96.96% |

The model, schema, repository and service layers have 100% coverage.

Database interactions are mocked in automated repository tests.
Integration with SQL Server LocalDB has been verified manually.

## Project Status

All mandatory functional requirements have been implemented
and tested.

The backend is feature-complete and ready for demonstration.

An optional Python desktop GUI using PySide6 is planned
as an extension to the existing REST API.

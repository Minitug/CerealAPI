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
- pytest
- Uvicorn

## Features

### Implemented

- Database creation and initialisation.
- CSV parsing and importing with upsert functionality.
- CRUD operations for cereal products.
- Automatic ID generation.
- Request and response validation.
- Custom exception handling and HTTP status codes.
- Automated environment setup.
- Automated testing.

### Planned

- Filtering across multiple parameters.
- Advanced comparison operators and sorting.
- Authentication for write operations.
- Product image retrieval.
- Optional Python GUI.

## Project Structure

```text
CerealAPI/
├── backend/
│   ├── Database/
│   ├── Models/
│   ├── Parsers/
│   ├── Repositories/
│   ├── Routers/
│   ├── Schemas/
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
2. Creates a Python virtual environment.
3. Installs project dependencies.
4. Initialises the database.
5. Imports the initial dataset if the Cereals table is empty.
6. Runs the automated test suite.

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

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Check API availability |
| GET | `/api/cereals` | Retrieve all cereals |
| GET | `/api/cereals/{id}` | Retrieve a specific cereal |
| POST | `/api/cereals` | Create a cereal |
| PUT | `/api/cereals/{id}` | Update a cereal |
| DELETE | `/api/cereals/{id}` | Delete a cereal |

## Importing Data

Additional cereal data can be imported using the CSV parser:

```powershell
.\.venv\Scripts\python.exe -m backend.Parsers.cereal_parser cereal.csv
```

The parser expects the same structure as the supplied dataset, including the metadata row.

Existing products are identified by their manufacturer and name. Matching products are updated, while new products are inserted.

## Testing

Run the automated test suite:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

The test suite currently covers:

- CSV parsing.
- Schema validation.
- Service functionality.
- API endpoints and HTTP responses.

Current test status: **69 passing tests.**

Database repository operations have been tested manually.

## Project Status

Under active development.

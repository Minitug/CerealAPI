# CerealAPI

CerealAPI is a Windows desktop application and REST API for browsing and managing a cereal catalogue. The PySide6 desktop app talks to a FastAPI backend over HTTPS, and the backend stores catalogue data and sign-in sessions in SQL Server LocalDB.

![CerealAPI catalogue while signed out](images/screenshot_logged_out.png)

<details>
<summary>Desktop app after signing in</summary>

![CerealAPI catalogue while signed in, with create, edit and delete controls](images/screenshot_logged_in.png)

</details>

## Features

- Browse, filter and sort cereals, and view nutritional information and product images.
- Sign in to create, edit or delete records. The editor shows field validation and server-side errors and preserves input if the session expires.
- Load data in the background, retry failed loads, and resize or auto-fit table columns.
- Import cereal data from CSV and link product images to catalogue entries.

## Project structure

| Path | Purpose |
|---|---|
| `backend/` | FastAPI routes, Pydantic schemas, services, repositories and T-SQL database setup |
| `frontend/` | PySide6 views and widgets, HTTPX client and background workers |
| `tests/` | Backend, API and desktop tests using pytest and pytest-qt |
| `cereal.csv` | Initial catalogue dataset |
| `Setup.ps1` | Python environment, dependencies and LocalDB setup |
| `Setup-Https.ps1` | Local certificate and trust setup |
| `Start.ps1` | HTTPS backend and desktop launcher |

The backend separates HTTP request handling, business logic and database access. The desktop app uses background workers to keep HTTP requests off the GUI thread.

## Getting started

### Prerequisites

- Windows with PowerShell and Git
- Python 3.14
- SQL Server LocalDB with an `MSSQLLocalDB` instance
- ODBC Driver 17 for SQL Server (64-bit)
- `sqlcmd` on PATH
- [mkcert](https://github.com/FiloSottile/mkcert) on PATH for local HTTPS

### First-time setup

Clone the repository and run setup from the project directory.

```powershell
git clone https://github.com/Minitug/CerealAPI.git
Set-Location CerealAPI
.\Setup.ps1
```

Setup checks the prerequisites, creates `.venv`, installs dependencies, initialises LocalDB and imports the sample data if the cereal table is empty. It also imports image references and runs the tests. With the default database reset setting, existing cereal data is preserved.

If you use Windows Package Manager, install mkcert with the following command. Open a new PowerShell window if the current session cannot find it.

```powershell
winget install --id FiloSottile.mkcert --exact
```

From the repository root, set up local HTTPS.

```powershell
.\Setup-Https.ps1
```

The script installs the mkcert local certificate authority in the Windows trust store and creates a certificate and private key for `localhost` in the Git-ignored `.certs/` directory. Keep the private keys local. These certificates are for development on your own machine.

### Launch the desktop app

```powershell
.\Start.ps1
```

The launcher waits for a verified HTTPS health response before opening the desktop app. It starts Uvicorn if needed and stops the backend it started when the desktop window closes. If CerealAPI is already serving verified HTTPS on port 8000, the launcher reuses that backend and leaves it running on exit.

- [API health check](https://localhost:8000/api/health)
- [Swagger UI](https://localhost:8000/docs)
- [ReDoc](https://localhost:8000/redoc)

To run the backend on its own, use the same local certificate and key.

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --ssl-certfile .certs/localhost.pem --ssl-keyfile .certs/localhost-key.pem
```

## API endpoints

| Method | Endpoint | Purpose | Authentication |
|---|---|---|---|
| GET | `/api/health` | Check API availability | Public |
| GET | `/api/cereals` | Browse, filter and sort cereals | Public |
| GET | `/api/cereals/{id}` | Retrieve cereal details | Public |
| GET | `/api/cereals/{id}/image` | Retrieve a product image | Public |
| GET | `/api/manufacturers` | List manufacturers | Public |
| GET | `/api/cereal-types` | List cereal types | Public |
| POST | `/api/cereals` | Create a cereal | Bearer token |
| PUT | `/api/cereals/{id}` | Update a cereal | Bearer token |
| DELETE | `/api/cereals/{id}` | Delete a cereal | Bearer token |
| POST | `/api/auth/login` | Sign in and receive an access token | Username and password in JSON |
| GET | `/api/auth/me` | Retrieve the signed-in user | Bearer token |
| POST | `/api/auth/logout` | Revoke the current session | Bearer token |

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

### Create a local user

From the repository root, run the account creation utility. You can replace `admin` with a username of your choice.

```powershell
.\.venv\Scripts\python.exe -m backend.Scripts.create_user admin
```

The utility prompts for a password and confirmation. Usernames must be unique and contain 1 to 100 ASCII characters with no colons. Passwords must contain at least eight ASCII characters. The database stores Argon2 password hashes.

### Sign in and use the API

In the desktop app, click **Login** and enter your credentials. If your session ends during a save, the editor keeps your input while you sign in again. Click **Save** to retry.

To try a protected request in [Swagger UI](https://localhost:8000/docs), run `POST /api/auth/login` with a JSON body containing `username` and `password`. Copy the returned `access_token`, click **Authorize** and paste the raw token. Swagger sends it in the `Authorization: Bearer <token>` header. Use `GET /api/auth/me` to check that the token works.

The desktop app holds the token in memory. SQL Server stores its digest and expiry. Sessions expire one hour after sign-in by default. A successful `POST /api/auth/logout` revokes the session and returns HTTP 204. Protected requests with a missing, expired or revoked token return HTTP 401.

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

Run the backend and desktop tests from the repository root.

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Measure statement and branch coverage across both packages.

```powershell
.\.venv\Scripts\python.exe -m pytest --cov=backend --cov=frontend --cov-branch --cov-report=term-missing --cov-report=html
```

The terminal lists uncovered lines and branches. Open `htmlcov/index.html` to browse the HTML report. The generated HTML directory is ignored by Git.

Automated tests cover CSV importing, repository behaviour, API validation and authentication, and desktop behaviour such as background requests, editor validation and table sizing. Repository tests mock database interactions. Live LocalDB, HTTPS and desktop workflows have been checked manually.

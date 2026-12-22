import pyodbc


CONNECTION_STRING = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    r"SERVER=(localdb)\MSSQLLocalDB;"
    "DATABASE=CerealAPI;"
    "Trusted_Connection=yes;"
)


def get_connection() -> pyodbc.Connection:
    return pyodbc.connect(CONNECTION_STRING)

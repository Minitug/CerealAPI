import pytest

from backend.main import app


@pytest.mark.filterwarnings("error:Duplicate Operation ID:UserWarning")
def test_openapi_has_unique_operation_ids(monkeypatch):
    monkeypatch.setattr(app, "openapi_schema", None)
    schema = app.openapi()

    assert "get" in schema["paths"]["/api/cereal-types"]

import json
import os
import shutil
import pytest
from fastapi.testclient import TestClient
from main import app, SCHEMA_STORAGE_DIR

client = TestClient(app)

@pytest.fixture(autouse=True)
def clean_schemas_dir():
    # Clean schemas directory before and after tests
    if os.path.exists(SCHEMA_STORAGE_DIR):
        shutil.rmtree(SCHEMA_STORAGE_DIR)
    os.makedirs(SCHEMA_STORAGE_DIR, exist_ok=True)
    yield
    if os.path.exists(SCHEMA_STORAGE_DIR):
        shutil.rmtree(SCHEMA_STORAGE_DIR)

def test_upload_valid_json_schema():
    payload = {
        "openapi": "3.0.0",
        "info": {"title": "Test API", "version": "1.0.0"},
        "paths": {},
    }
    response = client.post(
        "/schemas/upload",
        data={"application_name": "app1", "service_name": "service1"},
        files={"schema_file": ("schema.json", json.dumps(payload), "application/json")},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["version"] == 1
    assert os.path.exists(data["file_path"])

def test_upload_valid_yaml_schema():
    yaml_content = """
openapi: 3.0.0
info:
  title: Test API
  version: 1.0.0
paths: {}
"""
    response = client.post(
        "/schemas/upload",
        data={"application_name": "app1", "service_name": "service2"},
        files={"schema_file": ("schema.yaml", yaml_content, "application/x-yaml")},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["version"] == 1
    assert os.path.exists(data["file_path"])

def test_upload_invalid_schema_missing_openapi():
    invalid_schema = '{"info": {"title": "No OpenAPI"}, "paths": {}}'
    response = client.post(
        "/schemas/upload",
        data={"application_name": "app1", "service_name": "service3"},
        files={"schema_file": ("invalid.json", invalid_schema, "application/json")},
    )
    assert response.status_code == 400

def test_version_increment():
    payload = {
        "openapi": "3.0.0",
        "info": {"title": "API", "version": "1.0"},
        "paths": {},
    }
    # First upload
    r1 = client.post(
        "/schemas/upload",
        data={"application_name": "app2", "service_name": "service1"},
        files={"schema_file": ("schema.json", json.dumps(payload), "application/json")},
    )
    assert r1.status_code == 201
    assert r1.json()["version"] == 1

    # Second upload same app/service
    r2 = client.post(
        "/schemas/upload",
        data={"application_name": "app2", "service_name": "service1"},
        files={"schema_file": ("schema.json", json.dumps(payload), "application/json")},
    )
    assert r2.status_code == 201
    assert r2.json()["version"] == 2

def test_get_latest_schema_version():
    payload = {
        "openapi": "3.0.0",
        "info": {"title": "API", "version": "1.0"},
        "paths": {},
    }
    client.post(
        "/schemas/upload",
        data={"application_name": "app3", "service_name": "service1"},
        files={"schema_file": ("schema.json", json.dumps(payload), "application/json")},
    )
    r = client.get("/schemas/app3/service1/latest")
    assert r.status_code == 200
    data = r.json()
    assert data["version"] == 1

def test_list_versions():
    payload = {
        "openapi": "3.0.0",
        "info": {"title": "API", "version": "1.0"},
        "paths": {},
    }
    # Upload twice
    client.post(
        "/schemas/upload",
        data={"application_name": "app4", "service_name": "service1"},
        files={"schema_file": ("schema.json", json.dumps(payload), "application/json")},
    )
    client.post(
        "/schemas/upload",
        data={"application_name": "app4", "service_name": "service1"},
        files={"schema_file": ("schema.json", json.dumps(payload), "application/json")},
    )
    r = client.get("/schemas/app4/service1/versions")
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 2
    assert data[0]["version"] == 1
    assert data[1]["version"] == 2

def test_download_schema():
    payload = {
        "openapi": "3.0.0",
        "info": {"title": "API", "version": "1.0"},
        "paths": {},
    }
    upload_resp = client.post(
        "/schemas/upload",
        data={"application_name": "app5", "service_name": "service1"},
        files={"schema_file": ("schema.json", json.dumps(payload), "application/json")},
    )
    version = upload_resp.json()["version"]
    r = client.get(f"/schemas/app5/service1/download/{version}")
    assert r.status_code == 200
    assert r.headers["content-disposition"].startswith("attachment;")
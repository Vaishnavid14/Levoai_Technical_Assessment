import os
import json
import yaml
from fastapi import UploadFile
from jsonschema import validate, ValidationError, Draft7Validator


def parse_schema_file(filename: str, content: bytes) -> dict:
    try:
        if filename.lower().endswith((".yaml", ".yml")):
            return yaml.safe_load(content)
        else:
            return json.loads(content)
    except Exception as e:
        raise ValueError(f"Failed to parse schema file: {str(e)}")


def validate_json_schema(schema_json: dict) -> bool:
    try:
        Draft7Validator.check_schema(schema_json)
        return True
    except ValidationError as e:
        raise e


def save_schema_file(filename: str, content: bytes, application_name: str, service_name: str, version_number: int) -> str:
    ext = ".json"
    if filename.lower().endswith((".yaml", ".yml")):
        ext = os.path.splitext(filename)[1].lower()

    base_dir = os.path.join("schemas", application_name, service_name)
    os.makedirs(base_dir, exist_ok=True)
    file_path = os.path.join(base_dir, f"v{version_number}{ext}")

    with open(file_path, "wb") as f:
        f.write(content)

    return file_path

# Levo.ai Schema Versioning API

This is a FastAPI application for managing OpenAPI schema versioning by application and service. It allows you to upload your own OpenAPI schemas (JSON or YAML), automatically versions them, and provides endpoints to retrieve, list, and download specific schema versions.

---

## Application Overview

- **API Documentation & Testing UI:** Available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)  
  > Note: The root URL (`http://127.0.0.1:8000/`) does **not** serve the application or docs. Always use `/docs` to explore and test the API endpoints interactively.

- **Core Features:**
  - Upload OpenAPI schemas with associated `application_name` and `service_name`.
  - Automatic incremental versioning of schemas per application-service pair.
  - Retrieve the latest schema version metadata.
  - List all schema versions for an application-service.
  - Download a specific version of a schema file.
  - Schema validation to ensure OpenAPI compliance (detects presence of `openapi` or `swagger` fields).
  - Persistent storage of schema metadata in SQLite and schema files on disk.

---

## How to Use the API via Swagger UI

1. **Upload Schema via `/schemas/upload` endpoint**

   - Navigate to [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).
   - Find the POST `/schemas/upload` endpoint.
   - Click **Try it out**.
   - Fill in the form fields:
     - `application_name`: Your application name (e.g., `myapp`).
     - `service_name`: Optional, e.g., `orders` or leave empty if uploading an app-level schema.
     - `schema_file`: Click **Choose File** and select a valid OpenAPI schema file (JSON or YAML).
       - Example OpenAPI files you can use:
         - https://github.com/levoai/demo-apps/blob/main/crAPI/api-specs/openapi.json
         - https://github.com/levoai/demo-apps/blob/main/MalSchema/app/openapi.yaml
   - Click **Execute**.
   - You should receive a response containing the uploaded schema metadata, including the assigned version number.

2. **Retrieve Latest Schema Metadata**

   - Use the GET `/schemas/{application_name}/{service_name}/latest` endpoint.
   - Enter the `application_name` used during upload.
   - Enter the `service_name` if applicable.
   - Click **Execute**.
   - The response contains the latest schema version metadata.

3. **Download a Schema File**

   - Use the GET `/schemas/{application_name}/{service_name}/download/{version}` endpoint.
   - Fill in:
     - `application_name`
     - `service_name` (if applicable)
     - `version` number to download (use latest or any specific version)
   - Click **Execute**.
   - The schema file will be downloaded directly.

4. **Run Your Own Tests**

   - Upload multiple schema versions for the same application and service to see version numbers increment.
   - Retrieve older versions by specifying the version number in the download endpoint.
   - Upload invalid or malformed schemas to verify validation errors.

---

## Running the Application

1. Create and activate a Python virtual environment:

   ```bash
   python -m venv venv
   source venv/bin/activate   # Windows: .\venv\Scripts\activate

2. Install dependencies:


pip install fastapi uvicorn sqlalchemy pydantic PyYAML pytest httpx

3. Start the server:


uvicorn main:app --reload

4. Open your browser and access:


http://127.0.0.1:8000/docs

5. Running the Tests
Run tests from the project root directory:



pytest tests/test_main.py


Tests cover uploading, versioning, retrieving, listing, and downloading schemas, including validation checks.

Project Structure Overview


.
├── main.py                  # FastAPI app
├── levo_schema_versioning.db # SQLite database file (auto-created)
├── schemas/                 # Stored schema files by app/service/version
├── tests/
│   └── test_main.py         # Automated tests
├── venv/                    # Python virtual environment (optional)
└── README.md                # This documentation
Notes
Schema files saved under schemas/{application}/{service}/v{version}.json|yaml.
Versioning starts at 1 and increments per app-service pair.
Use /latest or /versions endpoints to discover available versions.
API expects multipart form data for uploads.
Feel free to reach out for additional help or extensions!
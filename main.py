import os
import json
import yaml
from datetime import datetime
from typing import List
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, DateTime, desc, UniqueConstraint
from sqlalchemy.orm import sessionmaker, declarative_base, relationship, Session

DATABASE_URL = "sqlite:///./levo_schema_versioning.db"
SCHEMA_STORAGE_DIR = "schemas"

os.makedirs(SCHEMA_STORAGE_DIR, exist_ok=True)

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

# Models
class Application(Base):
    __tablename__ = "applications"
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    services = relationship("Service", back_populates="application", cascade="all, delete-orphan")
    schemas = relationship("SchemaVersion", back_populates="application", cascade="all, delete-orphan")

class Service(Base):
    __tablename__ = "services"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False)
    application = relationship("Application", back_populates="services")
    schemas = relationship("SchemaVersion", back_populates="service", cascade="all, delete-orphan")
    __table_args__ = (UniqueConstraint("application_id", "name", name="_app_service_uc"),)

class SchemaVersion(Base):
    __tablename__ = "schema_versions"
    id = Column(Integer, primary_key=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False)
    service_id = Column(Integer, ForeignKey("services.id"), nullable=False)
    version = Column(Integer, nullable=False)
    file_path = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    application = relationship("Application", back_populates="schemas")
    service = relationship("Service", back_populates="schemas")
    __table_args__ = (UniqueConstraint("application_id", "service_id", "version", name="_app_service_version_uc"),)

Base.metadata.create_all(bind=engine)

# Pydantic Schemas
class SchemaVersionResponse(BaseModel):
    version: int
    created_at: datetime
    file_path: str
    class Config:
        orm_mode = True

# FastAPI app
app = FastAPI(title="Levo.ai Schema Versioning API")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def parse_openapi_schema(content: bytes, filename: str):
    try:
        data = json.loads(content)
        fmt = "json"
    except Exception:
        try:
            data = yaml.safe_load(content)
            fmt = "yaml"
        except Exception:
            raise HTTPException(status_code=400, detail=f"File '{filename}' is not valid JSON or YAML.")
    if not isinstance(data, dict) or ("openapi" not in data and "swagger" not in data):
        raise HTTPException(status_code=400, detail="Schema must contain 'openapi' or 'swagger' field.")
    return data, fmt

def save_schema_file(application: str, service: str, version: int, content: bytes, fmt: str) -> str:
    dir_path = os.path.join(SCHEMA_STORAGE_DIR, application, service)
    os.makedirs(dir_path, exist_ok=True)
    ext = "json" if fmt == "json" else "yaml"
    filename = f"v{version}.{ext}"
    file_path = os.path.join(dir_path, filename)
    with open(file_path, "wb") as f:
        f.write(content)
    return file_path

def get_next_version(db: Session, application_id: int, service_id: int) -> int:
    last_version = (
        db.query(SchemaVersion)
        .filter(SchemaVersion.application_id == application_id, SchemaVersion.service_id == service_id)
        .order_by(desc(SchemaVersion.version))
        .first()
    )
    return 1 if not last_version else last_version.version + 1

@app.post("/schemas/upload", status_code=201)
async def upload_schema(
    application_name: str = Form(...),
    service_name: str = Form(...),
    schema_file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    application_name = application_name.strip()
    service_name = service_name.strip()
    if not application_name:
        raise HTTPException(status_code=400, detail="application_name is required")
    if not service_name:
        raise HTTPException(status_code=400, detail="service_name is required")

    content = await schema_file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded schema file is empty")

    schema_data, fmt = parse_openapi_schema(content, schema_file.filename)

    app_obj = db.query(Application).filter(Application.name == application_name).first()
    if not app_obj:
        app_obj = Application(name=application_name)
        db.add(app_obj)
        db.commit()
        db.refresh(app_obj)

    service_obj = (
        db.query(Service)
        .filter(Service.application_id == app_obj.id, Service.name == service_name)
        .first()
    )
    if not service_obj:
        service_obj = Service(name=service_name, application_id=app_obj.id)
        db.add(service_obj)
        db.commit()
        db.refresh(service_obj)

    next_version = get_next_version(db, app_obj.id, service_obj.id)
    file_path = save_schema_file(application_name, service_name, next_version, content, fmt)

    schema_version = SchemaVersion(
        application_id=app_obj.id,
        service_id=service_obj.id,
        version=next_version,
        file_path=file_path,
        created_at=datetime.utcnow(),
    )
    db.add(schema_version)
    db.commit()
    db.refresh(schema_version)

    return {
        "application": application_name,
        "service": service_name,
        "version": next_version,
        "file_path": file_path,
        "created_at": schema_version.created_at,
    }

@app.get("/schemas/{application_name}/{service_name}/latest", response_model=SchemaVersionResponse)
def get_latest_schema(application_name: str, service_name: str, db: Session = Depends(get_db)):
    app_obj = db.query(Application).filter(Application.name == application_name).first()
    if not app_obj:
        raise HTTPException(status_code=404, detail="Application not found")

    service_obj = (
        db.query(Service).filter(Service.application_id == app_obj.id, Service.name == service_name).first()
    )
    if not service_obj:
        raise HTTPException(status_code=404, detail="Service not found")

    latest = (
        db.query(SchemaVersion)
        .filter(SchemaVersion.application_id == app_obj.id, SchemaVersion.service_id == service_obj.id)
        .order_by(desc(SchemaVersion.version))
        .first()
    )
    if not latest:
        raise HTTPException(status_code=404, detail="No schema versions found")

    return latest

@app.get("/schemas/{application_name}/{service_name}/versions", response_model=List[SchemaVersionResponse])
def list_schema_versions(application_name: str, service_name: str, db: Session = Depends(get_db)):
    app_obj = db.query(Application).filter(Application.name == application_name).first()
    if not app_obj:
        raise HTTPException(status_code=404, detail="Application not found")

    service_obj = (
        db.query(Service).filter(Service.application_id == app_obj.id, Service.name == service_name).first()
    )
    if not service_obj:
        raise HTTPException(status_code=404, detail="Service not found")

    versions = (
        db.query(SchemaVersion)
        .filter(SchemaVersion.application_id == app_obj.id, SchemaVersion.service_id == service_obj.id)
        .order_by(SchemaVersion.version)
        .all()
    )
    if not versions:
        raise HTTPException(status_code=404, detail="No schema versions found")

    return versions

@app.get("/schemas/{application_name}/{service_name}/download/{version}")
def download_schema_version(application_name: str, service_name: str, version: int, db: Session = Depends(get_db)):
    app_obj = db.query(Application).filter(Application.name == application_name).first()
    if not app_obj:
        raise HTTPException(status_code=404, detail="Application not found")

    service_obj = (
        db.query(Service).filter(Service.application_id == app_obj.id, Service.name == service_name).first()
    )
    if not service_obj:
        raise HTTPException(status_code=404, detail="Service not found")

    schema_version = (
        db.query(SchemaVersion)
        .filter(
            SchemaVersion.application_id == app_obj.id,
            SchemaVersion.service_id == service_obj.id,
            SchemaVersion.version == version,
        )
        .first()
    )
    if not schema_version:
        raise HTTPException(status_code=404, detail="Schema version not found")

    if not os.path.isfile(schema_version.file_path):
        raise HTTPException(status_code=500, detail="Schema file missing on server")

    ext = os.path.splitext(schema_version.file_path)[1].lower()
    media_type = "application/json" if ext == ".json" else "application/x-yaml"

    return FileResponse(schema_version.file_path, media_type=media_type, filename=os.path.basename(schema_version.file_path))
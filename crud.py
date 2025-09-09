from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import datetime

import models


def get_application_by_name(db: Session, name: str) -> Optional[models.Application]:
    return db.query(models.Application).filter(models.Application.name == name).first()


def create_application(db: Session, name: str) -> models.Application:
    db_app = models.Application(name=name)
    db.add(db_app)
    db.commit()
    db.refresh(db_app)
    return db_app


def get_service_by_name(db: Session, name: str, application_id: int) -> Optional[models.Service]:
    return (
        db.query(models.Service)
        .filter(models.Service.name == name, models.Service.application_id == application_id)
        .first()
    )


def create_service(db: Session, name: str, application_id: int) -> models.Service:
    db_service = models.Service(name=name, application_id=application_id)
    db.add(db_service)
    db.commit()
    db.refresh(db_service)
    return db_service


def get_latest_schema_version(db: Session, service_id: int) -> Optional[models.SchemaVersion]:
    return (
        db.query(models.SchemaVersion)
        .filter(models.SchemaVersion.service_id == service_id)
        .order_by(models.SchemaVersion.version_number.desc())
        .first()
    )


def create_schema_version(db: Session, service_id: int, version_number: int, file_path: str) -> models.SchemaVersion:
    schema_version = models.SchemaVersion(
        service_id=service_id,
        version_number=version_number,
        file_path=file_path,
        created_at=datetime.utcnow(),
    )
    db.add(schema_version)
    db.commit()
    db.refresh(schema_version)
    return schema_version


def list_schema_versions(db: Session, service_id: int) -> List[models.SchemaVersion]:
    return (
        db.query(models.SchemaVersion)
        .filter(models.SchemaVersion.service_id == service_id)
        .order_by(models.SchemaVersion.version_number.asc())
        .all()
    )

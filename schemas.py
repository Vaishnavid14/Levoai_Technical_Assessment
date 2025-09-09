from datetime import datetime
from typing import List
from pydantic import BaseModel


class SchemaUploadRequest(BaseModel):
    application_name: str
    service_name: str


class SchemaVersionResponse(BaseModel):
    version_number: int
    created_at: datetime
    file_path: str

    class Config:
        orm_mode = True


class SchemaListResponse(BaseModel):
    schemas: List[SchemaVersionResponse]

    class Config:
        orm_mode = True


class ApplicationResponse(BaseModel):
    name: str
    services: List[str]

    class Config:
        orm_mode = True


class ServiceResponse(BaseModel):
    name: str
    application_name: str

    class Config:
        orm_mode = True

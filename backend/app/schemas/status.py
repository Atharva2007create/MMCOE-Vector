from pydantic import BaseModel


class Health(BaseModel):
    status: str


class Readiness(Health):
    database_ready: bool


class ProjectStatus(Readiness):
    name: str
    version: str
    environment: str
    phase: int

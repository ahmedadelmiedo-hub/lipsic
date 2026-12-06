from datetime import datetime, timezone
from pydantic import BaseModel


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class JobRecord(BaseModel):
    id: str
    status: str
    progress: int = 0
    stage: str = "queued"
    script: str | None = None
    portrait_path: str
    audio_path: str
    output_path: str | None = None
    error: str | None = None
    created_at: str
    updated_at: str


class CharacterRecord(BaseModel):
    id: str
    name: str
    portrait_path: str
    created_at: str

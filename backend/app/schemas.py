from pydantic import BaseModel, ConfigDict

class SongBase(BaseModel):
    title: str
    artist: str | None = None

class SongCreate(SongBase):
    file_path: str

class SongRead(SongBase):
    id: int
    file_path: str

    model_config = ConfigDict(from_attributes=True)
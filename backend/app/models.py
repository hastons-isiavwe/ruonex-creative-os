from sqlalchemy import Column, Integer, String
from .db import Base

class Song(Base):
    __tablename__ = "songs"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True, nullable=False)
    artist = Column(String, nullable=True)
    file_path = Column(String, unique=True, nullable=False)
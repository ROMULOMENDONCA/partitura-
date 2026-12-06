"""Modelos: User, Song, Stem, Score."""
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db import Base

STEM_KINDS = ("vocals", "drums", "bass", "other")
STEM_LABELS = {"vocals": "Vocal", "drums": "Bateria", "bass": "Baixo", "other": "Outros"}


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    songs = relationship("Song", back_populates="owner")


class Song(Base):
    __tablename__ = "songs"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    original_filename = Column(String(255))
    file_path = Column(String(512))
    status = Column(String(20), default="pending")  # pending/processing/done/failed
    owner_id = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    owner = relationship("User", back_populates="songs")
    stems = relationship("Stem", back_populates="song", cascade="all, delete-orphan")


class Stem(Base):
    __tablename__ = "stems"
    id = Column(Integer, primary_key=True, index=True)
    song_id = Column(Integer, ForeignKey("songs.id"))
    kind = Column(String(20), nullable=False)  # vocals/drums/bass/other
    file_path = Column(String(512))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    song = relationship("Song", back_populates="stems")
    scores = relationship("Score", back_populates="stem", cascade="all, delete-orphan")

    @property
    def label(self):
        return STEM_LABELS.get(self.kind, self.kind)


class Score(Base):
    __tablename__ = "scores"
    id = Column(Integer, primary_key=True, index=True)
    stem_id = Column(Integer, ForeignKey("stems.id"))
    musicxml_path = Column(String(512))
    midi_path = Column(String(512))
    notes_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    stem = relationship("Stem", back_populates="scores")

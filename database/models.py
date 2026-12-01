"""SQLAlchemy ORM models."""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Text, Boolean,
    DateTime, ForeignKey, JSON
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    video_path = Column(String(1024), nullable=False)
    output_dir = Column(String(1024), nullable=True)
    duration = Column(Float, nullable=True)
    resolution = Column(String(32), nullable=True)
    file_size = Column(Integer, nullable=True)
    thumbnail_path = Column(String(1024), nullable=True)
    status = Column(String(64), default="new")  # new, transcribing, analyzing, ready, exported
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    transcript = relationship("Transcript", back_populates="project", uselist=False, cascade="all, delete-orphan")
    story_summary = relationship("StorySummary", back_populates="project", uselist=False, cascade="all, delete-orphan")
    clips = relationship("Clip", back_populates="project", cascade="all, delete-orphan", order_by="Clip.suspense_score.desc()")
    exports = relationship("ExportRecord", back_populates="project", cascade="all, delete-orphan")


class Transcript(Base):
    __tablename__ = "transcripts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    full_text = Column(Text, nullable=False)
    segments = Column(JSON, nullable=True)   # list of {start, end, text}
    language = Column(String(16), default="en")
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="transcript")


class StorySummary(Base):
    __tablename__ = "story_summaries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    main_characters = Column(JSON, nullable=True)
    relationships = Column(Text, nullable=True)
    main_conflict = Column(Text, nullable=True)
    secrets = Column(Text, nullable=True)
    progression = Column(Text, nullable=True)
    turning_points = Column(JSON, nullable=True)
    final_revelation = Column(Text, nullable=True)
    raw_summary = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="story_summary")


class Clip(Base):
    __tablename__ = "clips"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    clip_number = Column(Integer, nullable=False)
    title = Column(String(255), nullable=True)
    start_time = Column(Float, nullable=False)
    end_time = Column(Float, nullable=False)
    hook = Column(Text, nullable=True)
    story_context = Column(Text, nullable=True)
    selection_reason = Column(Text, nullable=True)
    transcript_excerpt = Column(Text, nullable=True)

    suspense_score = Column(Float, default=0)
    emotional_score = Column(Float, default=0)
    shock_score = Column(Float, default=0)
    curiosity_score = Column(Float, default=0)
    context_score = Column(Float, default=0)
    tiktok_score = Column(Float, default=0)
    overall_score = Column(Float, default=0)

    output_path = Column(String(1024), nullable=True)
    tiktok_path = Column(String(1024), nullable=True)
    subtitle_path = Column(String(1024), nullable=True)
    thumbnail_path = Column(String(1024), nullable=True)

    layout = Column(String(32), default="blur_bg")
    subtitle_style = Column(String(32), default="modern")
    is_selected = Column(Boolean, default=True)
    render_status = Column(String(32), default="pending")  # pending, rendering, done, error
    error_message = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    project = relationship("Project", back_populates="clips")


class ExportRecord(Base):
    __tablename__ = "export_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    export_path = Column(String(1024), nullable=False)
    export_type = Column(String(32), nullable=False)  # single, all, zip
    clip_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="exports")


class AppSettings(Base):
    __tablename__ = "app_settings"

    key = Column(String(128), primary_key=True)
    value = Column(Text, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

"""Data access layer."""
from pathlib import Path
from typing import Optional
from sqlalchemy.orm import Session
from database.models import Project, Transcript, StorySummary, Clip, ExportRecord, AppSettings
from database.database import get_session
from utils.logging import get_logger

log = get_logger("repository")


class ProjectRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(self, name: str, video_path: str, output_dir: str = None) -> Project:
        p = Project(name=name, video_path=video_path, output_dir=output_dir)
        self.session.add(p)
        self.session.commit()
        self.session.refresh(p)
        return p

    def get(self, project_id: int) -> Optional[Project]:
        return self.session.get(Project, project_id)

    def list_all(self) -> list[Project]:
        return self.session.query(Project).order_by(Project.created_at.desc()).all()

    def update_status(self, project_id: int, status: str):
        p = self.get(project_id)
        if p:
            p.status = status
            self.session.commit()

    def update_metadata(self, project_id: int, **kwargs):
        p = self.get(project_id)
        if p:
            for k, v in kwargs.items():
                setattr(p, k, v)
            self.session.commit()

    def delete(self, project_id: int):
        p = self.get(project_id)
        if p:
            self.session.delete(p)
            self.session.commit()

    def count(self) -> int:
        return self.session.query(Project).count()


class TranscriptRepository:
    def __init__(self, session: Session):
        self.session = session

    def save(self, project_id: int, full_text: str, segments: list) -> Transcript:
        existing = self.session.query(Transcript).filter_by(project_id=project_id).first()
        if existing:
            existing.full_text = full_text
            existing.segments = segments
            self.session.commit()
            return existing
        t = Transcript(project_id=project_id, full_text=full_text, segments=segments)
        self.session.add(t)
        self.session.commit()
        self.session.refresh(t)
        return t

    def get(self, project_id: int) -> Optional[Transcript]:
        return self.session.query(Transcript).filter_by(project_id=project_id).first()


class ClipRepository:
    def __init__(self, session: Session):
        self.session = session

    def save_many(self, project_id: int, clips_data: list[dict]) -> list[Clip]:
        # Remove old AI candidates for this project
        self.session.query(Clip).filter_by(project_id=project_id).delete()
        clips = []
        for i, d in enumerate(clips_data, 1):
            c = Clip(project_id=project_id, clip_number=i, **d)
            self.session.add(c)
            clips.append(c)
        self.session.commit()
        return clips

    def get_for_project(self, project_id: int) -> list[Clip]:
        return (
            self.session.query(Clip)
            .filter_by(project_id=project_id)
            .order_by(Clip.overall_score.desc())
            .all()
        )

    def update(self, clip_id: int, **kwargs):
        c = self.session.get(Clip, clip_id)
        if c:
            for k, v in kwargs.items():
                setattr(c, k, v)
            self.session.commit()

    def count(self) -> int:
        return self.session.query(Clip).count()


class StorySummaryRepository:
    def __init__(self, session: Session):
        self.session = session

    def get(self, project_id: int) -> Optional[StorySummary]:
        return self.session.query(StorySummary).filter_by(project_id=project_id).first()

    def save(self, project_id: int, data: dict) -> StorySummary:
        existing = self.get(project_id)
        if existing:
            for k, v in data.items():
                setattr(existing, k, v)
            self.session.commit()
            return existing
        ss = StorySummary(project_id=project_id, **data)
        self.session.add(ss)
        self.session.commit()
        self.session.refresh(ss)
        return ss


class SettingsRepository:
    def __init__(self, session: Session):
        self.session = session

    def get(self, key: str, default=None):
        row = self.session.get(AppSettings, key)
        return row.value if row else default

    def set(self, key: str, value: str):
        row = self.session.get(AppSettings, key)
        if row:
            row.value = value
        else:
            row = AppSettings(key=key, value=value)
            self.session.add(row)
        self.session.commit()

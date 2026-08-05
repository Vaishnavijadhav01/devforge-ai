from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.models import Project, User, ProjectStatus
from app.schemas.project import ProjectCreate, ProjectOut, ProjectListItem
from app.api.deps import get_current_user

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.post("", response_model=ProjectOut, status_code=201)
def create_project(payload: ProjectCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = Project(
        owner_id=user.id,
        name=payload.name,
        description=payload.description,
        requirement_text=payload.requirement_text,
        target_platform=payload.target_platform,
        preferred_language=payload.preferred_language,
        preferred_framework=payload.preferred_framework,
        database_choice=payload.database_choice,
        stack_mode=payload.stack_mode,
        status=ProjectStatus.DRAFT,
        state={},
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("", response_model=list[ProjectListItem])
def list_projects(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(Project).filter(Project.owner_id == user.id).order_by(Project.created_at.desc()).all()


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = _get_owned_project(db, project_id, user)
    return project


@router.delete("/{project_id}", status_code=204)
def delete_project(project_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = _get_owned_project(db, project_id, user)
    db.delete(project)
    db.commit()


def _get_owned_project(db: Session, project_id: str, user: User) -> Project:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(404, "Project not found")
    if project.owner_id != user.id and user.role != "ADMIN":
        raise HTTPException(403, "Not authorized to access this project")
    return project

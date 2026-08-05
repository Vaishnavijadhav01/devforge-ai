from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session

from app.db.database import get_db, SessionLocal
from app.models.models import Project, User, GeneratedFile, CodeReview, TestRun, AgentRun, ProjectStatus
from app.schemas.project import ApprovalRequest
from app.api.deps import get_current_user
from app.api.projects import _get_owned_project
from app.services.orchestrator import Orchestrator

router = APIRouter(prefix="/api/projects", tags=["workflow"])


def _run_in_background(project_id: str, coro_factory):
    """Runs an orchestrator stage with its own DB session, since the request's
    session is closed once the endpoint returns."""
    import asyncio

    async def runner():
        db = SessionLocal()
        try:
            project = db.query(Project).filter(Project.id == project_id).first()
            orch = Orchestrator(db)
            await coro_factory(orch, project)
        finally:
            db.close()

    asyncio.create_task(runner())


@router.post("/{project_id}/analyze", status_code=202)
def analyze(project_id: str, background_tasks: BackgroundTasks, db: Session = Depends(get_db),
            user: User = Depends(get_current_user)):
    project = _get_owned_project(db, project_id, user)
    project.status = ProjectStatus.ANALYZING
    db.commit()
    _run_in_background(project_id, lambda orch, p: orch.run_requirement_analysis(p))
    return {"status": "started", "stage": "requirement_analysis"}


@router.post("/{project_id}/approve")
def approve(project_id: str, payload: ApprovalRequest, background_tasks: BackgroundTasks,
            db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = _get_owned_project(db, project_id, user)

    if payload.decision == "reject":
        project.status = ProjectStatus.DRAFT
        db.commit()
        return {"status": "rejected", "stage": payload.stage}

    if payload.stage == "requirements":
        _run_in_background(project_id, lambda orch, p: orch.run_architecture(p))
        return {"status": "approved", "next_stage": "architecture"}

    if payload.stage == "architecture":
        _run_in_background(project_id, lambda orch, p: orch.run_full_pipeline(p))
        return {"status": "approved", "next_stage": "full_pipeline"}

    raise HTTPException(400, f"Unknown approval stage: {payload.stage}")


@router.post("/{project_id}/generate", status_code=202)
def generate(project_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = _get_owned_project(db, project_id, user)
    _run_in_background(project_id, lambda orch, p: orch.run_full_pipeline(p))
    return {"status": "started", "stage": "full_pipeline"}


@router.post("/{project_id}/review", status_code=202)
def review(project_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = _get_owned_project(db, project_id, user)
    _run_in_background(project_id, lambda orch, p: orch.run_code_review(p))
    return {"status": "started", "stage": "code_review"}


@router.post("/{project_id}/fix", status_code=202)
def fix(project_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = _get_owned_project(db, project_id, user)
    _run_in_background(project_id, lambda orch, p: orch.run_code_fixing_loop(p))
    return {"status": "started", "stage": "code_fixing"}


@router.post("/{project_id}/test", status_code=202)
def test(project_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = _get_owned_project(db, project_id, user)
    _run_in_background(project_id, lambda orch, p: orch.run_testing(p))
    return {"status": "started", "stage": "testing"}


@router.post("/{project_id}/execute", status_code=202)
def execute(project_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = _get_owned_project(db, project_id, user)
    _run_in_background(project_id, lambda orch, p: orch.run_sandbox_execution(p))
    return {"status": "started", "stage": "sandbox_execution"}


@router.get("/{project_id}/agent-runs")
def agent_runs(project_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _get_owned_project(db, project_id, user)
    rows = db.query(AgentRun).filter(AgentRun.project_id == project_id).order_by(AgentRun.started_at).all()
    return [
        {
            "id": r.id, "agent_name": r.agent_name, "status": r.status,
            "duration_ms": r.duration_ms, "error": r.error,
        } for r in rows
    ]


@router.get("/{project_id}/files")
def list_files(project_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _get_owned_project(db, project_id, user)
    rows = (
        db.query(GeneratedFile)
        .filter(GeneratedFile.project_id == project_id)
        .order_by(GeneratedFile.file_path, GeneratedFile.version.desc())
        .all()
    )
    seen = set()
    latest = []
    for r in rows:
        if r.file_path not in seen:
            seen.add(r.file_path)
            latest.append(r)
    return [
        {"id": f.id, "file_path": f.file_path, "file_type": f.file_type,
         "purpose": f.purpose, "version": f.version} for f in latest
    ]


@router.get("/{project_id}/files/{file_id}")
def get_file(project_id: str, file_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _get_owned_project(db, project_id, user)
    f = db.query(GeneratedFile).filter(GeneratedFile.id == file_id, GeneratedFile.project_id == project_id).first()
    if not f:
        raise HTTPException(404, "File not found")
    return {"id": f.id, "file_path": f.file_path, "content": f.content, "version": f.version}


@router.put("/{project_id}/files/{file_id}")
def update_file(project_id: str, file_id: str, payload: dict, db: Session = Depends(get_db),
                user: User = Depends(get_current_user)):
    _get_owned_project(db, project_id, user)
    f = db.query(GeneratedFile).filter(GeneratedFile.id == file_id, GeneratedFile.project_id == project_id).first()
    if not f:
        raise HTTPException(404, "File not found")
    new_version = GeneratedFile(
        project_id=project_id, file_path=f.file_path, file_type=f.file_type,
        purpose=f.purpose, content=payload.get("content", f.content), version=f.version + 1,
    )
    db.add(new_version)
    db.commit()
    db.refresh(new_version)
    return {"id": new_version.id, "version": new_version.version}


@router.get("/{project_id}/reviews")
def list_reviews(project_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _get_owned_project(db, project_id, user)
    rows = db.query(CodeReview).filter(CodeReview.project_id == project_id).order_by(CodeReview.created_at.desc()).all()
    return [
        {
            "id": r.id, "overall_score": r.overall_score, "quality_score": r.quality_score,
            "security_score": r.security_score, "performance_score": r.performance_score,
            "maintainability_score": r.maintainability_score, "issues": r.issues,
            "created_at": r.created_at,
        } for r in rows
    ]


@router.get("/{project_id}/tests")
def list_tests(project_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _get_owned_project(db, project_id, user)
    rows = db.query(TestRun).filter(TestRun.project_id == project_id).order_by(TestRun.created_at.desc()).all()
    return [
        {
            "id": r.id, "total_tests": r.total_tests, "passed": r.passed, "failed": r.failed,
            "skipped": r.skipped, "status": r.status, "execution_time_ms": r.execution_time_ms,
            "stdout": r.stdout, "stderr": r.stderr,
        } for r in rows
    ]


@router.get("/{project_id}/reports")
def get_report(project_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = _get_owned_project(db, project_id, user)
    report = (project.state or {}).get("final_report")
    if not report:
        raise HTTPException(404, "Final report not yet generated")
    return {"report_markdown": report}

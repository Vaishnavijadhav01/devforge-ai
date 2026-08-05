"""
Agent orchestration layer.

Implements the shared-state, sequential state machine described in the spec:

  Requirement Analysis -> [approval] -> Architecture -> Database Design ->
  API Design -> Planning -> Code Generation -> Code Review -> Code Fixing
  (<=3 iterations) -> Testing -> Sandbox Execution -> Final Review

Each step:
  - creates an AgentRun row (PENDING -> RUNNING -> COMPLETED/FAILED)
  - writes its structured output into Project.state
  - broadcasts progress over the project's WebSocket channel

This module intentionally does NOT sit inside FastAPI route handlers -- routes
call into ProjectService, which calls into this orchestrator.
"""
import time
from datetime import datetime

from sqlalchemy.orm import Session

from app.models.models import Project, AgentRun, GeneratedFile, CodeReview, TestRun, ProjectStatus
from app.services.llm_provider import get_llm_provider
from app.agents.agents import (
    RequirementAnalysisAgent, ArchitectureAgent, DatabaseDesignAgent, ApiDesignAgent,
    PlanningAgent, CodeGenerationAgent, CodeReviewAgent, CodeFixingAgent, TestingAgent,
    FinalReviewAgent,
)
from app.sandbox.executor import run_tests_in_sandbox
from app.ws.manager import manager

MAX_FIX_ITERATIONS = 3


class Orchestrator:
    def __init__(self, db: Session):
        self.db = db
        self.llm = get_llm_provider()

    async def _emit(self, project_id: str, agent: str, status: str, extra: dict | None = None):
        await manager.broadcast(project_id, {
            "type": "agent_progress",
            "agent": agent,
            "status": status,
            **(extra or {}),
        })

    def _start_run(self, project_id: str, agent_name: str) -> AgentRun:
        run = AgentRun(project_id=project_id, agent_name=agent_name, status="RUNNING",
                        started_at=datetime.utcnow())
        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)
        return run

    def _finish_run(self, run: AgentRun, output: dict | None = None, error: str | None = None):
        run.completed_at = datetime.utcnow()
        run.duration_ms = int((run.completed_at - run.started_at).total_seconds() * 1000)
        run.status = "FAILED" if error else "COMPLETED"
        run.output = output
        run.error = error
        self.db.commit()

    def _set_status(self, project: Project, status: ProjectStatus):
        project.status = status
        project.updated_at = datetime.utcnow()
        self.db.commit()

    # ---- Stage 1: Requirement Analysis ----
    async def run_requirement_analysis(self, project: Project):
        agent = RequirementAnalysisAgent()
        run = self._start_run(project.id, agent.name)
        await self._emit(project.id, agent.name, "RUNNING")
        try:
            result = await agent.run(self.llm, project.requirement_text, {
                "name": project.name,
                "target_platform": project.target_platform,
                "preferred_language": project.preferred_language,
                "preferred_framework": project.preferred_framework,
            })
            state = dict(project.state or {})
            state["requirements_analysis"] = result.model_dump()
            project.state = state
            self._set_status(project, ProjectStatus.AWAITING_APPROVAL)
            self._finish_run(run, output=result.model_dump())
            await self._emit(project.id, agent.name, "COMPLETED", {"output": result.model_dump()})
        except Exception as e:
            self._finish_run(run, error=str(e))
            self._set_status(project, ProjectStatus.FAILED)
            await self._emit(project.id, agent.name, "FAILED", {"error": str(e)})
            raise

    # ---- Stage 2: Architecture ----
    async def run_architecture(self, project: Project):
        agent = ArchitectureAgent()
        run = self._start_run(project.id, agent.name)
        await self._emit(project.id, agent.name, "RUNNING")
        try:
            result = await agent.run(self.llm, project.state["requirements_analysis"])
            state = dict(project.state or {})
            state["architecture"] = result.model_dump()
            project.state = state
            self._set_status(project, ProjectStatus.ARCHITECTING)
            self._finish_run(run, output=result.model_dump())
            await self._emit(project.id, agent.name, "COMPLETED", {"output": result.model_dump()})
        except Exception as e:
            self._finish_run(run, error=str(e))
            await self._emit(project.id, agent.name, "FAILED", {"error": str(e)})
            raise

    # ---- Stage 3: Database Design ----
    async def run_database_design(self, project: Project):
        agent = DatabaseDesignAgent()
        run = self._start_run(project.id, agent.name)
        await self._emit(project.id, agent.name, "RUNNING")
        try:
            result = await agent.run(self.llm, project.state["requirements_analysis"], project.state["architecture"])
            state = dict(project.state or {})
            state["database_schema"] = result.model_dump()
            project.state = state
            self.db.commit()
            self._finish_run(run, output=result.model_dump())
            await self._emit(project.id, agent.name, "COMPLETED", {"output": result.model_dump()})
        except Exception as e:
            self._finish_run(run, error=str(e))
            await self._emit(project.id, agent.name, "FAILED", {"error": str(e)})
            raise

    # ---- Stage 4: API Design ----
    async def run_api_design(self, project: Project):
        agent = ApiDesignAgent()
        run = self._start_run(project.id, agent.name)
        await self._emit(project.id, agent.name, "RUNNING")
        try:
            result = await agent.run(self.llm, project.state["architecture"], project.state["database_schema"])
            state = dict(project.state or {})
            state["api_design"] = result.model_dump()
            project.state = state
            self.db.commit()
            self._finish_run(run, output=result.model_dump())
            await self._emit(project.id, agent.name, "COMPLETED", {"output": result.model_dump()})
        except Exception as e:
            self._finish_run(run, error=str(e))
            await self._emit(project.id, agent.name, "FAILED", {"error": str(e)})
            raise

    # ---- Stage 5: Planning ----
    async def run_planning(self, project: Project):
        agent = PlanningAgent()
        run = self._start_run(project.id, agent.name)
        await self._emit(project.id, agent.name, "RUNNING")
        try:
            result = await agent.run(
                self.llm, project.state["requirements_analysis"],
                project.state["architecture"], project.state["api_design"],
            )
            state = dict(project.state or {})
            state["implementation_plan"] = result.model_dump()
            project.state = state
            self._set_status(project, ProjectStatus.PLANNING)
            self._finish_run(run, output=result.model_dump())
            await self._emit(project.id, agent.name, "COMPLETED", {"output": result.model_dump()})
        except Exception as e:
            self._finish_run(run, error=str(e))
            await self._emit(project.id, agent.name, "FAILED", {"error": str(e)})
            raise

    # ---- Stage 6: Code Generation (incremental, file by file) ----
    async def run_code_generation(self, project: Project):
        agent = CodeGenerationAgent()
        run = self._start_run(project.id, agent.name)
        self._set_status(project, ProjectStatus.GENERATING)
        await self._emit(project.id, agent.name, "RUNNING")
        try:
            tasks = project.state["implementation_plan"]["tasks"]
            architecture = project.state["architecture"]
            database_schema = project.state["database_schema"]
            api_design = project.state["api_design"]

            generated_paths: list[str] = []
            for i, task in enumerate(tasks):
                spec = await agent.generate_file(
                    self.llm, task, architecture, database_schema, api_design, generated_paths,
                )
                file_row = GeneratedFile(
                    project_id=project.id,
                    file_path=spec.file_path,
                    file_type=spec.file_type,
                    purpose=spec.purpose,
                    content=spec.code,
                    version=1,
                )
                self.db.add(file_row)
                self.db.commit()
                generated_paths.append(spec.file_path)
                await self._emit(project.id, agent.name, "RUNNING", {
                    "progress": int(((i + 1) / max(len(tasks), 1)) * 100),
                    "current_file": spec.file_path,
                })

            self._finish_run(run, output={"files_generated": generated_paths})
            await self._emit(project.id, agent.name, "COMPLETED", {"files_generated": generated_paths})
        except Exception as e:
            self._finish_run(run, error=str(e))
            self._set_status(project, ProjectStatus.FAILED)
            await self._emit(project.id, agent.name, "FAILED", {"error": str(e)})
            raise

    def _all_files(self, project_id: str) -> list[dict]:
        rows = self.db.query(GeneratedFile).filter(GeneratedFile.project_id == project_id).all()
        return [{"file_path": r.file_path, "content": r.content, "id": r.id} for r in rows]

    # ---- Stage 7: Code Review ----
    async def run_code_review(self, project: Project) -> dict:
        agent = CodeReviewAgent()
        run = self._start_run(project.id, agent.name)
        self._set_status(project, ProjectStatus.REVIEWING)
        await self._emit(project.id, agent.name, "RUNNING")
        try:
            files = self._all_files(project.id)
            result = await agent.run(self.llm, files)
            review = CodeReview(
                project_id=project.id,
                overall_score=result.overall_score,
                quality_score=result.code_quality,
                security_score=result.security,
                performance_score=result.performance,
                maintainability_score=result.maintainability,
                issues=[i.model_dump() for i in result.issues],
            )
            self.db.add(review)
            self.db.commit()
            self._finish_run(run, output=result.model_dump())
            await self._emit(project.id, agent.name, "COMPLETED", {"output": result.model_dump()})
            return result.model_dump()
        except Exception as e:
            self._finish_run(run, error=str(e))
            await self._emit(project.id, agent.name, "FAILED", {"error": str(e)})
            raise

    # ---- Stage 8: Code Fixing loop (max 3 iterations) ----
    async def run_code_fixing_loop(self, project: Project):
        agent = CodeFixingAgent()
        self._set_status(project, ProjectStatus.FIXING)

        for iteration in range(1, MAX_FIX_ITERATIONS + 1):
            latest_review = (
                self.db.query(CodeReview)
                .filter(CodeReview.project_id == project.id)
                .order_by(CodeReview.created_at.desc())
                .first()
            )
            if not latest_review:
                break
            critical_and_high = [
                i for i in (latest_review.issues or [])
                if i.get("severity") in ("CRITICAL", "HIGH")
            ]
            if not critical_and_high:
                break

            run = self._start_run(project.id, f"code_fixing_iter_{iteration}")
            await self._emit(project.id, "code_fixing", "RUNNING", {"iteration": iteration})

            by_file: dict[str, list[dict]] = {}
            for issue in critical_and_high:
                by_file.setdefault(issue["file"], []).append(issue)

            fixed_files = []
            for file_path, issues in by_file.items():
                file_row = (
                    self.db.query(GeneratedFile)
                    .filter(GeneratedFile.project_id == project.id, GeneratedFile.file_path == file_path)
                    .order_by(GeneratedFile.version.desc())
                    .first()
                )
                if not file_row:
                    continue
                new_content = await agent.fix_file(self.llm, file_row.content, file_path, issues)
                # never overwrite -- create a new version row
                new_version = GeneratedFile(
                    project_id=project.id,
                    file_path=file_path,
                    file_type=file_row.file_type,
                    purpose=file_row.purpose,
                    content=new_content,
                    version=file_row.version + 1,
                )
                self.db.add(new_version)
                self.db.commit()
                fixed_files.append(file_path)

            self._finish_run(run, output={"fixed_files": fixed_files})
            await self._emit(project.id, "code_fixing", "COMPLETED", {"iteration": iteration, "fixed_files": fixed_files})

            # re-review
            await self.run_code_review(project)

    # ---- Stage 9: Testing ----
    async def run_testing(self, project: Project):
        agent = TestingAgent()
        run = self._start_run(project.id, agent.name)
        self._set_status(project, ProjectStatus.TESTING)
        await self._emit(project.id, agent.name, "RUNNING")
        try:
            files = self._all_files(project.id)
            result = await agent.run(self.llm, project.state["requirements_analysis"], files)
            for tc in result.test_cases:
                self.db.add(GeneratedFile(
                    project_id=project.id, file_path=tc.file_path, file_type="test",
                    purpose=f"{tc.kind} test: {tc.name}", content=tc.code, version=1,
                ))
            self.db.commit()
            self._finish_run(run, output=result.model_dump())
            await self._emit(project.id, agent.name, "COMPLETED", {"output": result.model_dump()})
        except Exception as e:
            self._finish_run(run, error=str(e))
            await self._emit(project.id, agent.name, "FAILED", {"error": str(e)})
            raise

    # ---- Stage 10: Sandbox Execution ----
    async def run_sandbox_execution(self, project: Project):
        run = self._start_run(project.id, "sandbox_execution")
        await self._emit(project.id, "sandbox_execution", "RUNNING")
        try:
            files = self._all_files(project.id)
            result = await run_tests_in_sandbox(files)
            test_run = TestRun(
                project_id=project.id,
                total_tests=result["total_tests"],
                passed=result["passed"],
                failed=result["failed"],
                skipped=result["skipped"],
                stdout=result["stdout"],
                stderr=result["stderr"],
                exit_code=result["exit_code"],
                execution_time_ms=result["execution_time_ms"],
                status=result["status"],
            )
            self.db.add(test_run)
            self.db.commit()
            self._finish_run(run, output=result)
            await self._emit(project.id, "sandbox_execution", "COMPLETED", {"output": result})
        except Exception as e:
            self._finish_run(run, error=str(e))
            await self._emit(project.id, "sandbox_execution", "FAILED", {"error": str(e)})
            raise

    # ---- Stage 11: Final Review ----
    async def run_final_review(self, project: Project):
        agent = FinalReviewAgent()
        run = self._start_run(project.id, agent.name)
        await self._emit(project.id, agent.name, "RUNNING")
        try:
            report_md = await agent.run(self.llm, project.state)
            state = dict(project.state or {})
            state["final_report"] = report_md
            project.state = state
            self._set_status(project, ProjectStatus.DONE)
            self._finish_run(run, output={"report_length": len(report_md)})
            await self._emit(project.id, agent.name, "COMPLETED", {})
            await self._emit(project.id, "workflow", "DONE", {})
        except Exception as e:
            self._finish_run(run, error=str(e))
            await self._emit(project.id, agent.name, "FAILED", {"error": str(e)})
            raise

    # ---- Full pipeline runner (post-architecture-approval) ----
    async def run_full_pipeline(self, project: Project):
        await self.run_database_design(project)
        await self.run_api_design(project)
        await self.run_planning(project)
        await self.run_code_generation(project)
        await self.run_code_review(project)
        await self.run_code_fixing_loop(project)
        await self.run_testing(project)
        await self.run_sandbox_execution(project)
        await self.run_final_review(project)

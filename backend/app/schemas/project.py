from pydantic import BaseModel, Field
from datetime import datetime


class ProjectCreate(BaseModel):
    name: str
    description: str | None = None
    requirement_text: str = Field(min_length=10)
    target_platform: str | None = "web"
    preferred_language: str | None = None
    preferred_framework: str | None = None
    database_choice: str | None = None
    stack_mode: str = "AI_RECOMMENDED"


class ProjectOut(BaseModel):
    id: str
    name: str
    description: str | None
    requirement_text: str
    status: str
    state: dict
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ProjectListItem(BaseModel):
    id: str
    name: str
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class ApprovalRequest(BaseModel):
    stage: str  # "requirements" | "architecture" | "review"
    decision: str  # "approve" | "reject" | "request_changes"
    comments: str | None = None


# ---- Structured agent output schemas (used to force structured LLM output) ----

class RequirementAnalysis(BaseModel):
    project_overview: str
    functional_requirements: list[str]
    non_functional_requirements: list[str]
    user_roles: list[str]
    user_stories: list[str]
    acceptance_criteria: list[str]
    constraints: list[str]
    assumptions: list[str]
    required_features: list[str]
    missing_information: list[str]
    clarifying_questions: list[str]
    is_sufficiently_clear: bool


class ArchitectureDesign(BaseModel):
    system_architecture_summary: str
    frontend_architecture: str
    backend_architecture: str
    database_architecture: str
    authentication_architecture: str
    api_architecture: str
    external_services: list[str]
    technology_stack: dict
    scalability_considerations: list[str]
    mermaid_diagram: str


class DatabaseDesign(BaseModel):
    mermaid_er_diagram: str
    tables: list[dict]
    sqlalchemy_models_code: str
    migration_notes: str


class ApiEndpoint(BaseModel):
    method: str
    path: str
    description: str
    request_body: dict | None = None
    response_body: dict | None = None
    auth_required: bool = True
    error_responses: list[dict] = []


class ApiDesign(BaseModel):
    endpoints: list[ApiEndpoint]
    openapi_notes: str


class PlanTask(BaseModel):
    task_id: str
    title: str
    description: str
    phase: str
    priority: str
    dependencies: list[str] = []
    complexity: str
    status: str = "TODO"


class ImplementationPlan(BaseModel):
    tasks: list[PlanTask]


class GeneratedFileSpec(BaseModel):
    file_path: str
    file_type: str
    purpose: str
    dependencies: list[str] = []
    code: str


class ReviewIssue(BaseModel):
    file: str
    line: int | None = None
    severity: str  # CRITICAL, HIGH, MEDIUM, LOW
    category: str  # quality, bug, security, performance
    description: str
    why_it_matters: str
    suggested_fix: str


class CodeReviewResult(BaseModel):
    overall_score: int
    code_quality: int
    security: int
    performance: int
    maintainability: int
    issues: list[ReviewIssue]


class TestCase(BaseModel):
    name: str
    kind: str  # unit, integration, api, edge_case, negative
    file_path: str
    code: str


class TestSuite(BaseModel):
    test_cases: list[TestCase]


class FinalReport(BaseModel):
    summary_markdown: str

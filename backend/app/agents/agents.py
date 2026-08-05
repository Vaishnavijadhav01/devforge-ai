"""
Each agent reads the relevant slice of ProjectState and returns a structured
output. Agents never mutate state directly -- the orchestrator owns that.
"""
import json

from app.agents.base import load_prompt
from app.schemas.project import (
    RequirementAnalysis, ArchitectureDesign, DatabaseDesign, ApiDesign,
    ImplementationPlan, GeneratedFileSpec, CodeReviewResult, TestSuite,
)
from app.services.llm_provider import LLMProvider


class RequirementAnalysisAgent:
    name = "requirement_analysis"

    async def run(self, llm: LLMProvider, requirement_text: str, project_meta: dict) -> RequirementAnalysis:
        system = load_prompt("requirement_analysis")
        prompt = (
            f"Project name: {project_meta.get('name')}\n"
            f"Target platform: {project_meta.get('target_platform')}\n"
            f"Preferred language/framework: {project_meta.get('preferred_language')} / "
            f"{project_meta.get('preferred_framework')}\n\n"
            f"User requirement:\n{requirement_text}"
        )
        return await llm.structured_output(system, prompt, RequirementAnalysis)


class ArchitectureAgent:
    name = "architecture"

    async def run(self, llm: LLMProvider, requirement_analysis: dict) -> ArchitectureDesign:
        system = load_prompt("architecture")
        prompt = f"Requirement analysis:\n{json.dumps(requirement_analysis, indent=2)}"
        return await llm.structured_output(system, prompt, ArchitectureDesign, max_tokens=4096)


class DatabaseDesignAgent:
    name = "database_design"

    async def run(self, llm: LLMProvider, requirement_analysis: dict, architecture: dict) -> DatabaseDesign:
        system = load_prompt("database_design")
        prompt = (
            f"Requirement analysis:\n{json.dumps(requirement_analysis, indent=2)}\n\n"
            f"Architecture:\n{json.dumps(architecture, indent=2)}"
        )
        return await llm.structured_output(system, prompt, DatabaseDesign, max_tokens=4096)


class ApiDesignAgent:
    name = "api_design"

    async def run(self, llm: LLMProvider, architecture: dict, database_design: dict) -> ApiDesign:
        system = load_prompt("api_design")
        prompt = (
            f"Architecture:\n{json.dumps(architecture, indent=2)}\n\n"
            f"Database design:\n{json.dumps(database_design, indent=2)}"
        )
        return await llm.structured_output(system, prompt, ApiDesign, max_tokens=4096)


class PlanningAgent:
    name = "planning"

    async def run(self, llm: LLMProvider, requirement_analysis: dict, architecture: dict, api_design: dict) -> ImplementationPlan:
        system = load_prompt("planning")
        prompt = (
            f"Requirement analysis:\n{json.dumps(requirement_analysis, indent=2)}\n\n"
            f"Architecture:\n{json.dumps(architecture, indent=2)}\n\n"
            f"API design:\n{json.dumps(api_design, indent=2)}"
        )
        return await llm.structured_output(system, prompt, ImplementationPlan, max_tokens=4096)


class CodeGenerationAgent:
    name = "code_generation"

    async def generate_file(
        self, llm: LLMProvider, task: dict, architecture: dict, database_design: dict,
        api_design: dict, existing_file_paths: list[str],
    ) -> GeneratedFileSpec:
        system = load_prompt("code_generation")
        prompt = (
            f"Task:\n{json.dumps(task, indent=2)}\n\n"
            f"Architecture:\n{json.dumps(architecture, indent=2)}\n\n"
            f"Database design (models code):\n{database_design.get('sqlalchemy_models_code', '')}\n\n"
            f"API design:\n{json.dumps(api_design, indent=2)}\n\n"
            f"Files already generated: {existing_file_paths}\n\n"
            "Generate exactly ONE file that best accomplishes this task."
        )
        return await llm.structured_output(system, prompt, GeneratedFileSpec, max_tokens=4096)


class CodeReviewAgent:
    name = "code_review"

    async def run(self, llm: LLMProvider, files: list[dict]) -> CodeReviewResult:
        system = load_prompt("code_review")
        files_summary = [
            {"file_path": f["file_path"], "content": f["content"][:4000]} for f in files
        ]
        prompt = f"Project files:\n{json.dumps(files_summary, indent=2)}"
        return await llm.structured_output(system, prompt, CodeReviewResult, max_tokens=4096)


class CodeFixingAgent:
    name = "code_fixing"

    async def fix_file(self, llm: LLMProvider, file_content: str, file_path: str, issues: list[dict]) -> str:
        system = load_prompt("code_fixing")
        prompt = (
            f"File path: {file_path}\n\n"
            f"Current content:\n{file_content}\n\n"
            f"Issues to fix:\n{json.dumps(issues, indent=2)}\n\n"
            "Respond with ONLY the full corrected file content, no explanations, no markdown fences."
        )
        raw = await llm.generate(system, prompt, max_tokens=4096)
        return raw.strip().strip("`")


class TestingAgent:
    name = "testing"

    async def run(self, llm: LLMProvider, requirement_analysis: dict, files: list[dict]) -> TestSuite:
        system = load_prompt("testing")
        files_summary = [{"file_path": f["file_path"]} for f in files]
        prompt = (
            f"Requirement analysis:\n{json.dumps(requirement_analysis, indent=2)}\n\n"
            f"Generated files (paths only):\n{json.dumps(files_summary, indent=2)}\n\n"
            "Key file contents:\n" +
            "\n\n".join(f"### {f['file_path']}\n{f['content'][:2000]}" for f in files[:8])
        )
        return await llm.structured_output(system, prompt, TestSuite, max_tokens=4096)


class FinalReviewAgent:
    name = "final_review"

    async def run(self, llm: LLMProvider, state: dict) -> str:
        system = load_prompt("final_review")
        prompt = f"Full project state:\n{json.dumps(state, indent=2, default=str)[:12000]}"
        return await llm.generate(system, prompt, max_tokens=4096)

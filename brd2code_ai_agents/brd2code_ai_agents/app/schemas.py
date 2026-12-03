from typing import Literal
from pydantic import BaseModel, Field

RequirementType = Literal["functional", "business_rule", "input", "output", "constraint", "assumption"]
IssueType = Literal["ambiguity", "missing_information", "conflict"]
TestCategory = Literal["normal", "boundary", "invalid_input", "business_rule"]

class BRDSection(BaseModel):
    section_id: str
    heading: str | None = None
    level: int
    start_line: int
    end_line: int
    text: str

class ParsedBRD(BaseModel):
    brd_id: str
    file_name: str
    content_sha256: str
    word_count: int
    title: str | None
    sections: list[BRDSection]
    has_interface_section: bool
    content: str

class SourceRef(BaseModel):
    section_id: str
    source_quote: str = Field(min_length=3, max_length=500)

class LLMRequirement(BaseModel):
    type: RequirementType
    statement: str = Field(min_length=5)
    acceptance_criteria: list[str] = []
    sources: list[SourceRef] = Field(min_length=1)

class Requirement(BaseModel):
    requirement_id: str = Field(pattern=r"^REQ-\d{3}$")
    type: RequirementType
    statement: str = Field(min_length=5)
    acceptance_criteria: list[str] = []
    sources: list[SourceRef] = Field(min_length=1)
    traceability: Literal["verified", "unverified"] = "unverified"

class Parameter(BaseModel):
    name: str
    type: str
    description: str | None = None

class FunctionSpec(BaseModel):
    name: str = Field(pattern=r"^[a-z_][a-z0-9_]*$")
    parameters: list[Parameter]
    return_type: str
    raises: list[str] = []

class InterfaceSpec(BaseModel):
    module: Literal["solution"] = "solution"
    functions: list[FunctionSpec] = Field(min_length=1)

class LLMIssue(BaseModel):
    type: IssueType
    severity: Literal["blocking", "warning"]
    description: str
    sources: list[SourceRef] = []

class Issue(BaseModel):
    issue_id: str
    type: IssueType
    severity: Literal["blocking", "warning"]
    description: str
    related_requirement_ids: list[str] = []
    sources: list[SourceRef] = []

class LLMRequirementSet(BaseModel):
    requirements: list[LLMRequirement] = Field(min_length=1)
    interface: InterfaceSpec | None
    issues: list[LLMIssue] = []

class RequirementSet(BaseModel):
    run_id: str
    requirements: list[Requirement]
    interface: InterfaceSpec | None
    issues: list[Issue] = []

class FunctionMapping(BaseModel):
    function_name: str
    requirement_ids: list[str] = Field(min_length=1)

class UnimplementedRequirement(BaseModel):
    requirement_id: str
    reason: str

class CodeGenerationResult(BaseModel):
    source_code: str
    function_mappings: list[FunctionMapping]
    unimplemented: list[UnimplementedRequirement] = []
    assumptions: list[str] = []
    summary: str = Field(max_length=1000)

class TestCase(BaseModel):
    name: str = Field(pattern=r"^test_[a-z0-9_]+$")
    requirement_ids: list[str] = Field(min_length=1)
    category: TestCategory
    description: str
    code: str

class TestSuite(BaseModel):
    tests: list[TestCase] = Field(min_length=1)
    untestable: list[UnimplementedRequirement] = []

class TestOutcome(BaseModel):
    test_name: str
    outcome: Literal["passed", "failed", "error", "skipped"]
    duration_seconds: float = 0.0
    message: str | None = None

class ExecutionResult(BaseModel):
    status: Literal["ok", "timeout", "crashed", "report_missing", "rejected", "not_run"]
    exit_code: int | None = None
    duration_seconds: float = 0.0
    stdout: str = ""
    stderr: str = ""
    outcomes: list[TestOutcome] = []
    totals: dict[str, int] = {}

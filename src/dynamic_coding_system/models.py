"""Pydantic models for structured outputs in the dynamic coding system."""

from pydantic import BaseModel, Field, field_validator
from typing import List, Optional
from enum import Enum


class Priority(str, Enum):
    """Module priority levels for build ordering."""
    CRITICAL = "critical"  # models, database
    HIGH = "high"          # services
    MEDIUM = "medium"      # api, controllers
    LOW = "low"            # utils, helpers


class ModuleType(str, Enum):
    """Types of code modules."""
    MODEL = "model"
    SERVICE = "service"
    API = "api"
    UTILITY = "utility"
    DATABASE = "database"
    CONFIG = "config"
    MAIN = "main"


class CodeFile(BaseModel):
    """Specification for a single code file/module.

    This model defines what should be included in each Python module,
    including its purpose, classes, functions, and dependencies.
    """

    filename: str = Field(
        ...,
        description="File name with path, e.g., 'models/user.py'"
    )
    module_type: ModuleType = Field(
        ...,
        description="Type of module (model, service, api, etc.)"
    )
    purpose: str = Field(
        ...,
        description="Purpose and responsibility of this module"
    )
    classes: List[str] = Field(
        default_factory=list,
        description="List of class names to implement"
    )
    functions: List[str] = Field(
        default_factory=list,
        description="List of function names to implement"
    )
    dependencies: List[str] = Field(
        default_factory=list,
        description="List of other module file paths this depends on"
    )
    imports: List[str] = Field(
        default_factory=list,
        description="Required external packages (e.g., ['fastapi', 'sqlalchemy'])"
    )
    priority: Priority = Field(
        default=Priority.MEDIUM,
        description="Build priority (models should be CRITICAL, utils can be LOW)"
    )
    estimated_lines: int = Field(
        default=100,
        ge=1,
        le=1000,
        description="Estimated lines of code"
    )
    requires_unit_test: bool = Field(
        default=True,
        description="Whether this module needs unit tests"
    )

    @field_validator('filename')
    @classmethod
    def validate_filename(cls, v: str) -> str:
        """Validate that filename is a valid Python file path."""
        if not v.endswith('.py'):
            raise ValueError("Filename must end with .py")
        if '..' in v or v.startswith('/'):
            raise ValueError("File path cannot contain '..' or start with '/'")
        return v

    @field_validator('dependencies')
    @classmethod
    def validate_dependencies(cls, v: List[str]) -> List[str]:
        """Validate dependency file paths."""
        for dep in v:
            if not dep.endswith('.py'):
                raise ValueError(f"Dependency '{dep}' must end with .py")
        return v


class SystemArchitecture(BaseModel):
    """Complete system architecture design.

    This model represents the entire system architecture that will be built,
    including all modules, their relationships, and external dependencies.
    """

    project_name: str = Field(
        ...,
        description="Name of the project"
    )
    description: str = Field(
        ...,
        description="Brief description of what this system does"
    )
    architecture_pattern: str = Field(
        default="layered",
        description="Architecture pattern (e.g., 'layered', 'microservices', 'mvc')"
    )
    modules: List[CodeFile] = Field(
        ...,
        min_length=1,
        description="List of all code modules to be generated"
    )
    python_version: str = Field(
        default="3.11",
        description="Target Python version"
    )
    external_dependencies: List[str] = Field(
        default_factory=list,
        description="External packages required (e.g., ['fastapi', 'pydantic'])"
    )

    @field_validator('modules')
    @classmethod
    def validate_no_duplicate_filenames(cls, v: List[CodeFile]) -> List[CodeFile]:
        """Ensure no duplicate module filenames."""
        filenames = [m.filename for m in v]
        if len(filenames) != len(set(filenames)):
            duplicates = [f for f in filenames if filenames.count(f) > 1]
            raise ValueError(f"Duplicate filenames found: {duplicates}")
        return v

    @field_validator('modules')
    @classmethod
    def validate_dependencies_exist(cls, v: List[CodeFile]) -> List[CodeFile]:
        """Ensure all dependencies reference existing modules."""
        all_filenames = {m.filename for m in v}
        for module in v:
            for dep in module.dependencies:
                if dep not in all_filenames:
                    raise ValueError(
                        f"Module '{module.filename}' depends on '{dep}' which doesn't exist"
                    )
        return v

    def get_sorted_modules_by_priority(self) -> List[CodeFile]:
        """Return modules sorted by priority (CRITICAL first)."""
        priority_order = {
            Priority.CRITICAL: 0,
            Priority.HIGH: 1,
            Priority.MEDIUM: 2,
            Priority.LOW: 3
        }
        return sorted(self.modules, key=lambda m: priority_order[m.priority])


class IssueSeverity(str, Enum):
    """Severity levels for code issues."""
    CRITICAL = "critical"  # Bugs, security holes, major logic errors
    WARNING = "warning"    # Performance issues, code smells, minor logic issues
    INFO = "info"          # Style suggestions, documentation improvements


class IssueCategory(str, Enum):
    """Categories of code issues."""
    SECURITY = "security"
    PERFORMANCE = "performance"
    MAINTAINABILITY = "maintainability"
    LOGIC = "logic"
    STYLE = "style"
    DOCUMENTATION = "documentation"
    BEST_PRACTICE = "best_practice"


class CodeIssue(BaseModel):
    """A single issue identified in the code review."""

    severity: IssueSeverity = Field(
        ...,
        description="Severity of the issue (critical, warning, info)"
    )
    category: IssueCategory = Field(
        ...,
        description="Category of the issue"
    )
    line_number: Optional[int] = Field(
        default=None,
        description="Line number where the issue occurs"
    )
    description: str = Field(
        ...,
        description="Detailed description of the issue"
    )
    recommendation: str = Field(
        ...,
        description="Specific recommendation for how to fix it"
    )
    code_snippet: Optional[str] = Field(
        default=None,
        description="The problematic code snippet"
    )
    suggested_fix: Optional[str] = Field(
        default=None,
        description="Suggested code fix (if applicable)"
    )


class RefactoringRecommendation(BaseModel):
    """Recommendation for refactoring a section of code."""

    target_function_or_class: str = Field(
        ...,
        description="Name of the function or class to refactor"
    )
    reason: str = Field(
        ...,
        description="Why this needs refactoring"
    )
    approach: str = Field(
        ...,
        description="High-level approach for the refactoring"
    )


class WebSearchInsight(BaseModel):
    """Insight gained from web search during review."""

    query: str = Field(
        ...,
        description="The search query used"
    )
    source: str = Field(
        ...,
        description="Source of the information (e.g., domain name)"
    )
    insight: str = Field(
        ...,
        description="Key insight or best practice found"
    )
    relevance: str = Field(
        ...,
        description="How this insight applies to the current code"
    )


class CodeReviewResult(BaseModel):
    """Complete result of a code review."""

    module_filename: str = Field(
        ...,
        description="Filename of the reviewed module"
    )
    overall_quality_score: int = Field(
        ...,
        ge=0,
        le=100,
        description="Overall quality score (0-100)"
    )
    issues: List[CodeIssue] = Field(
        default_factory=list,
        description="List of identified issues"
    )
    refactoring_recommendations: List[RefactoringRecommendation] = Field(
        default_factory=list,
        description="List of high-level refactoring recommendations"
    )
    web_search_insights: List[WebSearchInsight] = Field(
        default_factory=list,
        description="Insights from web search used during review"
    )
    requires_refactoring: bool = Field(
        ...,
        description="Whether the code requires refactoring before approval"
    )
    summary: str = Field(
        ...,
        description="Executive summary of the review"
    )
    strengths: List[str] = Field(
        default_factory=list,
        description="List of code strengths"
    )

    @property
    def critical_issues(self) -> List[CodeIssue]:
        """Get only critical issues."""
        return [i for i in self.issues if i.severity == IssueSeverity.CRITICAL]

    @property
    def has_critical_issues(self) -> bool:
        """Check if there are any critical issues."""
        return len(self.critical_issues) > 0

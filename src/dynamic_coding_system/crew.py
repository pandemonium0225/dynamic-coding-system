"""Dynamic Coding System Crew - Core implementation with dynamic task creation."""

from crewai import Agent, Crew, Task, Process
from crewai.project import CrewBase, agent, crew, task
from crewai_tools import SerperDevTool
from typing import List, Dict
from pathlib import Path
import os
import json

from .models import SystemArchitecture, CodeFile, CodeReviewResult
from .utils.topology_sort import topological_sort_modules, visualize_dependency_graph
from .utils.code_validator import (
    validate_python_syntax,
    remove_markdown_code_blocks,
    format_validation_report
)


@CrewBase
class DynamicCodingSystem:
    """Dynamic code generation system using CrewAI.

    This system uses a two-phase execution model:
    1. Phase 1 (Planning): Architecture design with structured output
    2. Phase 2 (Execution): Dynamic task creation and code generation
    """

    # Use absolute paths for config files based on this file's location
    base_path = Path(__file__).parent.parent.parent
    agents_config = str(base_path / 'config/agents.yaml')
    tasks_config = str(base_path / 'config/tasks.yaml')

    def __init__(self):
        """Initialize the dynamic coding system."""
        self.output_dir = Path("output")
        self.output_dir.mkdir(exist_ok=True)
        self.dynamic_tasks: List[Task] = []
        self.architecture: SystemArchitecture = None
        self.search_tool = SerperDevTool()

    # ===============================
    # Agent Definitions
    # ===============================

    @agent
    def software_architect(self) -> Agent:
        """Software architect agent for system design."""
        return Agent(
            config=self.agents_config['software_architect'],
            verbose=True
        )

    @agent
    def backend_developer(self) -> Agent:
        """Backend developer agent for code implementation."""
        return Agent(
            config=self.agents_config['backend_developer'],
            verbose=True,
            allow_code_execution=False  # We'll validate manually
        )

    @agent
    def qa_engineer(self) -> Agent:
        """QA engineer agent for writing tests."""
        return Agent(
            config=self.agents_config['qa_engineer'],
            verbose=True
        )

    @agent
    def integration_engineer(self) -> Agent:
        """Integration engineer for final assembly."""
        return Agent(
            config=self.agents_config['integration_engineer'],
            verbose=True
        )

    @agent
    def code_reviewer(self) -> Agent:
        """Code reviewer agent for quality control and best practices."""
        return Agent(
            config=self.agents_config['code_reviewer'],
            tools=[self.search_tool],
            verbose=True
        )

    # ===============================
    # Static Tasks (Planning Phase)
    # ===============================

    @task
    def architecture_planning_task(self) -> Task:
        """Static task for architecture planning."""
        return Task(
            config=self.tasks_config['architecture_planning'],
            output_pydantic=SystemArchitecture  # ⚠️ Key: Force structured output
        )

    # ===============================
    # Dynamic Task Creation Methods
    # ===============================

    def create_code_task(
        self,
        module: CodeFile,
        context_tasks: List[Task] = None
    ) -> Task:
        """Create a code implementation task for a single module.

        Args:
            module: CodeFile specification
            context_tasks: List of dependency tasks (for modules this depends on)

        Returns:
            Task object for code implementation
        """
        # Prepare output path
        output_path = self.output_dir / module.filename
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Build dependency context string
        dep_context = ""
        if module.dependencies:
            dep_context = f"\n**Dependencies:** This module imports: {', '.join(module.dependencies)}"

        task = Task(
            description=f"""
Implement the Python module: {module.filename}

**Module Information:**
- Type: {module.module_type.value}
- Purpose: {module.purpose}
- Required Classes: {', '.join(module.classes) if module.classes else 'None'}
- Required Functions: {', '.join(module.functions) if module.functions else 'None'}
- External Imports: {', '.join(module.imports) if module.imports else 'Standard library only'}
{dep_context}

**Requirements:**
1. Implement ALL specified classes with complete methods
2. Implement ALL specified functions with proper logic
3. Include comprehensive docstrings for all classes and functions
4. Add type hints for all function parameters and returns
5. Handle errors appropriately with try-except where needed
6. Follow PEP 8 style guidelines

**Output Format:**
- Pure Python code ONLY
- Do NOT wrap in markdown code blocks
- Do NOT include explanatory text
- Start directly with imports or class/function definitions
            """.strip(),
            expected_output=f"Complete Python code for {module.filename}",
            agent=self.backend_developer(),
            context=context_tasks if context_tasks else []
        )

        return task

    def create_test_task(
        self,
        module: CodeFile,
        code_task: Task
    ) -> Task:
        """Create a unit test task for a module.

        Args:
            module: CodeFile specification
            code_task: The corresponding code implementation task

        Returns:
            Task object for test creation
        """
        test_filename = f"test_{Path(module.filename).name}"
        test_path = self.output_dir / "tests" / test_filename
        test_path.parent.mkdir(parents=True, exist_ok=True)

        task = Task(
            description=f"""
Write comprehensive unit tests for module: {module.filename}

**Testing Requirements:**
1. Test all public classes and their methods
2. Test all public functions
3. Include positive test cases (expected behavior)
4. Include negative test cases (error handling)
5. Test edge cases and boundary conditions
6. Use pytest fixtures for setup/teardown
7. Use mocking for external dependencies (if any)

**Test Coverage:**
- Classes to test: {', '.join(module.classes) if module.classes else 'N/A'}
- Functions to test: {', '.join(module.functions) if module.functions else 'N/A'}

**Output Format:**
- Pure Python test code using pytest
- Do NOT wrap in markdown code blocks
- Import the module being tested
- Use clear test function names (test_*)
            """.strip(),
            expected_output=f"Complete pytest test suite for {module.filename}",
            agent=self.qa_engineer(),
            context=[code_task]
        )

        return task

    def create_review_task(
        self,
        module: CodeFile,
        code_task: Task,
        attempt: int = 1
    ) -> Task:
        """Create a code review task for a module.

        Args:
            module: CodeFile specification
            code_task: The corresponding code implementation task
            attempt: Review attempt number

        Returns:
            Task object for code review
        """
        task = Task(
            description=f"""
Review the generated Python code for module: {module.filename} (Attempt #{attempt})

**Your Objectives:**
1. RESEARCH: Use web search to find the latest best practices and security advisories for:
   - Python {module.module_type.value} implementation patterns
   - Libraries: {', '.join(module.imports) if module.imports else 'standard library'}
   - Security vulnerabilities related to the module's purpose: {module.purpose}

2. ANALYZE: Carefully examine the code in the context for:
   - Critical bugs or logic errors
   - Security vulnerabilities (SQL injection, XSS, insecure defaults, etc.)
   - Performance issues (O(n^2) loops, redundant DB calls, etc.)
   - Adherence to PEP 8 and clean code principles
   - Completeness (are all classes and functions from the design implemented?)

3. EVALUATE: Decide if the code requires refactoring.
   - Set 'requires_refactoring' to True if you find ANY CRITICAL issues.
   - Provide specific, actionable feedback for each issue.

**Output Format:**
- Your output MUST be a structured JSON matching the CodeReviewResult Pydantic model.
            """.strip(),
            expected_output=f"Structured code review report for {module.filename}",
            agent=self.code_reviewer(),
            context=[code_task],
            output_pydantic=CodeReviewResult
        )

        return task

    def create_refactor_task(
        self,
        module: CodeFile,
        code_task: Task,
        review_task: Task,
        attempt: int = 1
    ) -> Task:
        """Create a task to refactor code based on review feedback.

        Args:
            module: CodeFile specification
            code_task: The original code task
            review_task: The review task containing feedback
            attempt: Refactor attempt number

        Returns:
            Task object for code refactoring
        """
        task = Task(
            description=f"""
Refactor the Python code for module: {module.filename} (Refactor Attempt #{attempt})

**Your Objective:**
Modify the code to address the CRITICAL issues and high-priority recommendations identified in the code review.

**Requirements:**
1. Fix all security vulnerabilities identified by the reviewer
2. Resolve logic errors and bugs
3. Implement performance optimizations where requested
4. Maintain all original functionality and requirements
5. Ensure the code still follows the architecture design

**Feedback Context:**
Refer to the 'issues' and 'refactoring_recommendations' in the provided review report.

**Output Format:**
- Pure Python code ONLY
- Do NOT wrap in markdown code blocks
- Do NOT include explanatory text
            """.strip(),
            expected_output=f"Refactored Python code for {module.filename} addressing review feedback",
            agent=self.backend_developer(),
            context=[code_task, review_task]
        )

        return task

    # ===============================
    # Phase Execution Methods
    # ===============================

    def phase_1_planning(self, requirements: str) -> SystemArchitecture:
        """Execute Phase 1: Architecture Planning.

        Args:
            requirements: User requirements as a string

        Returns:
            SystemArchitecture object from structured output
        """
        print("\n" + "=" * 70)
        print("🎯 PHASE 1: ARCHITECTURE PLANNING")
        print("=" * 70)
        print(f"\n📋 Analyzing requirements...")

        # Create and execute planning crew
        planning_crew = Crew(
            agents=[self.software_architect()],
            tasks=[self.architecture_planning_task()],
            process=Process.sequential,
            verbose=True
        )

        result = planning_crew.kickoff(inputs={'requirements': requirements})

        # ⚠️ CRITICAL: Get Pydantic object from result
        architecture: SystemArchitecture = result.pydantic

        self.architecture = architecture

        print(f"\n✅ Architecture planning completed!")
        print(f"   📦 Project: {architecture.project_name}")
        print(f"   📝 Description: {architecture.description}")
        print(f"   🏗️  Pattern: {architecture.architecture_pattern}")
        print(f"   📁 Modules: {len(architecture.modules)}")
        print(f"   📚 External dependencies: {len(architecture.external_dependencies)}")

        return architecture

    def phase_2_execution(self, architecture: SystemArchitecture):
        """Execute Phase 2: Code Generation with Dynamic Tasks.

        Args:
            architecture: SystemArchitecture from phase 1
        """
        print("\n" + "=" * 70)
        print("🚀 PHASE 2: CODE GENERATION & REVIEW")
        print("=" * 70)

        # 1. Topological sort modules by dependencies
        try:
            sorted_modules = topological_sort_modules(architecture.modules)
        except ValueError as e:
            print(f"\n❌ Error: {e}")
            print("Cannot proceed with code generation.")
            return

        print(f"\n📋 Build Order ({len(sorted_modules)} modules):")
        print(visualize_dependency_graph(sorted_modules))

        # Track completed tasks for context
        completed_tasks: List[Task] = []
        task_to_module: Dict[Task, CodeFile] = {}
        MAX_REFACTOR_ATTEMPTS = 2

        # 2. Process each module sequentially
        for i, module in enumerate(sorted_modules, 1):
            print(f"\n" + "-" * 50)
            print(f"📦 Processing Module [{i}/{len(sorted_modules)}]: {module.filename}")
            print("-" * 50)

            # Find context tasks (dependencies)
            context_tasks = [
                ct for ct in completed_tasks
                if task_to_module[ct].filename in module.dependencies
            ]

            # --- Step 1: Initial Code Generation ---
            print(f"   🔨 Generating initial code...")
            code_task = self.create_code_task(module, context_tasks)
            
            crew = Crew(
                agents=[self.backend_developer()],
                tasks=[code_task],
                process=Process.sequential,
                verbose=True
            )
            crew.kickoff()
            
            current_code_task = code_task
            
            # --- Step 2: Review & Refactor Loop ---
            refactor_attempt = 0
            
            while refactor_attempt <= MAX_REFACTOR_ATTEMPTS:
                attempt_label = refactor_attempt + 1
                print(f"\n   🧐 Reviewing code (Attempt #{attempt_label})...")
                
                review_task = self.create_review_task(module, current_code_task, attempt_label)
                
                review_crew = Crew(
                    agents=[self.code_reviewer()],
                    tasks=[review_task],
                    process=Process.sequential,
                    verbose=True
                )
                review_crew.kickoff()
                
                # Get structured review result
                if hasattr(review_task.output, 'pydantic') and review_task.output.pydantic:
                    review_result: CodeReviewResult = review_task.output.pydantic
                    self._save_review_report(review_result, attempt_label)
                    
                    # Decision Logic
                    if review_result.requires_refactoring:
                        if refactor_attempt < MAX_REFACTOR_ATTEMPTS:
                            refactor_attempt += 1
                            print(f"   ⚠️  Critical issues found. Starting Refactor #{refactor_attempt}...")
                            
                            refactor_task = self.create_refactor_task(
                                module, current_code_task, review_task, refactor_attempt
                            )
                            
                            refactor_crew = Crew(
                                agents=[self.backend_developer()],
                                tasks=[refactor_task],
                                process=Process.sequential,
                                verbose=True
                            )
                            refactor_crew.kickoff()
                            
                            # Update current task for next iteration
                            current_code_task = refactor_task
                            continue
                        else:
                            print(f"   🛑 Max refactor attempts reached. Proceeding with warnings.")
                            break
                    else:
                        print(f"   ✅ Code approved! (Quality Score: {review_result.overall_quality_score})")
                        break
                else:
                    print("   ⚠️  Review task did not produce structured output. Proceeding...")
                    break

            # --- Step 3: Testing ---
            if module.requires_unit_test:
                print(f"   🧪 Generating unit tests...")
                test_task = self.create_test_task(module, current_code_task)
                
                test_crew = Crew(
                    agents=[self.qa_engineer()],
                    tasks=[test_task],
                    process=Process.sequential,
                    verbose=True
                )
                test_crew.kickoff()
                
                # We don't need to track test tasks for dependency context
            
            # --- Step 4: Finalize Module ---
            # Save the final code task to completed list for dependencies
            completed_tasks.append(current_code_task)
            task_to_module[current_code_task] = module
            
            # Validate and save immediately
            self._validate_and_save_code([current_code_task], task_to_module)

        # 5. Create integration files
        self._create_integration_files(architecture)

        print(f"\n✅ Phase 2 completed!")

    def _save_review_report(self, review_result: CodeReviewResult, attempt: int):
        """Save code review report to both JSON and Markdown formats.

        Args:
            review_result: The structured review result
            attempt: Review attempt number
        """
        review_dir = self.output_dir / "reviews"
        review_dir.mkdir(parents=True, exist_ok=True)

        base_filename = f"{Path(review_result.module_filename).stem}_review_attempt{attempt}"

        # 1. Save JSON
        json_path = review_dir / f"{base_filename}.json"
        json_path.write_text(
            review_result.model_dump_json(indent=2),
            encoding='utf-8'
        )

        # 2. Save Markdown
        md_content = self._format_review_as_markdown(review_result, attempt)
        md_path = review_dir / f"{base_filename}.md"
        md_path.write_text(md_content, encoding='utf-8')

        print(f"   📊 Review report saved: {md_path.relative_to(self.output_dir.parent)}")

    def _format_review_as_markdown(self, review: CodeReviewResult, attempt: int) -> str:
        """Format a CodeReviewResult into a pretty Markdown report.

        Args:
            review: The review result to format
            attempt: Attempt number

        Returns:
            Markdown string
        """
        severity_icons = {"critical": "🔴", "warning": "🟡", "info": "🔵"}

        md = f"# Code Review Report: {review.module_filename}\n\n"
        md += f"**Attempt:** #{attempt} | **Quality Score:** {review.overall_quality_score}/100\n"
        md += f"**Status:** {'❌ Refactoring Required' if review.requires_refactoring else '✅ Approved'}\n\n"

        md += "## 📝 Summary\n"
        md += f"{review.summary}\n\n"

        if review.strengths:
            md += "## 💪 Strengths\n"
            for strength in review.strengths:
                md += f"- {strength}\n"
            md += "\n"

        md += "## 🔍 Issues Found\n"
        if not review.issues:
            md += "No issues found! Great job.\n\n"
        else:
            for issue in review.issues:
                icon = severity_icons.get(issue.severity.value, "⚪")
                md += f"### {icon} {issue.severity.value.upper()}: {issue.category.value}\n"
                md += f"**Description:** {issue.description}\n\n"
                md += f"**Recommendation:** {issue.recommendation}\n\n"
                if issue.line_number:
                    md += f"**Line:** {issue.line_number}\n\n"
                if issue.code_snippet:
                    md += f"**Code Snippet:**\n```python\n{issue.code_snippet}\n```\n\n"
                if issue.suggested_fix:
                    md += f"**Suggested Fix:**\n```python\n{issue.suggested_fix}\n```\n\n"

        if review.refactoring_recommendations:
            md += "## 🛠️ Refactoring Recommendations\n"
            for rec in review.refactoring_recommendations:
                md += f"### {rec.target_function_or_class}\n"
                md += f"**Reason:** {rec.reason}\n"
                md += f"**Approach:** {rec.approach}\n\n"

        if review.web_search_insights:
            md += "## 🌐 Web Search Insights\n"
            for insight in review.web_search_insights:
                md += f"- **Query:** {insight.query}\n"
                md += f"  - **Source:** {insight.source}\n"
                md += f"  - **Insight:** {insight.insight}\n\n"

        return md

    def _validate_and_save_code(
        self,
        code_tasks: List[Task],
        task_to_module: Dict[Task, CodeFile]
    ):
        """Validate generated code and save to files.

        Args:
            code_tasks: List of code generation tasks
            task_to_module: Mapping from tasks to their modules
        """
        print(f"\n🔍 Validating generated code...")

        for task in code_tasks:
            module = task_to_module[task]
            output_path = self.output_dir / module.filename

            # Get generated code from task output
            if hasattr(task, 'output') and task.output:
                code = str(task.output.raw)

                # Remove markdown code blocks if present
                code = remove_markdown_code_blocks(code)

                # Validate syntax
                is_valid, error = validate_python_syntax(code)

                if is_valid:
                    # Save to file
                    output_path.parent.mkdir(parents=True, exist_ok=True)
                    output_path.write_text(code, encoding='utf-8')
                    print(f"   ✅ {module.filename} - Valid and saved")
                else:
                    print(f"   ⚠️  {module.filename} - Syntax error: {error}")
                    # Save anyway with .invalid extension for debugging
                    invalid_path = output_path.with_suffix('.py.invalid')
                    invalid_path.write_text(code, encoding='utf-8')
                    print(f"      Saved to {invalid_path} for debugging")
            else:
                print(f"   ❌ {module.filename} - No output generated")

    def _create_integration_files(self, architecture: SystemArchitecture):
        """Create integration files (main.py, README.md, requirements.txt).

        Args:
            architecture: SystemArchitecture object
        """
        print(f"\n📦 Creating integration files...")

        module_list = "\n".join(f"- {m.filename}" for m in architecture.modules)

        integration_task = Task(
            description=f"""
Create integration files for the project: {architecture.project_name}

**Project Information:**
- Description: {architecture.description}
- Architecture: {architecture.architecture_pattern}
- Python Version: {architecture.python_version}

**Completed Modules:**
{module_list}

**Your Tasks:**
1. Create main.py:
   - Import key classes from the modules
   - Provide a simple example demonstrating system usage
   - Include helpful comments

2. Create requirements.txt:
   - List all external dependencies: {', '.join(architecture.external_dependencies)}
   - Include version constraints where appropriate

3. Create a brief usage guide in the output as text

**Output Format:**
Provide the content for main.py and requirements.txt, along with usage instructions.
            """.strip(),
            expected_output="Integration files content",
            agent=self.integration_engineer()
        )

        integration_crew = Crew(
            agents=[self.integration_engineer()],
            tasks=[integration_task],
            process=Process.sequential,
            verbose=True
        )

        integration_crew.kickoff()

        # Save requirements.txt
        if architecture.external_dependencies:
            req_path = self.output_dir / "requirements.txt"
            req_path.write_text("\n".join(architecture.external_dependencies), encoding='utf-8')
            print(f"   ✅ requirements.txt created")

        print(f"   ✅ Integration complete")

    # ===============================
    # Main Execution Method
    # ===============================

    def run(self, requirements: str):
        """Execute the complete dynamic coding system.

        Args:
            requirements: User requirements as a string
        """
        print("\n" + "=" * 70)
        print("🎯 DYNAMIC CODING SYSTEM")
        print("=" * 70)

        # Phase 1: Architecture Planning
        architecture = self.phase_1_planning(requirements)

        # Phase 2: Code Generation
        self.phase_2_execution(architecture)

        print("\n" + "=" * 70)
        print("🎉 SYSTEM BUILD COMPLETE!")
        print("=" * 70)
        print(f"\n📁 Output directory: {self.output_dir.absolute()}")
        print(f"\nGenerated files:")
        for module in architecture.modules:
            file_path = self.output_dir / module.filename
            if file_path.exists():
                print(f"   ✅ {module.filename}")
            else:
                print(f"   ❌ {module.filename} (not generated)")

        print(f"\n💡 Next steps:")
        print(f"   1. cd {self.output_dir}")
        print(f"   2. pip install -r requirements.txt")
        print(f"   3. python main.py")
        print()

"""Code validation utilities for generated Python code."""

import ast
from typing import Tuple, Optional, List, Set
import re


def validate_python_syntax(code: str) -> Tuple[bool, Optional[str]]:
    """Validate Python code syntax.

    Args:
        code: Python source code as a string

    Returns:
        Tuple of (is_valid, error_message)
        - is_valid: True if syntax is valid, False otherwise
        - error_message: None if valid, error description if invalid

    Example:
        >>> is_valid, error = validate_python_syntax("def foo():\\n    pass")
        >>> print(is_valid)
        True
        >>> is_valid, error = validate_python_syntax("def foo(")
        >>> print(error)
        'Syntax error (line 1): invalid syntax'
    """
    try:
        ast.parse(code)
        return True, None
    except SyntaxError as e:
        return False, f"Syntax error (line {e.lineno}): {e.msg}"
    except Exception as e:
        return False, f"Parse error: {str(e)}"


def extract_imports(code: str) -> List[str]:
    """Extract all import statements from Python code.

    Args:
        code: Python source code as a string

    Returns:
        List of imported module names

    Example:
        >>> code = "import os\\nfrom pathlib import Path"
        >>> extract_imports(code)
        ['os', 'pathlib']
    """
    imports = []
    try:
        tree = ast.parse(code)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(alias.name.split('.')[0])  # Get top-level module
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imports.append(node.module.split('.')[0])  # Get top-level module
        return list(set(imports))  # Remove duplicates
    except:
        return []


def extract_classes(code: str) -> List[str]:
    """Extract all class names from Python code.

    Args:
        code: Python source code as a string

    Returns:
        List of class names defined in the code

    Example:
        >>> code = "class MyClass:\\n    pass"
        >>> extract_classes(code)
        ['MyClass']
    """
    classes = []
    try:
        tree = ast.parse(code)
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                classes.append(node.name)
        return classes
    except:
        return []


def extract_functions(code: str) -> List[str]:
    """Extract all top-level function names from Python code.

    Args:
        code: Python source code as a string

    Returns:
        List of function names defined at the top level (not methods)

    Example:
        >>> code = "def my_function():\\n    pass"
        >>> extract_functions(code)
        ['my_function']
    """
    functions = []
    try:
        tree = ast.parse(code)
        for node in tree.body:  # Only top-level functions
            if isinstance(node, ast.FunctionDef):
                functions.append(node.name)
        return functions
    except:
        return []


def check_required_elements(
    code: str,
    expected_classes: List[str] = None,
    expected_functions: List[str] = None
) -> Tuple[bool, List[str]]:
    """Check if code contains all required classes and functions.

    Args:
        code: Python source code as a string
        expected_classes: List of class names that should be present
        expected_functions: List of function names that should be present

    Returns:
        Tuple of (all_present, missing_elements)
        - all_present: True if all required elements are found
        - missing_elements: List of missing element names

    Example:
        >>> code = "class User:\\n    pass"
        >>> check_required_elements(code, expected_classes=['User', 'Admin'])
        (False, ['Admin'])
    """
    expected_classes = expected_classes or []
    expected_functions = expected_functions or []

    actual_classes = set(extract_classes(code))
    actual_functions = set(extract_functions(code))

    missing = []

    for cls in expected_classes:
        if cls not in actual_classes:
            missing.append(f"class {cls}")

    for func in expected_functions:
        if func not in actual_functions:
            missing.append(f"function {func}")

    return len(missing) == 0, missing


def remove_markdown_code_blocks(text: str) -> str:
    """Remove markdown code blocks from text.

    Sometimes LLMs return code wrapped in markdown code blocks.
    This function extracts the actual code.

    Args:
        text: Text that may contain markdown code blocks

    Returns:
        Code without markdown formatting

    Example:
        >>> text = "```python\\nprint('hello')\\n```"
        >>> remove_markdown_code_blocks(text)
        "print('hello')"
    """
    # Remove ```python ... ``` blocks
    pattern = r'```(?:python)?\n(.*?)```'
    matches = re.findall(pattern, text, re.DOTALL)

    if matches:
        # Return the first code block found
        return matches[0].strip()

    # If no code blocks found, return original text
    return text.strip()


def validate_code_quality(code: str) -> Tuple[bool, List[str]]:
    """Perform basic code quality checks.

    Args:
        code: Python source code as a string

    Returns:
        Tuple of (passes_checks, warnings)
        - passes_checks: True if code passes basic quality checks
        - warnings: List of quality issues found

    Example:
        >>> code = "import os\\nimport sys\\n\\nprint('hello')"
        >>> passes, warnings = validate_code_quality(code)
    """
    warnings = []

    # Check for syntax first
    is_valid, error = validate_python_syntax(code)
    if not is_valid:
        return False, [f"Syntax error: {error}"]

    # Check for very short code (likely incomplete)
    if len(code.strip()) < 10:
        warnings.append("Code is very short, may be incomplete")

    # Check for common issues
    lines = code.split('\n')

    # Check for missing docstrings in classes
    if 'class ' in code:
        tree = ast.parse(code)
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                if not ast.get_docstring(node):
                    warnings.append(f"Class '{node.name}' is missing a docstring")

    # Check for TODO comments (indicates incomplete code)
    for i, line in enumerate(lines, 1):
        if 'TODO' in line or 'FIXME' in line:
            warnings.append(f"Line {i}: Contains TODO/FIXME comment")

    # Check for print statements (might be debug code)
    print_count = sum(1 for line in lines if 'print(' in line)
    if print_count > 3:
        warnings.append(f"Contains {print_count} print statements (might be debug code)")

    # All checks passed if there are no warnings
    return len(warnings) == 0, warnings


def format_validation_report(
    code: str,
    expected_classes: List[str] = None,
    expected_functions: List[str] = None
) -> str:
    """Generate a comprehensive validation report for code.

    Args:
        code: Python source code to validate
        expected_classes: Expected class names
        expected_functions: Expected function names

    Returns:
        Formatted validation report string
    """
    report_lines = ["=" * 60, "CODE VALIDATION REPORT", "=" * 60]

    # 1. Syntax check
    is_valid, error = validate_python_syntax(code)
    report_lines.append(f"\n✓ Syntax: {'PASS' if is_valid else 'FAIL'}")
    if error:
        report_lines.append(f"  Error: {error}")

    if not is_valid:
        return "\n".join(report_lines)

    # 2. Structure check
    actual_classes = extract_classes(code)
    actual_functions = extract_functions(code)
    actual_imports = extract_imports(code)

    report_lines.append(f"\n✓ Structure:")
    report_lines.append(f"  - Classes: {', '.join(actual_classes) if actual_classes else 'None'}")
    report_lines.append(f"  - Functions: {', '.join(actual_functions) if actual_functions else 'None'}")
    report_lines.append(f"  - Imports: {', '.join(actual_imports) if actual_imports else 'None'}")

    # 3. Required elements check
    if expected_classes or expected_functions:
        all_present, missing = check_required_elements(code, expected_classes, expected_functions)
        report_lines.append(f"\n✓ Required Elements: {'PASS' if all_present else 'FAIL'}")
        if missing:
            report_lines.append(f"  Missing: {', '.join(missing)}")

    # 4. Quality check
    passes_quality, warnings = validate_code_quality(code)
    report_lines.append(f"\n✓ Quality: {'PASS' if passes_quality else 'WARNING'}")
    if warnings:
        for warning in warnings:
            report_lines.append(f"  - {warning}")

    report_lines.append("\n" + "=" * 60)

    return "\n".join(report_lines)

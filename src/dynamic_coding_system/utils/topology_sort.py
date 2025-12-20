"""Topological sorting for module dependency management.

This module implements Kahn's Algorithm to determine the correct build order
for modules based on their dependencies.
"""

from typing import List, Dict, Set
from collections import deque


def topological_sort_modules(modules: List['CodeFile']) -> List['CodeFile']:
    """Sort modules based on dependencies using Kahn's Algorithm.

    Modules with no dependencies are built first, followed by modules
    that depend on them, and so on.

    Args:
        modules: List of CodeFile objects to sort

    Returns:
        List of CodeFile objects sorted in dependency order (dependencies first)

    Raises:
        ValueError: If circular dependencies are detected

    Example:
        >>> # Module A depends on nothing
        >>> # Module B depends on A
        >>> # Module C depends on B
        >>> sorted_modules = topological_sort_modules([C, A, B])
        >>> # Returns: [A, B, C]
    """
    if not modules:
        return []

    # Build filename to module mapping
    module_map: Dict[str, 'CodeFile'] = {m.filename: m for m in modules}

    # Calculate in-degree (number of modules that depend on this module)
    # A module with in-degree 0 has no dependencies
    in_degree: Dict[str, int] = {m.filename: 0 for m in modules}

    # Build adjacency list (for each module, which modules depend on it)
    dependents: Dict[str, List[str]] = {m.filename: [] for m in modules}

    # Count dependencies for each module
    for module in modules:
        for dep in module.dependencies:
            if dep in module_map:
                # This module depends on 'dep', so increment in-degree
                in_degree[module.filename] += 1
                # Add this module to the list of dependents for 'dep'
                dependents[dep].append(module.filename)

    # Find all modules with no dependencies (in-degree = 0)
    queue = deque([m.filename for m in modules if in_degree[m.filename] == 0])
    result: List['CodeFile'] = []

    # Process modules in dependency order
    while queue:
        # Take a module with no remaining dependencies
        current_filename = queue.popleft()
        result.append(module_map[current_filename])

        # For each module that depends on the current module
        for dependent_filename in dependents[current_filename]:
            # Decrease the in-degree (one dependency resolved)
            in_degree[dependent_filename] -= 1

            # If all dependencies are now resolved, add to queue
            if in_degree[dependent_filename] == 0:
                queue.append(dependent_filename)

    # Check if all modules were processed
    if len(result) != len(modules):
        # Find modules that weren't processed (part of circular dependency)
        unprocessed = [m.filename for m in modules if m.filename not in [r.filename for r in result]]
        raise ValueError(
            f"Circular dependency detected. Cannot build modules: {unprocessed}"
        )

    return result


def detect_circular_dependencies(modules: List['CodeFile']) -> List[List[str]]:
    """Detect all circular dependencies in the module graph.

    Args:
        modules: List of CodeFile objects to check

    Returns:
        List of cycles, where each cycle is a list of filenames forming a loop

    Example:
        >>> # A -> B -> C -> A (circular)
        >>> cycles = detect_circular_dependencies([A, B, C])
        >>> # Returns: [['A', 'B', 'C', 'A']]
    """
    module_map = {m.filename: m for m in modules}
    cycles = []
    visited = set()
    recursion_stack = set()
    current_path = []

    def dfs(filename: str) -> bool:
        """Depth-first search to find cycles."""
        visited.add(filename)
        recursion_stack.add(filename)
        current_path.append(filename)

        module = module_map.get(filename)
        if module:
            for dep in module.dependencies:
                if dep not in module_map:
                    continue

                if dep not in visited:
                    if dfs(dep):
                        return True
                elif dep in recursion_stack:
                    # Found a cycle
                    cycle_start = current_path.index(dep)
                    cycle = current_path[cycle_start:] + [dep]
                    cycles.append(cycle)
                    return True

        current_path.pop()
        recursion_stack.remove(filename)
        return False

    for module in modules:
        if module.filename not in visited:
            dfs(module.filename)

    return cycles


def visualize_dependency_graph(modules: List['CodeFile']) -> str:
    """Create a text visualization of the module dependency graph.

    Args:
        modules: List of CodeFile objects

    Returns:
        String representation of the dependency graph

    Example:
        models/user.py
        ├── (no dependencies)

        services/user_service.py
        ├── models/user.py

        api/user_api.py
        ├── services/user_service.py
        └── models/user.py
    """
    lines = []
    for module in modules:
        lines.append(f"\n{module.filename} [{module.module_type.value}]")
        if not module.dependencies:
            lines.append("  └── (no dependencies)")
        else:
            for i, dep in enumerate(module.dependencies):
                prefix = "  ├──" if i < len(module.dependencies) - 1 else "  └──"
                lines.append(f"{prefix} {dep}")

    return "\n".join(lines)

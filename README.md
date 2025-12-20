# Dynamic Coding System

A sophisticated multi-agent code generation system built with CrewAI that dynamically creates complete, multi-module Python applications from natural language requirements.

## Features

- **Structured Architecture Design**: Uses Pydantic models to enforce structured outputs from AI agents
- **Dynamic Task Creation**: Automatically generates code tasks based on architecture design
- **Dependency Management**: Implements topological sorting to handle module dependencies correctly
- **Multi-Module Support**: Generates complete systems with multiple interconnected files
- **Automated Testing**: Creates comprehensive pytest test suites for all modules
- **Code Validation**: Validates syntax and structure of generated code
- **Two-Phase Execution**: Separates planning from implementation for better control

## Architecture

### System Flow

```
Requirements (Natural Language)
        ↓
┌───────────────────────────┐
│  Phase 1: Planning        │
│  - Software Architect     │
│  - Structured Output      │
│    (Pydantic)             │
└───────────────────────────┘
        ↓
  SystemArchitecture
  (List of modules with
   dependencies)
        ↓
┌───────────────────────────┐
│  Topological Sort         │
│  - Order by dependencies  │
│  - Detect cycles          │
└───────────────────────────┘
        ↓
┌───────────────────────────┐
│  Phase 2: Execution       │
│  - Backend Developer      │
│  - QA Engineer            │
│  - Dynamic Tasks          │
└───────────────────────────┘
        ↓
┌───────────────────────────┐
│  Code Validation          │
│  - Syntax checking        │
│  - Structure validation   │
└───────────────────────────┘
        ↓
┌───────────────────────────┐
│  Integration              │
│  - main.py                │
│  - README.md              │
│  - requirements.txt       │
└───────────────────────────┘
        ↓
   Complete System
```

### Key Components

**Agents** (defined in `config/agents.yaml`):
- `software_architect` - Designs system architecture with structured outputs
- `backend_developer` - Implements Python modules
- `qa_engineer` - Writes comprehensive tests
- `integration_engineer` - Creates integration files

**Models** (`src/dynamic_coding_system/models.py`):
- `CodeFile` - Specification for a single module
- `SystemArchitecture` - Complete system design
- Includes validators to prevent duplicate filenames and ensure dependencies exist

**Utilities**:
- `topology_sort.py` - Kahn's Algorithm for dependency ordering
- `code_validator.py` - Syntax and structure validation

## Installation

### Prerequisites

- Python 3.10, 3.11, or 3.12
- OpenAI API key (for GPT-4o)
- Anthropic API key (for Claude Sonnet)

### Setup

1. **Clone or navigate to the project directory**:
   ```bash
   cd 3_crew/dynamic_coding_system
   ```

2. **Install dependencies**:
   ```bash
   pip install -e .
   ```

3. **Configure environment variables**:
   ```bash
   cp .env.example .env
   # Edit .env and add your API keys
   ```

   Required environment variables:
   ```bash
   OPENAI_API_KEY=your-openai-key-here
   ANTHROPIC_API_KEY=your-anthropic-key-here
   ```

## Usage

### Interactive Mode

Run the system interactively:

```bash
crewai run
```

Or using the command alias:

```bash
dcs
```

You'll be prompted to select from example projects:
1. E-commerce Platform
2. TODO Application
3. Blog Platform
4. Custom (provide your own requirements)

### Programmatic Usage

```python
from dynamic_coding_system.crew import DynamicCodingSystem

requirements = """
Build a simple task management system with:
- User authentication
- Create/read/update/delete tasks
- Task categories and priorities
"""

system = DynamicCodingSystem()
system.run(requirements)
```

### Output

Generated code will be in the `output/` directory:

```
output/
├── models/
│   ├── user.py
│   └── task.py
├── services/
│   ├── user_service.py
│   └── task_service.py
├── api/
│   └── routes.py
├── tests/
│   ├── test_user.py
│   └── test_task.py
├── main.py
└── requirements.txt
```

## How It Works

### Phase 1: Architecture Planning

The software architect agent analyzes requirements and outputs a structured design:

```json
{
  "project_name": "task_manager",
  "description": "A task management system",
  "modules": [
    {
      "filename": "models/user.py",
      "module_type": "model",
      "purpose": "User data model",
      "classes": ["User", "UserCreate"],
      "dependencies": [],
      "imports": ["pydantic"],
      "priority": "critical"
    },
    {
      "filename": "services/user_service.py",
      "module_type": "service",
      "purpose": "User business logic",
      "classes": ["UserService"],
      "dependencies": ["models/user.py"],
      "priority": "high"
    }
  ]
}
```

### Phase 2: Code Generation

For each module in dependency order:
1. **Create code task**: Backend developer implements the module
2. **Create test task**: QA engineer writes tests (depends on code task)
3. **Validate**: Check syntax and structure
4. **Save**: Write to output directory

Finally, the integration engineer creates:
- `main.py` - Entry point demonstrating usage
- `requirements.txt` - External dependencies
- Documentation

## Comparison with engineering_team

| Feature | engineering_team | dynamic_coding_system |
|---------|-----------------|----------------------|
| **Output** | Single module | Multiple modules |
| **Task Creation** | Static (YAML) | Dynamic (Python) |
| **Architecture** | Implicit | Explicit (Pydantic) |
| **Dependencies** | Not handled | Topological sort |
| **Validation** | None | Syntax + structure |
| **Execution** | Single phase | Two phases |

## Advanced Features

### Custom Requirements Format

```python
requirements = """
Project: {project_name}
Type: {web_app|cli_app|api|library}

Features:
- Feature 1
- Feature 2

Technical Stack:
- Framework: {fastapi|flask|django}
- Database: {postgresql|sqlite|mongodb}
- Testing: {pytest|unittest}

Architecture:
- Pattern: {layered|hexagonal|microservices}
- Layers: {models, services, api, utils}
"""
```

### Handling Circular Dependencies

The system detects circular dependencies:

```
❌ Error: Circular dependency detected
Cannot build modules: ['services/user.py', 'services/auth.py']

Module 'services/user.py' depends on 'services/auth.py'
Module 'services/auth.py' depends on 'services/user.py'
```

### Code Quality Validation

Generated code is validated for:
- ✅ Valid Python syntax
- ✅ Required classes present
- ✅ Required functions present
- ✅ Proper imports
- ⚠️ Missing docstrings
- ⚠️ TODO comments

## Configuration

### Customizing Agents

Edit `config/agents.yaml` to modify agent behavior:

```yaml
backend_developer:
  role: Senior Python Developer
  goal: Write clean, efficient code
  llm: anthropic/claude-3-7-sonnet-latest
  verbose: true
```

### Customizing Tasks

Static tasks are in `config/tasks.yaml`. Dynamic tasks are created in `crew.py`.

## Troubleshooting

### Issue: API Key Errors

```
⚠️  WARNING: No API keys found!
```

**Solution**: Set environment variables:
```bash
export OPENAI_API_KEY='your-key'
export ANTHROPIC_API_KEY='your-key'
```

### Issue: Generated Code Has Syntax Errors

The system validates syntax automatically. If errors occur:
1. Check `output/*.py.invalid` files
2. Review the agent's output in the console
3. The code will be saved with `.invalid` extension for debugging

### Issue: Missing Dependencies

```
❌ Module 'api/routes.py' depends on 'services/user.py' which doesn't exist
```

**Solution**: The architecture design phase has an error. The software architect should include all required modules.

## Development

### Running Tests

```bash
pytest tests/
```

### Code Formatting

```bash
black src/
ruff check src/
```

### Type Checking

```bash
mypy src/
```

## Examples

### Example: E-commerce Platform

```bash
$ crewai run
Select a project to generate:
1. E-commerce Platform  # <-- Select this

Generated modules:
✅ models/user.py
✅ models/product.py
✅ models/cart.py
✅ models/order.py
✅ services/user_service.py
✅ services/product_service.py
✅ services/cart_service.py
✅ services/order_service.py
✅ api/user_routes.py
✅ api/product_routes.py
✅ api/cart_routes.py
✅ api/order_routes.py
✅ tests/test_user.py
✅ tests/test_product.py
✅ main.py
```

## Future Enhancements

- [ ] Add code review agent
- [ ] Implement retry mechanism for failed generations
- [ ] Support for multiple programming languages
- [ ] Web UI for monitoring generation progress
- [ ] Checkpoint/resume functionality
- [ ] Integration with version control (auto-commit)
- [ ] Code quality metrics (coverage, complexity)

## Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Submit a pull request

## License

MIT License

## Acknowledgments

- Built with [CrewAI](https://crewai.com)
- Uses [Pydantic](https://pydantic.dev) for data validation
- Powered by OpenAI GPT-4o and Anthropic Claude

## Support

For questions or issues:
- Check the [CrewAI documentation](https://docs.crewai.com)
- Review example projects in the `examples/` directory
- Open an issue on GitHub

---

**Made with CrewAI and Claude Code**

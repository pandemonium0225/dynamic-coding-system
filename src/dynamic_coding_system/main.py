#!/usr/bin/env python
"""Main entry point for the Dynamic Coding System.

This script runs the dynamic coding system which:
1. Analyzes user requirements
2. Designs a multi-module system architecture
3. Generates code for each module
4. Creates tests for each module
5. Assembles the complete system with integration files
"""

import sys
import warnings
import os
from pathlib import Path

from dynamic_coding_system.crew import DynamicCodingSystem

# Suppress pysbd warnings
warnings.filterwarnings("ignore", category=SyntaxWarning, module="pysbd")


# ===================================
# Example Requirements
# ===================================

EXAMPLE_ECOMMERCE = """
Build a simple e-commerce platform backend system.

Functional Requirements:
1. User Management: User registration, login, profile management
2. Product Catalog: Product listing, search, categories, inventory management
3. Shopping Cart: Add/remove items, view cart, update quantities
4. Order Processing: Create orders, view order history, order status tracking
5. Basic REST API endpoints for all operations

Technical Requirements:
- Python 3.11+
- Use SQLAlchemy ORM for database operations
- Use FastAPI as the web framework
- Follow layered architecture (models, services, api)
- Include proper error handling and validation
- Each module should be independently testable

Architecture Preferences:
- Separate data models from business logic
- Keep API layer thin (delegate to service layer)
- Use dependency injection where appropriate
"""

EXAMPLE_TODO_APP = """
Create a task management (TODO) application backend.

Functional Requirements:
1. User authentication and authorization
2. Create, read, update, delete tasks
3. Task categories and tags
4. Task priority levels (high, medium, low)
5. Due dates and reminders
6. Search and filter tasks

Technical Requirements:
- Python 3.11+
- Use Pydantic for data validation
- Simple in-memory storage (dict-based) is fine for now
- Clean architecture with separation of concerns
- Include comprehensive unit tests
"""

EXAMPLE_BLOG_PLATFORM = """
Develop a blogging platform backend.

Functional Requirements:
1. User authentication (authors and readers)
2. Create, edit, delete blog posts
3. Comments on posts
4. Post categories and tags
5. Like/unlike posts
6. User profiles and follow system

Technical Requirements:
- Python 3.11+
- RESTful API design
- Proper data validation
- Modular architecture
- Comprehensive error handling
"""


# ===================================
# Main Execution
# ===================================

def run():
    """Run the dynamic coding system."""

    print("""
╔══════════════════════════════════════════════════════════════════╗
║                  DYNAMIC CODING SYSTEM                           ║
║            Multi-Module Code Generation with CrewAI              ║
╚══════════════════════════════════════════════════════════════════╝
    """)

    # Check for API keys
    if not os.getenv('OPENAI_API_KEY') and not os.getenv('ANTHROPIC_API_KEY'):
        print("⚠️  WARNING: No API keys found!")
        print("Please set OPENAI_API_KEY and/or ANTHROPIC_API_KEY environment variables.")
        print("Example: export OPENAI_API_KEY='your-key-here'")
        sys.exit(1)

    # Select requirements
    print("Select a project to generate:")
    print("1. E-commerce Platform")
    print("2. TODO Application")
    print("3. Blog Platform")
    print("4. Custom (provide your own requirements)")

    choice = input("\nEnter choice (1-4) [default: 1]: ").strip() or "1"

    requirements_map = {
        "1": EXAMPLE_ECOMMERCE,
        "2": EXAMPLE_TODO_APP,
        "3": EXAMPLE_BLOG_PLATFORM,
    }

    if choice == "4":
        print("\nEnter your requirements (press Ctrl+D or Ctrl+Z when done):")
        requirements = sys.stdin.read()
    else:
        requirements = requirements_map.get(choice, EXAMPLE_ECOMMERCE)

    print(f"\n📋 Requirements loaded.")

    # Confirm before proceeding
    proceed = input("\n🚀 Ready to generate code? This will use API credits. (y/n) [y]: ").strip().lower()
    if proceed and proceed != 'y':
        print("Cancelled.")
        return

    # Create and run the system
    system = DynamicCodingSystem()

    try:
        system.run(requirements)
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def run_with_custom_requirements(requirements: str):
    """Run the system with custom requirements.

    This function is useful for programmatic usage or testing.

    Args:
        requirements: User requirements as a string
    """
    system = DynamicCodingSystem()
    system.run(requirements)


if __name__ == "__main__":
    run()

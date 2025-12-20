import os
import sys
from pathlib import Path

# Add src directory to path
src_path = str(Path(__file__).parent / "src")
if src_path not in sys.path:
    sys.path.append(src_path)

from dynamic_coding_system.crew import DynamicCodingSystem

def test_simple_review_flow():
    """Test the new review and refactor workflow with a simple requirement."""
    
    requirements = """
    Create a very simple Contact Management module.
    1. A 'Contact' model with: name, email, phone number.
    2. A simple validation function for email and phone.
    3. Use Python 3.11+ type hints.
    
    Keep it minimal to speed up testing.
    """
    
    print("Starting Test: Simple Review Flow")
    print("Agent Model: gpt-5.1-codex-max")
    
    system = DynamicCodingSystem()
    
    try:
        system.run(requirements)
        print("\n✅ Test completed successfully!")
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_simple_review_flow()

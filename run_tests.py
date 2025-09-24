#!/usr/bin/env python3
"""
Test runner for AI agent tools.

Usage:
    python run_tests.py              # Run all tests
    python run_tests.py -v           # Run with verbose output
    python run_tests.py --help       # Show help
"""
import sys
import subprocess
from pathlib import Path


def run_tests(verbose=False):
    """Run the test suite using pytest."""
    # Ensure we're in the project root
    project_root = Path(__file__).parent
    
    # Build pytest command
    cmd = [
        sys.executable, "-m", "pytest",
        "src/tests/",
        "--tb=short",  # Shorter traceback format
        "-x",  # Stop on first failure
    ]
    
    if verbose:
        cmd.append("-v")
    else:
        cmd.extend(["-q", "--disable-warnings"])
    
    print(f"Running tests from: {project_root}")
    print(f"Command: {' '.join(cmd)}")
    print("-" * 50)
    
    try:
        result = subprocess.run(cmd, cwd=project_root, check=False)
        return result.returncode
    except FileNotFoundError:
        print("Error: pytest not found. Install it with:")
        print("pip install pytest")
        return 1


def main():
    """Main entry point."""
    verbose = "-v" in sys.argv or "--verbose" in sys.argv
    
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__)
        return 0
    
    return run_tests(verbose)


if __name__ == "__main__":
    sys.exit(main())
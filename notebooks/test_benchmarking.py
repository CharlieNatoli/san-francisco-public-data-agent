#!/usr/bin/env python3
"""
Quick test script for the benchmarking system.
Run with: python notebooks/test_benchmarking.py
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from notebooks.benchmarking import run_benchmarks

async def main():
    """Run a quick test of the benchmarking system."""
    print("Testing benchmarking system...")
    print("-" * 50)
    
    try:
        # Run benchmarks with test scenarios
        result = await run_benchmarks(
            scenarios_file="notebooks/test_scenarios.json",
            description="Test run - verifying benchmarking system works"
        )
        
        print("\n" + "=" * 50)
        print("TEST COMPLETED SUCCESSFULLY")
        print("=" * 50)
        print(f"Run ID: {result.run_id}")
        print(f"Results saved to: notebooks/benchmarking_results/{result.run_id}/")
        
        # Show first result details if available
        if result.results:
            first_result = result.results[0]
            print(f"\nFirst scenario result:")
            print(f"  Scenario: {first_result.scenario_id}")
            print(f"  Passed: {first_result.passed}")
            print(f"  Time: {first_result.time_elapsed:.2f}s")
            print(f"  Steps: {first_result.step_count}")
        
        return True
        
    except Exception as e:
        print(f"\nTEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
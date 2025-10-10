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

from evals.evaluations import run_evaluations

async def main():
    """Run a quick test of the benchmarking system."""
    print("Testing benchmarking system...")
    print("-" * 50)
    
    try:
        # Run benchmarks with test scenarios
        result = await run_evaluations(
            scenarios_file="evals/test_scenarios.json",
            description="Test run - verifying benchmarking system works",
            verbose=False
        )
        
        print("\n" + "=" * 50)
        print("TEST COMPLETED SUCCESSFULLY")
        print("=" * 50)
        print(f"Run ID: {result.run_id}")
        print(f"Results saved to: notebooks/benchmarking_results/{result.run_id}/")
        
        # Show all test results
        if result.results:
            print(f"\FAILED TEST RESULTS:")
            print("=" * 50)
            for i, test_result in enumerate(result.results, 1):
                if test_result.passed:
                    continue
                print(f"\n[{i}/{len(result.results)}] Scenario: {test_result.scenario_id}")
                print(f"  Category: {test_result.category}")
                print(f"  Passed: {'✓ YES' if test_result.passed else '✗ NO'}")
                print(f"  Time: {test_result.time_elapsed:.2f}s")
                print(f"  Steps: {test_result.step_count}")
                
                if test_result.error:
                    print(f"  ERROR: {test_result.error}")
                
                print(f"  Criteria evaluations:")
                for eval_res in test_result.evaluations:
                    symbol = "✓" if eval_res.evaluation == "yes" else "✗" if eval_res.evaluation == "no" else "?"
                    print(f"    {symbol} {eval_res.criterion}")
                    print(f"       -> {eval_res.evaluation}: {eval_res.reasoning}")
        
        return True
        
    except Exception as e:
        print(f"\nTEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
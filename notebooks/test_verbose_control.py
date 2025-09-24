#!/usr/bin/env python3
"""
Test script to demonstrate verbose control in benchmarking.
"""

import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from notebooks.benchmarking import run_benchmarks

async def main():
    print("="*60)
    print("TESTING VERBOSE CONTROL")
    print("="*60)
    
    # Create a simple test scenario file
    test_scenarios = [
        {
            "id": "verbose_test",
            "category": "test",
            "prompt": "What is the capital of France?",
            "correctness_criteria": [
                "Response mentions Paris"
            ]
        }
    ]
    
    import json
    test_file = Path("notebooks/verbose_test_scenario.json")
    with open(test_file, 'w') as f:
        json.dump(test_scenarios, f)
    
    print("\n1. Running WITH verbose=True (you'll see agent debug logs):")
    print("-"*40)
    await run_benchmarks(
        scenarios_file=str(test_file),
        description="Verbose ON test",
        verbose=True
    )
    
    print("\n" + "="*60)
    print("\n2. Running WITH verbose=False (agent debug logs suppressed):")
    print("-"*40)
    await run_benchmarks(
        scenarios_file=str(test_file),
        description="Verbose OFF test",
        verbose=False
    )
    
    print("\n" + "="*60)
    print("TEST COMPLETE - Notice the difference in output!")
    print("="*60)

if __name__ == "__main__":
    asyncio.run(main())
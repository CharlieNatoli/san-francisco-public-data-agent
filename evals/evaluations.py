import json
import os
import sys
import asyncio
from datetime import datetime
from uuid import uuid4
from pathlib import Path
import time
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from anthropic import Anthropic
from dotenv import load_dotenv

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))
from src.invoke_agent import process_question
from src.message_types import MessageType

load_dotenv()


@dataclass
class Scenario:
    id: str
    category: str
    prompt: str
    correctness_criteria: List[str]
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Scenario':
        return cls(
            id=data['id'],
            category=data['category'], 
            prompt=data['prompt'],
            correctness_criteria=data['correctness_criteria']
        )


@dataclass 
class EvaluationResult:
    criterion: str
    evaluation: str  # "yes", "no", or "maybe"
    reasoning: str


@dataclass
class ScenarioResult:
    scenario_id: str
    category: str
    prompt: str
    agent_response: str
    full_response: str
    evaluations: List[EvaluationResult]
    time_elapsed: float
    step_count: int
    error: Optional[str] = None
    passed: Optional[bool] = None  # True if all evaluations are "yes"
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'scenario_id': self.scenario_id,
            'category': self.category,
            'prompt': self.prompt,
            'agent_response': self.agent_response,
            'full_response': self.full_response,
            'evaluations': [
                {
                    'criterion': e.criterion,
                    'evaluation': e.evaluation,
                    'reasoning': e.reasoning
                } for e in self.evaluations
            ],
            'time_elapsed': self.time_elapsed,
            'step_count': self.step_count,
            'error': self.error,
            'passed': self.passed
        }


@dataclass
class EvaluationRun:
    run_id: str
    description: str
    timestamp: str
    scenarios_file: str
    results: List[ScenarioResult]
    summary: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'run_id': self.run_id,
            'description': self.description,
            'timestamp': self.timestamp, 
            'scenarios_file': self.scenarios_file,
            'results': [r.to_dict() for r in self.results],
            'summary': self.summary
        }


class Evaluator:
    def __init__(self):
        self.client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        
    def create_evaluation_prompt(self, agent_response: str, criteria: List[str]) -> str:
        """Create a structured prompt for Opus evaluation."""
        prompt = f"""You are evaluating an AI agent's response against specific correctness criteria.

AGENT RESPONSE:
{agent_response}

EVALUATION TASK:
For each criterion below, evaluate whether the agent's response satisfies it.
Answer with ONLY "yes", "no", or "maybe" for each criterion.
- "yes": The criterion is clearly and fully satisfied
- "no": The criterion is clearly not satisfied  
- "maybe": The criterion is partially satisfied or unclear

Provide your evaluation in the following JSON format:
{{
    "evaluations": [
        {{
            "criterion": "<criterion text>", 
            "reasoning": "<1-2 sentence explanation>"
            "evaluation": "<yes/no/maybe>",
        }}
    ]
}}

CRITERIA TO EVALUATE:
"""
        for i, criterion in enumerate(criteria, 1):
            prompt += f"{i}. {criterion}\n"
            
        prompt += "\nProvide your evaluation as valid JSON:"
        
        return prompt
    
    def evaluate_response(self, agent_response: str, criteria: List[str]) -> List[EvaluationResult]:
        """Evaluate agent response against criteria using Claude Opus."""
        prompt = self.create_evaluation_prompt(agent_response, criteria)
        
        try:
            response = self.client.messages.create(
                model="claude-opus-4-1-20250805",  
                max_tokens=1000,
                temperature=0,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            # Parse the JSON response
            result_text = response.content[0].text
            # Find JSON in the response
            import re
            json_match = re.search(r'\{.*\}', result_text, re.DOTALL)
            if json_match:
                evaluation_data = json.loads(json_match.group())
                return [
                    EvaluationResult(
                        criterion=e['criterion'],
                        evaluation=e['evaluation'].lower(),
                        reasoning=e['reasoning']
                    )
                    for e in evaluation_data['evaluations']
                ]
            else:
                # Fallback if JSON parsing fails
                return [
                    EvaluationResult(
                        criterion=criterion,
                        evaluation="error",
                        reasoning="Failed to parse evaluation"
                    )
                    for criterion in criteria
                ]
                
        except Exception as e:
            print(f"Evaluation error: {e}")
            return [
                EvaluationResult(
                    criterion=criterion,
                    evaluation="maybe", 
                    reasoning=f"Evaluation error: {str(e)}"
                )
                for criterion in criteria
            ]


async def collect_agent_response(prompt: str, thread_id: str, verbose: bool = False) -> tuple[str, int, float]:
    """
    Run process_question and collect the full agent response.
    Returns: (full_response, step_count, time_elapsed)
    """
    start_time = time.time()
    final_response = ""
    full_response = []
    step_count = 0
    
    try:
        async for event in process_question(prompt, thread_id, verbose=verbose): 
            # Count steps (tool calls)
            if event['type'] == MessageType.TOOL_CALL.value:
                full_response.append(event['content'])
                step_count += 1

            # Always keep only the latest/final AI summary
            if event['type'] == MessageType.AI_SUMMARY.value:
                full_response.append(event['content'])
                final_response = event['content']

            # Maintain original step counting semantics
            if event['type'] in [MessageType.AI_SUMMARY.value]:
                full_response.append(event['content'])
                step_count += 1

            if event['type'] in [MessageType.AI_THINKING.value, MessageType.TOOL_RESULT.value, MessageType.TOOL_CALL.value]:
                full_response.append(event['content'])
                step_count += 1
        
        time_elapsed = time.time() - start_time
        return final_response.strip(), full_response, step_count, time_elapsed
        
    except Exception as e:
        time_elapsed = time.time() - start_time
        error_msg = f"Error during agent execution: {str(e)}"
        return error_msg, [], step_count, time_elapsed


def save_result_incrementally(result: ScenarioResult, run_id: str, results_dir: Path):
    """Save individual scenario result to disk."""
    # Sanitize scenario_id for safe filename usage
    safe_scenario_id = result.scenario_id.replace("/", "_").replace("\\", "_").replace(":", "_").replace("*", "_").replace("?", "_").replace("<", "_").replace(">", "_").replace("|", "_")
    result_file = results_dir / f"scenario_{safe_scenario_id}.json"
    with open(result_file, 'w') as f:
        json.dump(result.to_dict(), f, indent=2)


def calculate_summary(results: List[ScenarioResult]) -> Dict[str, Any]:
    """Calculate summary statistics for the benchmark run."""
    total_scenarios = len(results)
    passed_scenarios = sum(1 for r in results if r.passed)
    failed_scenarios = sum(1 for r in results if r.passed is False)
    error_scenarios = sum(1 for r in results if r.error is not None)
    
    # Calculate per-category pass rates
    category_stats = {}
    for result in results:
        if result.category not in category_stats:
            category_stats[result.category] = {
                'total': 0,
                'passed': 0,
                'failed': 0,
                'errors': 0
            }
        
        category_stats[result.category]['total'] += 1
        if result.passed:
            category_stats[result.category]['passed'] += 1
        elif result.passed is False:
            category_stats[result.category]['failed'] += 1
        if result.error:
            category_stats[result.category]['errors'] += 1
    
    # Add pass rates to category stats
    for category in category_stats:
        stats = category_stats[category]
        stats['pass_rate'] = stats['passed'] / stats['total'] if stats['total'] > 0 else 0
    
    # Calculate average metrics
    avg_time = sum(r.time_elapsed for r in results) / len(results) if results else 0
    avg_steps = sum(r.step_count for r in results) / len(results) if results else 0
    
    return {
        'total_scenarios': total_scenarios,
        'passed': passed_scenarios,
        'failed': failed_scenarios, 
        'errors': error_scenarios,
        'overall_pass_rate': passed_scenarios / total_scenarios if total_scenarios > 0 else 0,
        'category_stats': category_stats,
        'average_time_seconds': avg_time,
        'average_steps': avg_steps
    }


async def run_evaluations(
    scenarios_file: str = "evals/scenarios.json",
    description: str = "Evaluation run",
    verbose: bool = False
) -> EvaluationRun:
    """
    Run evaluations on a set of scenarios.
    
    Args:
        scenarios_file: Path to JSON file containing scenarios
        description: Description of this evaluation run
        verbose: Whether to show agent debug logs (default False)
        
    Returns:
        EvaluationRun object with all results
    """
    # Generate unique run ID
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + str(uuid4())[:8]
    timestamp = datetime.now().isoformat()
    
    # Setup results directory
    results_dir = Path("evals/eval_results") / run_id
    results_dir.mkdir(parents=True, exist_ok=True)
    
    # Load scenarios
    if not Path(scenarios_file).exists():
        raise FileNotFoundError(f"Scenarios file not found: {scenarios_file}")
    
    with open(scenarios_file, 'r') as f:
        scenarios_data = json.load(f)
    
    scenarios = [Scenario.from_dict(s) for s in scenarios_data]
    print(f"Loaded {len(scenarios)} scenarios from {scenarios_file}")
    
    # Initialize evaluator
    evaluator = Evaluator()
    results = []
    
    # Process each scenario in parallel
    async def process_scenario(scenario, idx, total, verbose):
        print(f"\n[{idx+1}/{total}] Starting scenario: {scenario.id}")
        print(f"  Category: {scenario.category}")
        print(f"  Prompt: {scenario.prompt[:100]}{'...' if len(scenario.prompt) > 100 else ''}")
        
        try:
            # Run agent
            thread_id = f"evaluation_{run_id}_{scenario.id}"
            agent_response, full_response, step_count, time_elapsed = await collect_agent_response(
                scenario.prompt, 
                thread_id,
                verbose=verbose
            )
            
            print(f"[{idx+1}/{total}] Agent completed in {time_elapsed:.2f}s with {step_count} steps")
            
            # Evaluate response
            evaluations = evaluator.evaluate_response(
                agent_response, 
                scenario.correctness_criteria
            )
            
            # Determine if passed (all criteria must be "yes")
            passed = all(e.evaluation == "yes" for e in evaluations)
            
            result = ScenarioResult(
                scenario_id=scenario.id,
                category=scenario.category,
                prompt=scenario.prompt,
                agent_response=agent_response,
                full_response=full_response,
                evaluations=evaluations,
                time_elapsed=time_elapsed,
                step_count=step_count,
                error=None,
                passed=passed
            )
            
            # Print evaluation summary
            print(f"[{idx+1}/{total}] Evaluation: {'✓ PASSED' if passed else '✗ FAILED'}")
            for eval_result in evaluations:
                symbol = "✓" if eval_result.evaluation == "yes" else "✗" if eval_result.evaluation == "no" else "?"
                print(f"    {symbol} {eval_result.criterion[:50]}... -> {eval_result.evaluation}")
            
        except Exception as e:
            print(f"[{idx+1}/{total}] Error processing scenario: {e}")
            result = ScenarioResult(
                scenario_id=scenario.id,
                category=scenario.category,
                prompt=scenario.prompt,
                agent_response="",
                full_response="",
                evaluations=[],
                time_elapsed=0,
                step_count=0,
                error=str(e),
                passed=False
            )
        
        # Save result incrementally
        save_result_incrementally(result, run_id, results_dir)
        print(f"[{idx+1}/{total}] Saved result for {scenario.id}")
        
        return result
    
    # Run all scenarios in parallel
    print(f"Running {len(scenarios)} scenarios in parallel...")
    tasks = [
        process_scenario(scenario, i, len(scenarios), verbose) 
        for i, scenario in enumerate(scenarios)
    ]
    results = await asyncio.gather(*tasks)
    
    # Calculate summary
    summary = calculate_summary(results)
    
    # Print summary
    print("\n" + "="*50)
    print("EVALUATION SUMMARY")
    print("="*50)
    print(f"Overall Pass Rate: {summary['overall_pass_rate']*100:.1f}% ({summary['passed']}/{summary['total_scenarios']})")
    print(f"Errors: {summary['errors']}")
    print(f"Average Time: {summary['average_time_seconds']:.2f}s")
    print(f"Average Steps: {summary['average_steps']:.1f}")
    
    print("\nPer-Category Results:")
    for category, stats in summary['category_stats'].items():
        print(f"  {category}: {stats['pass_rate']*100:.1f}% ({stats['passed']}/{stats['total']})")
    
    # Create evaluation run object
    evaluation_run = EvaluationRun(
        run_id=run_id,
        description=description,
        timestamp=timestamp,
        scenarios_file=scenarios_file,
        results=results,
        summary=summary
    )
    
    # Save complete results
    complete_results_file = results_dir / "complete_results.json"
    with open(complete_results_file, 'w') as f:
        json.dump(evaluation_run.to_dict(), f, indent=2)
    
    print(f"\nComplete results saved to: {complete_results_file}")
    
    return evaluation_run

"""
PlaMol Boolean Workflow Test Runner

This module provides a workflow runner for testing PlaMol on boolean classification tasks.
All agents are initialized with stream=False and no streaming_handler.

The test runner:
- Reads queries and labels from CSV
- Runs workflow to get agent answers
- Parses agent answers to binary (0/1)
- Compares with dataset labels to determine pass/fail
- Saves results iteratively (each result is written immediately after completion)
- Automatic retry mechanism (up to 2 attempts) on workflow failures

Usage:
    python workflow_boolean_test.py input.csv output.csv
    
Features:
    - Iterative CSV updates: Results are saved as they complete, not at the end
    - Progress monitoring: Check output CSV file during execution
    - Crash-safe: Results preserved even if script crashes partway through
    - Auto-retry: Automatically retries failed workflows (max 2 attempts)
    - Retry statistics: Track how many tests required retries
"""

import sys
import csv
import os
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, Tuple

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv
load_dotenv()

from langgraph.graph import StateGraph, END
from PlaMol.Agents.Normalizer.normalizer import NormalizerAgent
from PlaMol.Agents.Structural_Analyzer.structural_analyzer import StructuralAnalyzer
from PlaMol.Agents.Questioner.questioner import QuestionerAgent
from PlaMol.Agents.Scientist.scientist_node import ScientistNode
from PlaMol.Agents.Chief_Scientist.chief_scientist import ChiefScientistAgent
from PlaMol.Agents.PropertyExpert import PropertyExpertAgent
from PlaMol.schemas import GraphState
from PlaMol.config import initialize_global_config
from PlaMol.utils.logger import get_logger


# =============================================================================
# WORKFLOW CREATION
# =============================================================================

def create_workflow():
    """
    Create complete PlaMol workflow with stream=False for all agents.
    
    Workflow: Normalizer -> Structural Analyzer -> Property Expert -> Questioner -> Scientists -> Chief Scientist
    
    Returns:
        Compiled LangGraph workflow
    """
    workflow = StateGraph(GraphState)
    
    # Initialize all agents with stream=False and no streaming_handler
    normalizer = NormalizerAgent(stream=False, streaming_handler=None)
    structural_analyzer = StructuralAnalyzer(stream=False, streaming_handler=None)
    property_expert = PropertyExpertAgent(stream=False, streaming_handler=None)
    questioner = QuestionerAgent(stream=False, streaming_handler=None)
    scientist_node = ScientistNode(
        scientist_ids=["scientist_1", "scientist_2", "scientist_3"],
        stream=False,
        streaming_handler=None
    )
    chief_scientist = ChiefScientistAgent(stream=False, streaming_handler=None)
    
    # Add nodes
    workflow.add_node("normalizer", normalizer)
    workflow.add_node("structural_analyzer", structural_analyzer)
    workflow.add_node("property_expert", property_expert)
    workflow.add_node("questioner", questioner)
    workflow.add_node("scientist_node", scientist_node)
    workflow.add_node("chief_scientist", chief_scientist)
    
    # Define flow
    workflow.set_entry_point("normalizer")
    workflow.add_edge("normalizer", "structural_analyzer")
    workflow.add_edge("structural_analyzer", "property_expert")
    workflow.add_edge("property_expert", "questioner")
    
    # Conditional edge: if knowledge pack has final answer, skip scientists
    def _found_final_answer(state: GraphState) -> bool:
        knowledge_package = state.get("knowledge_package")
        if knowledge_package and knowledge_package.has_final_answer:
            return True
        return False
    
    workflow.add_conditional_edges(
        "questioner",
        lambda s: "chief_scientist" if _found_final_answer(s) else "scientist_node",
        {"chief_scientist": "chief_scientist", "scientist_node": "scientist_node"},
    )
    
    workflow.add_edge("scientist_node", "chief_scientist")
    
    # Conditional edge: continue debate or end
    def _continue_debate(state: GraphState) -> bool:
        phase = state.get("analysis_phase")
        if phase and phase.status == "complete":
            return False
        return True
    
    workflow.add_conditional_edges(
        "chief_scientist",
        lambda s: "scientist_node" if _continue_debate(s) else END,
        {"scientist_node": "scientist_node", END: END},
    )
    
    return workflow.compile()


# =============================================================================
# ANSWER PARSING
# =============================================================================

def parse_answer_to_binary(answer: str) -> int:
    """
    Parse agent answer to binary (0 or 1).
    
    Looks for positive/negative indicators in the answer:
    - Positive (1): "yes", "true", "can", "does", "will", "permeable", "crosses"
    - Negative (0): "no", "false", "cannot", "does not", "will not", "impermeable", "doesn't cross"
    
    Args:
        answer: Agent's short answer string
        
    Returns:
        1 for positive answer, 0 for negative answer
    """
    if not answer or not isinstance(answer, str):
        return 0
    
    answer_lower = answer.lower()
    
    # Check for explicit negative indicators first (more specific)
    negative_patterns = [
        r'\bno\b',
        r'\bfalse\b',
        r'\bunlikely\b',
        r'\bcannot\b',
        r'\bcan\'t\b',
        r'\bdoes not\b',
        r'\bdoesn\'t\b',
        r'\bwill not\b',
        r'\bwon\'t\b',
        r'\bimpermeable\b',
        r'\bunable\b',
        r'\bnot cross\b',
        r'\bnot permeate\b',
        r'\bnot penetrate\b',
        r'\bpoor penetration\b',
        r'\blow permeability\b',
    ]
    
    for pattern in negative_patterns:
        if re.search(pattern, answer_lower):
            return 0
    
    # Check for positive indicators
    positive_patterns = [
        r'\byes\b',
        r'\btrue\b',
        r'\blikely\b',
        r'\bcan\b',
        r'\bdoes\b',
        r'\bwill\b',
        r'\bpermeable\b',
        r'\bcrosses\b',
        r'\bpermeates\b',
        r'\bpenetrates\b',
        r'\bgood penetration\b',
        r'\bhigh permeability\b',
    ]
    
    for pattern in positive_patterns:
        if re.search(pattern, answer_lower):
            return 1
    
    # Default to 0 if uncertain
    return 0


# =============================================================================
# WORKFLOW RUNNER
# =============================================================================

def workflow_runner(query: str, dataset_label: int, logger: Optional[Any] = None) -> Dict[str, Any]:
    """
    Run the complete workflow for a single query and compare with dataset label.
    
    Args:
        query: The user query to process
        dataset_label: Expected label from dataset (0 or 1)
        logger: Optional logger instance
        
    Returns:
        Dictionary containing:
            - query: Original query
            - dataset_label: Expected label from dataset
            - agent_answer: Agent's short answer
            - parsed_answer: Parsed binary answer (0 or 1)
            - passed: Whether agent_answer matches dataset_label
            - success: Boolean indicating workflow completed successfully
            - error: Error message if failed (None if successful)
            - execution_time: Time taken to execute in seconds
    """
    if logger is None:
        logger = get_logger("workflow_boolean_test")
    
    start_time = datetime.now()
    
    try:
        logger.info(f"Processing query: {query}")
        
        # Create workflow
        workflow = create_workflow()
        
        # Initialize state
        initial_state = {
            "raw_input": query,
            "messages": []
        }
        
        # Execute workflow
        result = workflow.invoke(initial_state)
        
        # Extract short answer from final_answer
        final_answer = result.get("final_answer")
        if final_answer and hasattr(final_answer, 'short_answer'):
            agent_answer = final_answer.short_answer
        else:
            agent_answer = "No answer generated"
        
        # Parse answer to binary
        parsed_answer = parse_answer_to_binary(agent_answer)
        
        # Compare with dataset label
        passed = (parsed_answer == dataset_label)
        
        end_time = datetime.now()
        execution_time = (end_time - start_time).total_seconds()
        
        logger.info(f"Query completed successfully in {execution_time:.2f}s")
        logger.info(f"Dataset label: {dataset_label}, Parsed answer: {parsed_answer}, Passed: {passed}")
        
        return {
            "query": query,
            "dataset_label": dataset_label,
            "agent_answer": agent_answer,
            "parsed_answer": parsed_answer,
            "passed": passed,
            "success": True,
            "error": None,
            "execution_time": execution_time
        }
        
    except Exception as e:
        end_time = datetime.now()
        execution_time = (end_time - start_time).total_seconds()
        
        logger.error(f"Query failed: {e}")
        
        return {
            "query": query,
            "dataset_label": dataset_label,
            "agent_answer": "",
            "parsed_answer": 0,
            "passed": False,
            "success": False,
            "error": str(e),
            "execution_time": execution_time
        }


def workflow_runner_with_retry(
    query: str, 
    dataset_label: int, 
    max_attempts: int = 2,
    logger: Optional[Any] = None
) -> Dict[str, Any]:
    """
    Run the workflow with retry mechanism on failure.
    
    This function will retry the workflow if it fails, up to max_attempts times.
    
    Args:
        query: The user query to process
        dataset_label: Expected label from dataset (0 or 1)
        max_attempts: Maximum number of attempts (default: 2)
        logger: Optional logger instance
        
    Returns:
        Dictionary containing result from workflow_runner with additional fields:
            - attempt_number: Which attempt succeeded (1-based)
            - total_attempts: Total number of attempts made
    """
    if logger is None:
        logger = get_logger("workflow_boolean_test")
    
    last_result = None
    
    for attempt in range(1, max_attempts + 1):
        if attempt > 1:
            logger.info(f"Retry attempt {attempt}/{max_attempts} for query: {query[:50]}...")
            print(f"  🔄 Retry attempt {attempt}/{max_attempts}")
        
        result = workflow_runner(query, dataset_label, logger)
        
        # If successful, return immediately
        if result['success']:
            result['attempt_number'] = attempt
            result['total_attempts'] = attempt
            if attempt > 1:
                logger.info(f"Query succeeded on attempt {attempt}")
                print(f"  ✅ Succeeded on retry attempt {attempt}")
            return result
        
        # Store the last result in case all attempts fail
        last_result = result
        
        if attempt < max_attempts:
            logger.warning(f"Attempt {attempt} failed: {result['error']}")
    
    # All attempts failed, return the last result with attempt info
    logger.error(f"All {max_attempts} attempts failed for query: {query[:50]}...")
    last_result['attempt_number'] = max_attempts
    last_result['total_attempts'] = max_attempts
    return last_result


# =============================================================================
# CSV PROCESSING
# =============================================================================

def load_test_cases(csv_path: str) -> list:
    """
    Load test cases from CSV file.
    
    Expected CSV format:
        query,label
        "Does aspirin cross the blood-brain barrier?",1
        "Can penicillin permeate the blood-brain barrier?",0
    
    Args:
        csv_path: Path to input CSV file
        
    Returns:
        List of tuples (query, label)
    """
    test_cases = []
    
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if 'query' not in row or 'label' not in row:
                raise ValueError("CSV must have 'query' and 'label' columns")
            
            query = row['query']
            label = int(row['label'])  # Convert to int
            test_cases.append((query, label))
    
    return test_cases


def initialize_results_csv(output_path: str):
    """
    Initialize results CSV file with headers.
    
    Args:
        output_path: Path to output CSV file
    """
    fieldnames = ['query', 'dataset_label', 'agent_answer', 'parsed_answer', 'passed']
    
    with open(output_path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()


def append_result_to_csv(result: dict, output_path: str):
    """
    Append a single result to the CSV file.
    
    This allows iterative updates so results are saved as they complete.
    
    Args:
        result: Result dictionary from workflow_runner
        output_path: Path to output CSV file
    """
    fieldnames = ['query', 'dataset_label', 'agent_answer', 'parsed_answer', 'passed']
    
    with open(output_path, 'a', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writerow({
            'query': result['query'],
            'dataset_label': result['dataset_label'],
            'agent_answer': result['agent_answer'],
            'parsed_answer': result['parsed_answer'],
            'passed': result['passed']
        })


def save_results(results: list, output_path: str):
    """
    Save all results to CSV file (batch mode).
    
    Note: For iterative updates, use initialize_results_csv() followed by
    append_result_to_csv() for each result.
    
    Output CSV format:
        query,dataset_label,agent_answer,parsed_answer,passed
        "Does aspirin...", 1, "Yes, aspirin crosses the blood-brain barrier", 1, True
        "Can penicillin...", 0, "No, penicillin cannot cross...", 0, True
    
    Args:
        results: List of result dictionaries
        output_path: Path to output CSV file
    """
    fieldnames = ['query', 'dataset_label', 'agent_answer', 'parsed_answer', 'passed']
    
    with open(output_path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        
        for result in results:
            writer.writerow({
                'query': result['query'],
                'dataset_label': result['dataset_label'],
                'agent_answer': result['agent_answer'],
                'parsed_answer': result['parsed_answer'],
                'passed': result['passed']
            })


# =============================================================================
# MAIN FUNCTION
# =============================================================================

def main():
    """
    Main function to run workflow tests from CSV.
    
    Usage:
        python workflow_boolean_test.py input.csv output.csv
    """
    print("="*80)
    print("PLAMOL BOOLEAN WORKFLOW TEST RUNNER")
    print("="*80)
    
    # Check command line arguments
    if len(sys.argv) < 3:
        print("\nUsage: python workflow_boolean_test.py <input.csv> <output.csv>")
        print("\nInput CSV format:")
        print("  query,label")
        print('  "Does aspirin cross the blood-brain barrier?",1')
        print('  "Can penicillin permeate the blood-brain barrier?",0')
        print("\nOutput CSV format:")
        print("  query,dataset_label,agent_answer,parsed_answer,passed")
        sys.exit(1)
    
    input_csv = sys.argv[1]
    output_csv = sys.argv[2]
    
    # Validate input file exists
    if not os.path.exists(input_csv):
        print(f"\n❌ Error: Input file '{input_csv}' not found")
        sys.exit(1)
    
    # Initialize global configuration
    try:
        initialize_global_config()
        print("✅ Global configuration initialized")
    except Exception as e:
        print(f"❌ Failed to initialize configuration: {e}")
        print("Make sure environment variables are set (PLAMOL_LLM_GROQ_API_KEY, TAVILY_API_KEY, etc.)")
        sys.exit(1)
    
    # Initialize logger
    logger = get_logger("workflow_boolean_test")
    
    # Load test cases
    try:
        test_cases = load_test_cases(input_csv)
        print(f"\n✅ Loaded {len(test_cases)} test cases from {input_csv}")
    except Exception as e:
        print(f"\n❌ Failed to load test cases: {e}")
        sys.exit(1)
    
    # Initialize output CSV file with headers
    try:
        initialize_results_csv(output_csv)
        print(f"✅ Initialized output CSV: {output_csv}")
    except Exception as e:
        print(f"\n❌ Failed to initialize output CSV: {e}")
        sys.exit(1)
    
    # Run workflow for each test case
    print(f"\n{'='*80}")
    print("RUNNING WORKFLOW TESTS")
    print(f"{'='*80}\n")
    
    results = []
    for i, (query, label) in enumerate(test_cases, 1):
        print(f"\nTest {i}/{len(test_cases)}")
        print(f"{'-'*80}")
        print(f"Query: {query}")
        print(f"Expected Label: {label}")
        print(f"{'-'*80}")
        
        # Use retry mechanism (max 2 attempts)
        result = workflow_runner_with_retry(query, label, max_attempts=2, logger=logger)
        results.append(result)
        
        # Save result immediately to CSV
        try:
            append_result_to_csv(result, output_csv)
        except Exception as e:
            print(f"⚠️ Warning: Failed to save result to CSV: {e}")
        
        if result['success']:
            status = "✅ PASSED" if result['passed'] else "❌ FAILED"
            print(f"{status} ({result['execution_time']:.2f}s)")
            print(f"Agent Answer: {result['agent_answer']}")
            print(f"Parsed Answer: {result['parsed_answer']}")
            if result.get('total_attempts', 1) > 1:
                print(f"Note: Succeeded after {result['total_attempts']} attempts")
        else:
            print(f"❌ ERROR ({result['execution_time']:.2f}s)")
            print(f"Error: {result['error']}")
            print(f"Failed after {result.get('total_attempts', 1)} attempts")
    
    # Results are already saved iteratively
    print(f"\n{'='*80}")
    print(f"✅ All results saved to {output_csv}")
    print(f"{'='*80}\n")
    
    # Print summary
    successful_runs = sum(1 for r in results if r['success'])
    failed_runs = len(results) - successful_runs
    passed_tests = sum(1 for r in results if r['success'] and r['passed'])
    failed_tests = sum(1 for r in results if r['success'] and not r['passed'])
    total_time = sum(r['execution_time'] for r in results)
    avg_time = total_time / len(results) if results else 0
    accuracy = (passed_tests / successful_runs * 100) if successful_runs > 0 else 0
    
    # Calculate retry statistics
    tests_with_retry = sum(1 for r in results if r.get('total_attempts', 1) > 1)
    tests_succeeded_on_retry = sum(1 for r in results if r['success'] and r.get('total_attempts', 1) > 1)
    
    print("\nSUMMARY")
    print(f"{'='*80}")
    print(f"Total tests: {len(results)}")
    print(f"Successful runs: {successful_runs}")
    print(f"Failed runs: {failed_runs}")
    print(f"Passed tests: {passed_tests}")
    print(f"Failed tests: {failed_tests}")
    print(f"Accuracy: {accuracy:.2f}%")
    print(f"")
    print(f"Retry statistics:")
    print(f"  Tests requiring retry: {tests_with_retry}")
    print(f"  Succeeded on retry: {tests_succeeded_on_retry}")
    print(f"")
    print(f"Total execution time: {total_time:.2f}s")
    print(f"Average execution time: {avg_time:.2f}s")
    print(f"{'='*80}\n")


if __name__ == "__main__":
    main()


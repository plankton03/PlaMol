"""
PlaMol Numeric Workflow Test Runner

This module provides a workflow runner for testing PlaMol on numeric/regression tasks.
All agents are initialized with stream=False and no streaming_handler.

The test runner:
- Reads queries and numeric labels from CSV
- Runs workflow to get agent answers
- Parses agent answers to extract numeric values
- Calculates error metrics (MAE, RMSE, percentage error)
- Saves results iteratively (each result is written immediately after completion)
- Automatic retry mechanism (up to 2 attempts) on workflow failures

Usage:
    python workflow_numeric_test.py input.csv output.csv
    
Features:
    - Iterative CSV updates: Results are saved as they complete, not at the end
    - Progress monitoring: Check output CSV file during execution
    - Crash-safe: Results preserved even if script crashes partway through
    - Auto-retry: Automatically retries failed workflows (max 2 attempts)
    - Error metrics: MAE, RMSE, and percentage error for regression evaluation
"""

import sys
import csv
import os
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, Tuple
import math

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

def parse_answer_to_numeric(answer: str) -> Optional[float]:
    """
    Parse agent answer to extract numeric value.
    
    This function looks for numeric values in various formats:
    - Plain numbers: "42", "3.14", "-0.5"
    - Numbers with units: "42 g/mol", "3.14 Å", "0.5 mg/L"
    - Scientific notation: "1.23e-4", "5.6E+3"
    - Numbers in text: "The value is 42.5"
    - Ranges: "between 40 and 50" (takes midpoint)
    - Approximate: "approximately 42", "about 3.14"
    
    Args:
        answer: Agent's short answer string
        
    Returns:
        Extracted numeric value as float, or None if no number found
    """
    if not answer or not isinstance(answer, str):
        return None
    
    # Remove common text that might interfere
    answer_clean = answer.lower()
    
    # Try to find "between X and Y" pattern and return midpoint
    range_pattern = r'between\s+(-?\d+\.?\d*)\s+and\s+(-?\d+\.?\d*)'
    range_match = re.search(range_pattern, answer_clean)
    if range_match:
        val1 = float(range_match.group(1))
        val2 = float(range_match.group(2))
        return (val1 + val2) / 2.0
    
    # Find all numeric patterns (including scientific notation)
    # Pattern matches: -3.14, 42, 1.23e-4, 5E+3, etc.
    number_pattern = r'-?\d+\.?\d*(?:[eE][+-]?\d+)?'
    numbers = re.findall(number_pattern, answer)
    
    if not numbers:
        return None
    
    # Convert to floats and filter out invalid ones
    valid_numbers = []
    for num_str in numbers:
        try:
            valid_numbers.append(float(num_str))
        except ValueError:
            continue
    
    if not valid_numbers:
        return None
    
    # Return the first valid number found
    # (In most cases, the most relevant number appears first in the answer)
    return valid_numbers[0]


def calculate_errors(parsed_value: Optional[float], dataset_value: float) -> Dict[str, Any]:
    """
    Calculate error metrics between parsed and expected values.
    
    Args:
        parsed_value: Parsed numeric value from agent answer
        dataset_value: Expected value from dataset
        
    Returns:
        Dictionary containing:
            - absolute_error: |parsed - expected|
            - relative_error: absolute_error / |expected| (if expected != 0)
            - percentage_error: relative_error * 100
            - squared_error: (parsed - expected)^2
    """
    if parsed_value is None:
        return {
            'absolute_error': None,
            'relative_error': None,
            'percentage_error': None,
            'squared_error': None
        }
    
    absolute_error = abs(parsed_value - dataset_value)
    squared_error = (parsed_value - dataset_value) ** 2
    
    # Avoid division by zero
    if abs(dataset_value) < 1e-10:
        relative_error = None
        percentage_error = None
    else:
        relative_error = absolute_error / abs(dataset_value)
        percentage_error = relative_error * 100.0
    
    return {
        'absolute_error': absolute_error,
        'relative_error': relative_error,
        'percentage_error': percentage_error,
        'squared_error': squared_error
    }


# =============================================================================
# WORKFLOW RUNNER
# =============================================================================

def workflow_runner(query: str, dataset_value: float, logger: Optional[Any] = None) -> Dict[str, Any]:
    """
    Run the complete workflow for a single query and calculate error metrics.
    
    Args:
        query: The user query to process
        dataset_value: Expected numeric value from dataset
        logger: Optional logger instance
        
    Returns:
        Dictionary containing:
            - query: Original query
            - dataset_value: Expected value from dataset
            - agent_answer: Agent's short answer
            - parsed_value: Parsed numeric value
            - absolute_error: Absolute difference
            - relative_error: Relative error (if dataset_value != 0)
            - percentage_error: Percentage error
            - squared_error: Squared error
            - success: Boolean indicating workflow completed successfully
            - error: Error message if failed (None if successful)
            - execution_time: Time taken to execute in seconds
    """
    if logger is None:
        logger = get_logger("workflow_numeric_test")
    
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
        
        # Parse answer to numeric value
        parsed_value = parse_answer_to_numeric(agent_answer)
        
        # Calculate error metrics
        errors = calculate_errors(parsed_value, dataset_value)
        
        end_time = datetime.now()
        execution_time = (end_time - start_time).total_seconds()
        
        logger.info(f"Query completed successfully in {execution_time:.2f}s")
        logger.info(f"Dataset value: {dataset_value}, Parsed value: {parsed_value}")
        if errors['absolute_error'] is not None:
            logger.info(f"Absolute error: {errors['absolute_error']:.4f}")
        
        return {
            "query": query,
            "dataset_value": dataset_value,
            "agent_answer": agent_answer,
            "parsed_value": parsed_value,
            "absolute_error": errors['absolute_error'],
            "relative_error": errors['relative_error'],
            "percentage_error": errors['percentage_error'],
            "squared_error": errors['squared_error'],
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
            "dataset_value": dataset_value,
            "agent_answer": "",
            "parsed_value": None,
            "absolute_error": None,
            "relative_error": None,
            "percentage_error": None,
            "squared_error": None,
            "success": False,
            "error": str(e),
            "execution_time": execution_time
        }


def workflow_runner_with_retry(
    query: str, 
    dataset_value: float, 
    max_attempts: int = 2,
    logger: Optional[Any] = None
) -> Dict[str, Any]:
    """
    Run the workflow with retry mechanism on failure.
    
    This function will retry the workflow if it fails, up to max_attempts times.
    
    Args:
        query: The user query to process
        dataset_value: Expected numeric value from dataset
        max_attempts: Maximum number of attempts (default: 2)
        logger: Optional logger instance
        
    Returns:
        Dictionary containing result from workflow_runner with additional fields:
            - attempt_number: Which attempt succeeded (1-based)
            - total_attempts: Total number of attempts made
    """
    if logger is None:
        logger = get_logger("workflow_numeric_test")
    
    last_result = None
    
    for attempt in range(1, max_attempts + 1):
        if attempt > 1:
            logger.info(f"Retry attempt {attempt}/{max_attempts} for query: {query[:50]}...")
            print(f"  🔄 Retry attempt {attempt}/{max_attempts}")
        
        result = workflow_runner(query, dataset_value, logger)
        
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
        query,value
        "What is the molecular weight of aspirin?",180.157
        "What is the LogP of ibuprofen?",3.97
    
    Args:
        csv_path: Path to input CSV file
        
    Returns:
        List of tuples (query, value)
    """
    test_cases = []
    
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if 'query' not in row or 'value' not in row:
                raise ValueError("CSV must have 'query' and 'value' columns")
            
            query = row['query']
            value = float(row['value'])  # Convert to float
            test_cases.append((query, value))
    
    return test_cases


def initialize_results_csv(output_path: str):
    """
    Initialize results CSV file with headers.
    
    Args:
        output_path: Path to output CSV file
    """
    fieldnames = ['query', 'dataset_value', 'agent_answer', 'parsed_value', 
                  'absolute_error', 'relative_error', 'percentage_error']
    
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
    fieldnames = ['query', 'dataset_value', 'agent_answer', 'parsed_value', 
                  'absolute_error', 'relative_error', 'percentage_error']
    
    with open(output_path, 'a', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writerow({
            'query': result['query'],
            'dataset_value': result['dataset_value'],
            'agent_answer': result['agent_answer'],
            'parsed_value': result['parsed_value'] if result['parsed_value'] is not None else '',
            'absolute_error': f"{result['absolute_error']:.6f}" if result['absolute_error'] is not None else '',
            'relative_error': f"{result['relative_error']:.6f}" if result['relative_error'] is not None else '',
            'percentage_error': f"{result['percentage_error']:.2f}" if result['percentage_error'] is not None else ''
        })


def save_results(results: list, output_path: str):
    """
    Save all results to CSV file (batch mode).
    
    Note: For iterative updates, use initialize_results_csv() followed by
    append_result_to_csv() for each result.
    
    Output CSV format:
        query,dataset_value,agent_answer,parsed_value,absolute_error,relative_error,percentage_error
        "What is...", 180.157, "The molecular weight is 180.16", 180.16, 0.003000, 0.000017, 0.00
    
    Args:
        results: List of result dictionaries
        output_path: Path to output CSV file
    """
    fieldnames = ['query', 'dataset_value', 'agent_answer', 'parsed_value', 
                  'absolute_error', 'relative_error', 'percentage_error']
    
    with open(output_path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        
        for result in results:
            writer.writerow({
                'query': result['query'],
                'dataset_value': result['dataset_value'],
                'agent_answer': result['agent_answer'],
                'parsed_value': result['parsed_value'] if result['parsed_value'] is not None else '',
                'absolute_error': f"{result['absolute_error']:.6f}" if result['absolute_error'] is not None else '',
                'relative_error': f"{result['relative_error']:.6f}" if result['relative_error'] is not None else '',
                'percentage_error': f"{result['percentage_error']:.2f}" if result['percentage_error'] is not None else ''
            })


# =============================================================================
# MAIN FUNCTION
# =============================================================================

def main():
    """
    Main function to run workflow tests from CSV.
    
    Usage:
        python workflow_numeric_test.py input.csv output.csv
    """
    print("="*80)
    print("PLAMOL NUMERIC WORKFLOW TEST RUNNER")
    print("="*80)
    
    # Check command line arguments
    if len(sys.argv) < 3:
        print("\nUsage: python workflow_numeric_test.py <input.csv> <output.csv>")
        print("\nInput CSV format:")
        print("  query,value")
        print('  "What is the molecular weight of aspirin?",180.157')
        print('  "What is the LogP of ibuprofen?",3.97')
        print("\nOutput CSV format:")
        print("  query,dataset_value,agent_answer,parsed_value,absolute_error,relative_error,percentage_error")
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
    logger = get_logger("workflow_numeric_test")
    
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
    for i, (query, value) in enumerate(test_cases, 1):
        print(f"\nTest {i}/{len(test_cases)}")
        print(f"{'-'*80}")
        print(f"Query: {query}")
        print(f"Expected Value: {value}")
        print(f"{'-'*80}")
        
        # Use retry mechanism (max 2 attempts)
        result = workflow_runner_with_retry(query, value, max_attempts=2, logger=logger)
        results.append(result)
        
        # Save result immediately to CSV
        try:
            append_result_to_csv(result, output_csv)
        except Exception as e:
            print(f"⚠️ Warning: Failed to save result to CSV: {e}")
        
        if result['success']:
            if result['parsed_value'] is not None:
                print(f"✅ Success ({result['execution_time']:.2f}s)")
                print(f"Agent Answer: {result['agent_answer']}")
                print(f"Parsed Value: {result['parsed_value']:.6f}")
                if result['absolute_error'] is not None:
                    print(f"Absolute Error: {result['absolute_error']:.6f}")
                    if result['percentage_error'] is not None:
                        print(f"Percentage Error: {result['percentage_error']:.2f}%")
            else:
                print(f"⚠️ Parsing Failed ({result['execution_time']:.2f}s)")
                print(f"Agent Answer: {result['agent_answer']}")
                print(f"Could not extract numeric value from answer")
            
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
    
    # Calculate summary statistics
    successful_runs = [r for r in results if r['success'] and r['parsed_value'] is not None]
    failed_runs = len(results) - len(successful_runs)
    
    if successful_runs:
        # Calculate MAE (Mean Absolute Error)
        mae = sum(r['absolute_error'] for r in successful_runs) / len(successful_runs)
        
        # Calculate RMSE (Root Mean Squared Error)
        mse = sum(r['squared_error'] for r in successful_runs) / len(successful_runs)
        rmse = math.sqrt(mse)
        
        # Calculate Mean Percentage Error (for non-zero values)
        percentage_errors = [r['percentage_error'] for r in successful_runs if r['percentage_error'] is not None]
        mean_percentage_error = sum(percentage_errors) / len(percentage_errors) if percentage_errors else None
        
        # Calculate retry statistics
        tests_with_retry = sum(1 for r in results if r.get('total_attempts', 1) > 1)
        tests_succeeded_on_retry = sum(1 for r in results if r['success'] and r.get('total_attempts', 1) > 1)
        
        total_time = sum(r['execution_time'] for r in results)
        avg_time = total_time / len(results)
        
        print("\nSUMMARY")
        print(f"{'='*80}")
        print(f"Total tests: {len(results)}")
        print(f"Successful runs: {len(successful_runs)}")
        print(f"Failed runs: {failed_runs}")
        print(f"")
        print(f"Error Metrics:")
        print(f"  Mean Absolute Error (MAE): {mae:.6f}")
        print(f"  Root Mean Squared Error (RMSE): {rmse:.6f}")
        if mean_percentage_error is not None:
            print(f"  Mean Percentage Error: {mean_percentage_error:.2f}%")
        print(f"")
        print(f"Retry statistics:")
        print(f"  Tests requiring retry: {tests_with_retry}")
        print(f"  Succeeded on retry: {tests_succeeded_on_retry}")
        print(f"")
        print(f"Total execution time: {total_time:.2f}s")
        print(f"Average execution time: {avg_time:.2f}s")
        print(f"{'='*80}\n")
    else:
        print("\nSUMMARY")
        print(f"{'='*80}")
        print(f"Total tests: {len(results)}")
        print(f"All tests failed - no error metrics to calculate")
        print(f"{'='*80}\n")


if __name__ == "__main__":
    main()


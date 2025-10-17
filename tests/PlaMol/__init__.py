"""
PlaMol Workflow Testing Package

This package provides workflow testing infrastructure without streaming.
Includes both boolean classification and numeric regression testing.
"""

from .workflow_boolean_test import (
    workflow_runner as boolean_workflow_runner,
    workflow_runner_with_retry as boolean_workflow_runner_with_retry,
    create_workflow as boolean_create_workflow, 
    parse_answer_to_binary,
    initialize_results_csv as boolean_initialize_results_csv,
    append_result_to_csv as boolean_append_result_to_csv,
    save_results as boolean_save_results
)

from .workflow_numeric_test import (
    workflow_runner as numeric_workflow_runner,
    workflow_runner_with_retry as numeric_workflow_runner_with_retry,
    create_workflow as numeric_create_workflow,
    parse_answer_to_numeric,
    calculate_errors,
    initialize_results_csv as numeric_initialize_results_csv,
    append_result_to_csv as numeric_append_result_to_csv,
    save_results as numeric_save_results
)

__all__ = [
    # Boolean testing
    'boolean_workflow_runner',
    'boolean_workflow_runner_with_retry',
    'boolean_create_workflow',
    'parse_answer_to_binary',
    'boolean_initialize_results_csv',
    'boolean_append_result_to_csv',
    'boolean_save_results',
    
    # Numeric testing
    'numeric_workflow_runner',
    'numeric_workflow_runner_with_retry',
    'numeric_create_workflow',
    'parse_answer_to_numeric',
    'calculate_errors',
    'numeric_initialize_results_csv',
    'numeric_append_result_to_csv',
    'numeric_save_results',
]


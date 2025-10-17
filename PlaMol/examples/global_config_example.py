#!/usr/bin/env python3
"""
Global Configuration Usage Example

This example demonstrates how to use the global configuration system
in the PlaMol application.
"""

import os
import sys

# Add the parent directory to the path so we can import PlaMol
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PlaMol.global_config import config, init_config, get_environment, is_debug


def main():
    """Demonstrate global configuration usage."""
    
    print("=" * 60)
    print("PlaMol Global Configuration Example")
    print("=" * 60)
    
    # Method 1: Initialize configuration explicitly
    print("\n1. Initializing configuration...")
    cfg = init_config('development')  # or None for auto-detection
    print(f"   Environment: {cfg.environment}")
    print(f"   Debug mode: {cfg.debug}")
    
    # Method 2: Access configuration through the global proxy
    print("\n2. Accessing configuration through global proxy...")
    print(f"   Log level: {config.logging.level}")
    print(f"   Log to file: {config.logging.log_to_file}")
    print(f"   Log to console: {config.logging.log_to_console}")
    
    # Method 3: Access agent configurations
    print("\n3. Agent configurations...")
    for agent_name, agent_config in config.agents.items():
        print(f"   {agent_name}: enabled={agent_config['enabled']}, "
              f"provider={agent_config['llm_provider']}, "
              f"model={agent_config['model']}")
    
    # Method 4: Access LLM provider configurations
    print("\n4. LLM provider configurations...")
    print(f"   Groq API key: {'*' * 20}...{config.groq.api_key[-4:]}")
    print(f"   Groq timeout: {config.groq.timeout}s")
    print(f"   Metis API key: {'*' * 20}...{config.metis.api_key[-4:]}")
    print(f"   Metis base URL: {config.metis.base_url}")
    
    # Method 5: Use convenience functions
    print("\n5. Using convenience functions...")
    print(f"   get_environment(): {get_environment()}")
    print(f"   is_debug(): {is_debug()}")
    
    # Method 6: Access specific agent settings
    print("\n6. Specific agent settings...")
    normalizer_config = config.agents['normalizer']
    print(f"   Normalizer temperature: {normalizer_config['temperature']}")
    print(f"   Normalizer timeout: {normalizer_config['timeout']}s")
    
    questioner_config = config.agents['questioner']
    print(f"   Questioner max attempts: {questioner_config['max_attempts']}")
    print(f"   Questioner reflection enabled: {questioner_config['reflection_enabled']}")
    
    scientist_config = config.agents['scientist']
    print(f"   Scientist IDs: {scientist_config['scientist_ids']}")
    print(f"   Scientist parallel execution: {scientist_config['enable_parallel_execution']}")
    
    # Method 7: Access tool configurations
    print("\n7. Tool configurations...")
    print(f"   Tavily API key: {'*' * 20}...{config.search.tavily_api_key[-4:]}")
    print(f"   Max search results: {config.search.max_search_results}")
    print(f"   Search timeout: {config.search.search_timeout}s")
    
    # Method 8: Access system settings
    print("\n8. System settings...")
    print(f"   Max concurrent agents: {config.max_concurrent_agents}")
    print(f"   Default timeout: {config.default_timeout}s")
    print(f"   Enable caching: {config.enable_caching}")
    print(f"   Enable metrics: {config.enable_metrics}")
    
    print("\n" + "=" * 60)
    print("Global configuration example completed!")
    print("=" * 60)


if __name__ == "__main__":
    main()


"""
Global Configuration Module

This module provides a simple interface to access the global configuration
from anywhere in the PlaMol application without needing to import the full config module.

Usage:
    from PlaMol.global_config import config
    
    # Access system configuration
    print(config.environment)
    print(config.debug)
    
    # Access agent configurations
    normalizer_config = config.agents['normalizer']
    print(normalizer_config['enabled'])
    
    # Access LLM configurations
    groq_config = config.groq
    print(groq_config.api_key)
    
    # Access logging configuration
    logging_config = config.logging
    print(logging_config.level)
"""

import os
from typing import Optional
from .config import (
    initialize_global_config,
    get_global_config,
    reload_global_config,
    reset_global_config,
    SystemConfig
)


class GlobalConfigProxy:
    """
    Proxy class that provides easy access to the global configuration.
    
    This class acts as a facade over the global configuration system,
    making it easy to access configuration from anywhere in the application.
    """
    
    def __init__(self):
        self._config = None
        self._initialized = False
    
    def initialize(self, environment: Optional[str] = None) -> SystemConfig:
        """
        Initialize the global configuration.
        
        Args:
            environment: Environment name (optional)
            
        Returns:
            SystemConfig: Loaded configuration
        """
        self._config = initialize_global_config(environment)
        self._initialized = True
        return self._config
    
    def reload(self, environment: Optional[str] = None) -> SystemConfig:
        """
        Reload the global configuration.
        
        Args:
            environment: Environment name (optional)
            
        Returns:
            SystemConfig: Reloaded configuration
        """
        self._config = reload_global_config(environment)
        return self._config
    
    def reset(self):
        """Reset the global configuration (useful for testing)."""
        reset_global_config()
        self._config = None
        self._initialized = False
    
    @property
    def config(self) -> SystemConfig:
        """
        Get the current global configuration.
        
        Returns:
            SystemConfig: Current configuration
            
        Raises:
            RuntimeError: If configuration hasn't been initialized
        """
        if not self._initialized:
            # Auto-initialize if not already done
            self.initialize()
        return get_global_config()
    
    # Proxy all attributes to the underlying config
    def __getattr__(self, name):
        return getattr(self.config, name)
    
    def __getitem__(self, key):
        return self.config[key]
    
    def __contains__(self, key):
        return key in self.config
    
    def __iter__(self):
        return iter(self.config)
    
    def __len__(self):
        return len(self.config)
    
    def __repr__(self):
        if self._initialized:
            return f"GlobalConfigProxy(environment={self.config.environment})"
        else:
            return "GlobalConfigProxy(not initialized)"


# Create the global configuration proxy instance
config = GlobalConfigProxy()


def init_config(environment: Optional[str] = None) -> SystemConfig:
    """
    Initialize the global configuration system.
    
    This is the main entry point for initializing the global configuration.
    Call this once at application startup.
    
    Args:
        environment: Environment name (optional)
        
    Returns:
        SystemConfig: Loaded configuration
    """
    return config.initialize(environment)


def reload_config(environment: Optional[str] = None) -> SystemConfig:
    """
    Reload the global configuration.
    
    Args:
        environment: Environment name (optional)
        
    Returns:
        SystemConfig: Reloaded configuration
    """
    return config.reload(environment)


def reset_config():
    """Reset the global configuration (useful for testing)."""
    config.reset()


# Convenience functions for common configuration access
def get_environment() -> str:
    """Get the current environment name."""
    return config.environment


def is_debug() -> bool:
    """Check if debug mode is enabled."""
    return config.debug


def get_log_level() -> str:
    """Get the current log level."""
    return config.logging.level


def get_agent_config(agent_name: str) -> dict:
    """Get configuration for a specific agent."""
    return config.agents[agent_name]


def get_llm_provider_config(provider: str):
    """Get LLM configuration for a specific provider."""
    if provider == 'groq':
        return config.groq
    elif provider == 'metis':
        return config.metis
    elif provider == 'openai':
        if config.openai is None:
            raise KeyError("OpenAI configuration not available")
        return config.openai
    else:
        raise KeyError(f"Unknown LLM provider: {provider}")


# Auto-initialize if environment variables are set
if os.getenv('PLAMOL_ENV') or os.getenv('PLAMOL_LLM_GROQ_API_KEY'):
    try:
        config.initialize()
    except Exception:
        # Ignore initialization errors during import
        # Configuration will be initialized when explicitly called
        pass


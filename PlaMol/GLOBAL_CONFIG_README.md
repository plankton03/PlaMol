# Global Configuration System

The PlaMol application now features a centralized global configuration system that provides easy access to all configuration settings from anywhere in the application.

## 🎯 Overview

The global configuration system consists of:

1. **GlobalConfig Singleton**: A singleton class that manages the configuration lifecycle
2. **GlobalConfigProxy**: A convenient proxy that provides easy access to configuration
3. **Convenience Functions**: Helper functions for common configuration access patterns
4. **Backward Compatibility**: All existing configuration functions continue to work

## 🚀 Quick Start

### Basic Usage

```python
from PlaMol.global_config import config, init_config

# Initialize configuration (call once at startup)
init_config('development')  # or None for auto-detection

# Access configuration anywhere in your code
print(f"Environment: {config.environment}")
print(f"Debug mode: {config.debug}")
print(f"Log level: {config.logging.level}")

# Access agent configurations
normalizer_config = config.agents['normalizer']
print(f"Normalizer enabled: {normalizer_config['enabled']}")

# Access LLM configurations
groq_config = config.groq
print(f"Groq API key: {groq_config.api_key}")
```

### Auto-Initialization

The configuration automatically initializes when environment variables are detected:

```python
# Just import and use - no explicit initialization needed
from PlaMol.global_config import config
print(f"Environment: {config.environment}")
```

## 📋 Configuration Access Methods

### 1. Direct Access via Global Proxy

```python
from PlaMol.global_config import config

# System configuration
config.environment
config.debug
config.max_concurrent_agents
config.default_timeout

# Logging configuration
config.logging.level
config.logging.log_to_file
config.logging.log_to_console

# LLM provider configurations
config.groq.api_key
config.groq.timeout
config.metis.api_key
config.metis.base_url
config.openai.api_key  # if configured

# Agent configurations
config.agents['normalizer']['enabled']
config.agents['questioner']['max_attempts']
config.agents['scientist']['scientist_ids']
config.agents['chief_scientist']['consensus_threshold']
config.agents['structural_analyzer']['descriptors']

# Tool configurations
config.search.tavily_api_key
config.search.max_search_results
```

### 2. Convenience Functions

```python
from PlaMol.global_config import (
    get_environment,
    is_debug,
    get_log_level,
    get_agent_config,
    get_llm_provider_config
)

# System information
environment = get_environment()
debug_mode = is_debug()
log_level = get_log_level()

# Agent configuration
normalizer_config = get_agent_config('normalizer')
questioner_config = get_agent_config('questioner')

# LLM provider configuration
groq_config = get_llm_provider_config('groq')
metis_config = get_llm_provider_config('metis')
```

### 3. Traditional Functions (Backward Compatibility)

```python
from PlaMol.config import (
    get_config,
    get_agent_config,
    get_llm_config,
    get_logging_config,
    get_normalizer_config,
    get_questioner_config,
    get_scientist_config,
    get_chief_scientist_config,
    get_structural_analyzer_config
)

# These continue to work as before
config = get_config()
normalizer_config = get_normalizer_config()
groq_config = get_llm_config('groq')
```

## 🔧 Initialization

### Explicit Initialization

```python
from PlaMol.global_config import init_config

# Initialize with specific environment
config = init_config('development')
config = init_config('test')
config = init_config('production')

# Initialize with auto-detection
config = init_config()  # Uses PLAMOL_ENV or defaults to 'development'
```

### Auto-Initialization

The configuration automatically initializes when:
- Environment variables are detected (`PLAMOL_ENV` or `PLAMOL_LLM_GROQ_API_KEY`)
- The global proxy is accessed for the first time

```python
# This will auto-initialize if not already done
from PlaMol.global_config import config
print(config.environment)
```

## 🔄 Configuration Management

### Reload Configuration

```python
from PlaMol.global_config import reload_config

# Reload with same environment
config = reload_config()

# Reload with different environment
config = reload_config('production')
```

### Reset Configuration (Testing)

```python
from PlaMol.global_config import reset_config

# Reset for testing
reset_config()
```

## 🏗️ Architecture

### GlobalConfig Singleton

```python
class GlobalConfig:
    """Singleton that manages configuration lifecycle."""
    
    def initialize(environment: Optional[str] = None) -> SystemConfig
    def get() -> SystemConfig
    def reload(environment: Optional[str] = None) -> SystemConfig
    def reset()
```

### GlobalConfigProxy

```python
class GlobalConfigProxy:
    """Proxy that provides easy access to configuration."""
    
    def __init__(self)
    def initialize(environment: Optional[str] = None) -> SystemConfig
    def reload(environment: Optional[str] = None) -> SystemConfig
    def reset()
    
    # Proxy all attributes to underlying config
    def __getattr__(self, name)
    def __getitem__(self, key)
    def __contains__(self, key)
```

## 📁 File Structure

```
PlaMol/
├── config.py              # Original configuration system
├── global_config.py       # Global configuration module
├── GLOBAL_CONFIG_README.md # This documentation
└── examples/
    └── global_config_example.py # Usage example
```

## 🔍 Configuration Structure

The configuration follows this hierarchy:

```python
config = {
    'environment': str,
    'debug': bool,
    'logging': {
        'level': str,
        'log_to_file': bool,
        'log_to_console': bool,
        'log_dir': str,
        'max_file_size': int,
        'backup_count': int
    },
    'groq': {
        'api_key': str,
        'base_url': str,
        'max_tokens': int,
        'timeout': int,
        'max_retries': int
    },
    'metis': { ... },
    'openai': { ... },  # Optional
    'search': {
        'tavily_api_key': str,
        'max_search_results': int,
        'search_timeout': int,
        'enable_caching': bool,
        'cache_ttl': int
    },
    'agents': {
        'normalizer': { ... },
        'questioner': { ... },
        'scientist': { ... },
        'chief_scientist': { ... },
        'structural_analyzer': { ... }
    },
    'max_concurrent_agents': int,
    'default_timeout': int,
    'enable_caching': bool,
    'enable_metrics': bool
}
```

## 🧪 Testing

### Unit Testing

```python
from PlaMol.global_config import reset_config, init_config

def test_config():
    # Reset configuration
    reset_config()
    
    # Initialize with test environment
    config = init_config('test')
    
    # Test configuration
    assert config.environment == 'test'
    assert config.debug == False
    
    # Reset after test
    reset_config()
```

### Integration Testing

```python
def test_agent_initialization():
    from PlaMol.global_config import config
    
    # Test that agents can access configuration
    from PlaMol.Agents.Normalizer.normalizer import NormalizerAgent
    
    agent = NormalizerAgent()
    # Agent should have access to global configuration
    assert agent.config is not None
```

## 🚨 Error Handling

### Configuration Not Initialized

```python
from PlaMol.global_config import config

try:
    print(config.environment)
except RuntimeError as e:
    print(f"Configuration not initialized: {e}")
    # Initialize configuration
    config.initialize()
```

### Missing Environment Variables

```python
try:
    config = init_config()
except ValueError as e:
    print(f"Missing required environment variables: {e}")
    # Handle missing configuration
```

## 💡 Best Practices

### 1. Initialize Early

```python
# In your main application file
from PlaMol.global_config import init_config

def main():
    # Initialize configuration at startup
    init_config()
    
    # Rest of your application
    run_application()
```

### 2. Use Global Proxy

```python
# Good: Use global proxy
from PlaMol.global_config import config
print(config.environment)

# Avoid: Import full config module for simple access
from PlaMol.config import get_config
config = get_config()
print(config.environment)
```

### 3. Handle Configuration Errors

```python
from PlaMol.global_config import config

try:
    api_key = config.groq.api_key
except RuntimeError:
    print("Configuration not initialized")
except KeyError:
    print("Groq configuration not available")
```

### 4. Use Convenience Functions

```python
# Good: Use convenience functions
from PlaMol.global_config import get_environment, is_debug

if is_debug():
    print(f"Running in {get_environment()} mode")

# Avoid: Direct access for simple values
from PlaMol.global_config import config
if config.debug:
    print(f"Running in {config.environment} mode")
```

## 🔄 Migration Guide

### From Old Configuration System

**Before:**
```python
from PlaMol.config import get_config

config = get_config()
print(config.environment)
```

**After:**
```python
from PlaMol.global_config import config

print(config.environment)
```

### Agent Configuration Access

**Before:**
```python
from PlaMol.config import get_agent_config

normalizer_config = get_agent_config('normalizer')
print(normalizer_config['enabled'])
```

**After:**
```python
from PlaMol.global_config import config

print(config.agents['normalizer']['enabled'])
```

## 🎉 Benefits

1. **Centralized Access**: Single point of access to all configuration
2. **Easy Integration**: Simple import and use pattern
3. **Automatic Initialization**: No need to manually initialize in most cases
4. **Backward Compatibility**: Existing code continues to work
5. **Type Safety**: Full Pydantic model support with type hints
6. **Testing Support**: Easy reset and reload for testing
7. **Environment Management**: Support for multiple environments
8. **Performance**: Configuration loaded once and cached globally

## 📞 Support

For questions or issues with the global configuration system, please refer to:

1. This documentation
2. The example script: `PlaMol/examples/global_config_example.py`
3. The original configuration system: `PlaMol/config.py`
4. Agent-specific documentation in each agent directory


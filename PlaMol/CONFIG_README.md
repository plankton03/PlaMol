# PlaMol Configuration System

This document describes the comprehensive configuration system for the PlaMol multi-agent molecular analysis platform.

## Overview

The configuration system uses Pydantic models for type safety and validation, with environment-specific loading support. It centralizes all system settings including LLM providers, agent configurations, logging, and feature flags.

## Quick Start

```python
from PlaMol.config import get_config, load_config

# Load configuration for specific environment
config = load_config("development")

# Or get cached configuration
config = get_config()

# Access specific configurations
print(f"Environment: {config.environment}")
print(f"Debug mode: {config.debug}")
print(f"Groq model: {config.groq.model}")
```

## Environment Files

Create environment-specific configuration files:

### .env.development
```bash
# Environment
PLAMOL_ENV=development
PLAMOL_DEBUG=true

# Logging
PLAMOL_LOG_LEVEL=DEBUG
PLAMOL_LOG_TO_FILE=true
PLAMOL_LOG_TO_CONSOLE=true

# Groq LLM
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.1-8b-instant

# Metis LLM
METIS_API_KEY=your_metis_api_key_here
METIS_BASE_URL=https://api.metis.ai/v1
METIS_MODEL=gpt-3.5-turbo-0125

# Search
TAVILY_API_KEY=your_tavily_api_key_here
TAVILY_MAX_RESULTS=10

# Agents
NORMALIZER_ENABLED=true
QUESTIONER_ENABLED=true
SCIENTIST_ENABLED=true
CHIEF_SCIENTIST_ENABLED=true
STRUCTURAL_ANALYZER_ENABLED=true
```

### .env.test
```bash
# Environment
PLAMOL_ENV=test
PLAMOL_DEBUG=false

# Logging (More restrictive for tests)
PLAMOL_LOG_LEVEL=WARNING
PLAMOL_LOG_TO_CONSOLE=false

# Faster settings for tests
GROQ_TIMEOUT=15
NORMALIZER_MAX_ITERATIONS=2
QUESTIONER_MAX_ITERATIONS=3
```

### .env.production
```bash
# Environment
PLAMOL_ENV=production
PLAMOL_DEBUG=false

# Logging (Production settings)
PLAMOL_LOG_LEVEL=ERROR
PLAMOL_LOG_TO_CONSOLE=false
PLAMOL_LOG_DIR=/var/log/plamol

# Production models
GROQ_MODEL=llama-3.3-70b-versatile
METIS_MODEL=gpt-4

# Higher limits for production
PLAMOL_MAX_CONCURRENT_AGENTS=10
PLAMOL_DEFAULT_TIMEOUT=600
```

## Configuration Structure

### SystemConfig
Main configuration model containing all system settings:

- **environment**: development, test, or production
- **debug**: Enable debug mode
- **logging**: Logging configuration
- **groq**: Groq LLM provider settings
- **metis**: Metis LLM provider settings
- **openai**: OpenAI LLM provider settings (optional)
- **search**: Search service configuration
- **agents**: Agent-specific configurations organized by agent name
- **structural_analyzer**: Structural analyzer specific settings
- **max_concurrent_agents**: System concurrency limit
- **default_timeout**: Default operation timeout
- **enable_caching**: System-wide caching toggle
- **enable_metrics**: Metrics collection toggle

### Agent-Specific Configurations

Each agent now has its own specialized configuration model with agent-specific parameters:

#### NormalizerAgentConfig
- **name**: Agent identifier
- **description**: Agent purpose
- **enabled**: Whether agent is active
- **llm_provider**: Which LLM provider to use
- **temperature**: LLM temperature setting
- **timeout**: Agent execution timeout
- **extract_molecule_ref_prompt**: Prompt key for molecule reference extraction
- **extract_task_prompt**: Prompt key for task extraction
- **enable_pubchem_lookup**: Enable PubChem API lookup for molecule enrichment
- **pubchem_timeout**: PubChem API timeout in seconds

#### QuestionerAgentConfig
- **name**: Agent identifier
- **description**: Agent purpose
- **enabled**: Whether agent is active
- **llm_provider**: Which LLM provider to use
- **temperature**: LLM temperature setting
- **timeout**: Agent execution timeout
- **max_attempts**: Maximum attempts for knowledge gathering loop
- **reflection_enabled**: Enable reflection to identify knowledge gaps
- **planner_enabled**: Enable planning to generate sub-questions
- **search_enabled**: Enable search to gather answers
- **max_sub_questions**: Maximum number of sub-questions to generate
- **search_attempts_per_question**: Maximum search attempts per sub-question

#### ScientistAgentConfig
- **name**: Agent identifier
- **description**: Agent purpose
- **enabled**: Whether agent is active
- **llm_provider**: Which LLM provider to use
- **temperature**: LLM temperature setting
- **timeout**: Agent execution timeout
- **scientist_ids**: List of scientist IDs for diverse perspectives
- **min_scientists**: Minimum number of scientists to run
- **max_scientists**: Maximum number of scientists to run
- **enable_parallel_execution**: Enable parallel execution of multiple scientists
- **response_format**: Response format for LLM (json_object or text)

#### ChiefScientistAgentConfig
- **name**: Agent identifier
- **description**: Agent purpose
- **enabled**: Whether agent is active
- **llm_provider**: Which LLM provider to use
- **temperature**: LLM temperature setting
- **timeout**: Agent execution timeout
- **min_reports_for_consensus**: Minimum number of scientist reports needed for consensus
- **consensus_threshold**: Threshold for consensus agreement (0.0-1.0)
- **enable_feedback_loop**: Enable feedback loop for iterative improvement
- **max_feedback_iterations**: Maximum feedback iterations

#### StructuralAnalyzerAgentConfig
- **name**: Agent identifier
- **description**: Agent purpose
- **enabled**: Whether agent is active
- **llm_provider**: Which LLM provider to use
- **temperature**: LLM temperature setting
- **timeout**: Agent execution timeout
- **enable_parallel_processing**: Enable parallel processing of analysis components
- **max_processing_time**: Maximum processing time in seconds
- **enable_caching**: Enable caching of analysis results
- **cache_ttl**: Cache time-to-live in seconds

### LLMProviderConfig
Configuration for LLM providers:

- **api_key**: Provider API key
- **base_url**: Custom base URL (optional)
- **model**: Model name
- **max_tokens**: Maximum tokens to generate
- **timeout**: Request timeout
- **max_retries**: Retry attempts

**Note**: Temperature is controlled at the agent level, not the provider level.

## Usage Examples

### Basic Usage
```python
from PlaMol.config import get_config

config = get_config()
print(f"Current environment: {config.environment}")
```

### Agent-Specific Configuration
```python
from PlaMol.config import (
    get_config,
    get_normalizer_config,
    get_questioner_config,
    get_scientist_config,
    get_chief_scientist_config,
    get_structural_analyzer_config
)

# Access agents through the main config
config = get_config()
print(f"Available agents: {list(config.agents.keys())}")

# Get specific agent configurations (returns typed config objects)
normalizer_config = get_normalizer_config()
print(f"Normalizer PubChem lookup: {normalizer_config.enable_pubchem_lookup}")

questioner_config = get_questioner_config()
print(f"Questioner max attempts: {questioner_config.max_attempts}")
print(f"Questioner max sub-questions: {questioner_config.max_sub_questions}")

scientist_config = get_scientist_config()
print(f"Scientist IDs: {scientist_config.scientist_ids}")
print(f"Scientist parallel execution: {scientist_config.enable_parallel_execution}")

chief_scientist_config = get_chief_scientist_config()
print(f"Chief scientist consensus threshold: {chief_scientist_config.consensus_threshold}")

structural_analyzer_config = get_structural_analyzer_config()
print(f"Structural analyzer parallel processing: {structural_analyzer_config.enable_parallel_processing}")

# Direct access to agent configs (returns raw dict)
normalizer_raw = config.agents['normalizer']
print(f"Normalizer enabled: {normalizer_raw['enabled']}")
```

### LLM Provider Configuration
```python
from PlaMol.config import get_llm_config

groq_config = get_llm_config("groq")
print(f"Groq model: {groq_config.model}")
print(f"Groq API key: {groq_config.api_key[:10]}...")
```

### Environment-Specific Loading
```python
from PlaMol.config import load_config

# Load specific environment
dev_config = load_config("development")
test_config = load_config("test")
prod_config = load_config("production")
```

### Reloading Configuration
```python
from PlaMol.config import reload_config

# Reload configuration (useful for testing)
config = reload_config("test")
```

## Environment Variables

### Required Variables

#### System Configuration
- `PLAMOL_ENV`: Environment name (default: development)
- `PLAMOL_DEBUG`: Debug mode (default: false)

#### LLM Providers
- `PLAMOL_LLM_GROQ_API_KEY`: Groq API key
- `PLAMOL_LLM_METIS_API_KEY`: Metis API key
- `PLAMOL_LLM_METIS_BASE_URL`: Metis API base URL

#### Tools
- `PLAMOL_TOOL_TAVILY_API_KEY`: Tavily search API key

### Optional Variables

#### System Configuration
- `PLAMOL_LOG_LEVEL`: Log level (default: INFO)
- `PLAMOL_LOG_TO_FILE`: Enable file logging (default: true)
- `PLAMOL_LOG_TO_CONSOLE`: Enable console logging (default: true)
- `PLAMOL_LOG_DIR`: Log directory (default: ./logs)
- `PLAMOL_MAX_CONCURRENT_AGENTS`: Maximum concurrent agents (default: 5)
- `PLAMOL_DEFAULT_TIMEOUT`: Default timeout in seconds (default: 300)
- `PLAMOL_ENABLE_CACHING`: Enable system-wide caching (default: true)
- `PLAMOL_ENABLE_METRICS`: Enable metrics collection (default: false)

#### LLM Providers
- `PLAMOL_LLM_GROQ_BASE_URL`: Groq base URL (optional)
- `PLAMOL_LLM_GROQ_MAX_TOKENS`: Groq max tokens (optional)
- `PLAMOL_LLM_GROQ_TIMEOUT`: Groq timeout in seconds (default: 30)
- `PLAMOL_LLM_GROQ_MAX_RETRIES`: Groq max retries (default: 3)
- `PLAMOL_LLM_METIS_MAX_TOKENS`: Metis max tokens (optional)
- `PLAMOL_LLM_METIS_TIMEOUT`: Metis timeout in seconds (default: 30)
- `PLAMOL_LLM_METIS_MAX_RETRIES`: Metis max retries (default: 3)
- `PLAMOL_LLM_OPENAI_API_KEY`: OpenAI API key (optional)
- `PLAMOL_LLM_OPENAI_BASE_URL`: OpenAI base URL (optional)
- `PLAMOL_LLM_OPENAI_MAX_TOKENS`: OpenAI max tokens (optional)
- `PLAMOL_LLM_OPENAI_TIMEOUT`: OpenAI timeout in seconds (default: 30)
- `PLAMOL_LLM_OPENAI_MAX_RETRIES`: OpenAI max retries (default: 3)

**Note**: Temperature and model settings are controlled at the agent level, not the provider level. Each agent can use a different model from the same or different providers.

### Agent-Specific Variables

#### Normalizer Agent
- `PLAMOL_AGENT_NORMALIZER_ENABLED`: Enable normalizer agent
- `PLAMOL_AGENT_NORMALIZER_LLM_PROVIDER`: LLM provider (default: groq)
- `PLAMOL_AGENT_NORMALIZER_MODEL`: Model name (default: llama-3.1-8b-instant)
- `PLAMOL_AGENT_NORMALIZER_TEMPERATURE`: Normalizer temperature setting
- `PLAMOL_AGENT_NORMALIZER_TIMEOUT`: Normalizer timeout in seconds
- `PLAMOL_AGENT_NORMALIZER_MOLECULE_REF_PROMPT`: Prompt key for molecule reference extraction
- `PLAMOL_AGENT_NORMALIZER_TASK_PROMPT`: Prompt key for task extraction
- `PLAMOL_AGENT_NORMALIZER_PUBCHEM_LOOKUP`: Enable PubChem API lookup
- `PLAMOL_AGENT_NORMALIZER_PUBCHEM_TIMEOUT`: PubChem API timeout in seconds

#### Questioner Agent
- `PLAMOL_AGENT_QUESTIONER_ENABLED`: Enable questioner agent
- `PLAMOL_AGENT_QUESTIONER_LLM_PROVIDER`: LLM provider (default: groq)
- `PLAMOL_AGENT_QUESTIONER_MODEL`: Model name (default: llama-3.1-8b-instant)
- `PLAMOL_AGENT_QUESTIONER_TEMPERATURE`: Questioner temperature setting
- `PLAMOL_AGENT_QUESTIONER_TIMEOUT`: Questioner timeout in seconds
- `PLAMOL_AGENT_QUESTIONER_MAX_ATTEMPTS`: Maximum attempts for knowledge gathering loop
- `PLAMOL_AGENT_QUESTIONER_REFLECTION_ENABLED`: Enable reflection to identify knowledge gaps
- `PLAMOL_AGENT_QUESTIONER_PLANNER_ENABLED`: Enable planning to generate sub-questions
- `PLAMOL_AGENT_QUESTIONER_SEARCH_ENABLED`: Enable search to gather answers
- `PLAMOL_AGENT_QUESTIONER_MAX_SUB_QUESTIONS`: Maximum number of sub-questions to generate
- `PLAMOL_AGENT_QUESTIONER_SEARCH_ATTEMPTS`: Maximum search attempts per sub-question

#### Scientist Agent
- `PLAMOL_AGENT_SCIENTIST_ENABLED`: Enable scientist agent
- `PLAMOL_AGENT_SCIENTIST_LLM_PROVIDER`: LLM provider (default: groq)
- `PLAMOL_AGENT_SCIENTIST_MODEL`: Model name (default: llama-3.1-8b-instant)
- `PLAMOL_AGENT_SCIENTIST_TEMPERATURE`: Scientist temperature setting
- `PLAMOL_AGENT_SCIENTIST_TIMEOUT`: Scientist timeout in seconds
- `PLAMOL_AGENT_SCIENTIST_IDS`: Comma-separated list of scientist IDs
- `PLAMOL_AGENT_SCIENTIST_MIN_COUNT`: Minimum number of scientists to run
- `PLAMOL_AGENT_SCIENTIST_MAX_COUNT`: Maximum number of scientists to run
- `PLAMOL_AGENT_SCIENTIST_PARALLEL_EXECUTION`: Enable parallel execution of multiple scientists
- `PLAMOL_AGENT_SCIENTIST_RESPONSE_FORMAT`: Response format for LLM (json_object or text)

#### Chief Scientist Agent
- `PLAMOL_AGENT_CHIEF_SCIENTIST_ENABLED`: Enable chief scientist agent
- `PLAMOL_AGENT_CHIEF_SCIENTIST_LLM_PROVIDER`: LLM provider (default: groq)
- `PLAMOL_AGENT_CHIEF_SCIENTIST_MODEL`: Model name (default: llama-3.1-8b-instant)
- `PLAMOL_AGENT_CHIEF_SCIENTIST_TEMPERATURE`: Chief scientist temperature setting
- `PLAMOL_AGENT_CHIEF_SCIENTIST_TIMEOUT`: Chief scientist timeout in seconds
- `PLAMOL_AGENT_CHIEF_SCIENTIST_MIN_REPORTS`: Minimum number of scientist reports needed for consensus
- `PLAMOL_AGENT_CHIEF_SCIENTIST_CONSENSUS_THRESHOLD`: Threshold for consensus agreement (0.0-1.0)
- `PLAMOL_AGENT_CHIEF_SCIENTIST_FEEDBACK_LOOP`: Enable feedback loop for iterative improvement
- `PLAMOL_AGENT_CHIEF_SCIENTIST_MAX_FEEDBACK_ITERATIONS`: Maximum feedback iterations

#### Structural Analyzer Agent
- `PLAMOL_AGENT_STRUCTURAL_ANALYZER_ENABLED`: Enable structural analyzer agent
- `PLAMOL_AGENT_STRUCTURAL_ANALYZER_LLM_PROVIDER`: LLM provider (default: groq)
- `PLAMOL_AGENT_STRUCTURAL_ANALYZER_MODEL`: Model name (default: llama-3.1-8b-instant)
- `PLAMOL_AGENT_STRUCTURAL_ANALYZER_TEMPERATURE`: Structural analyzer temperature setting
- `PLAMOL_AGENT_STRUCTURAL_ANALYZER_TIMEOUT`: Structural analyzer timeout in seconds
- `PLAMOL_AGENT_STRUCTURAL_ANALYZER_PARALLEL_PROCESSING`: Enable parallel processing of analysis components
- `PLAMOL_AGENT_STRUCTURAL_ANALYZER_MAX_PROCESSING_TIME`: Maximum processing time in seconds
- `PLAMOL_AGENT_STRUCTURAL_ANALYZER_ENABLE_CACHING`: Enable caching of analysis results
- `PLAMOL_AGENT_STRUCTURAL_ANALYZER_CACHE_TTL`: Cache time-to-live in seconds

### Structural Analyzer Variables
- `SA_DESCRIPTORS`: Compute molecular descriptors
- `SA_RING_STATS`: Compute ring statistics
- `SA_FRAGMENTS`: Compute fragment analysis
- `SA_BRICS`: Include BRICS decomposition
- `SA_MURCKO`: Include Murcko scaffolds
- `SA_RDKIT_FRAGMENT_FLAGS`: Compute RDKit fragment flags
- `SA_SMARTS_CATALOG`: Compute SMARTS catalog matches

## Validation

The configuration system includes comprehensive validation:

- **Type validation**: All fields are properly typed
- **Range validation**: Numeric fields have appropriate ranges
- **Required field validation**: Required fields must be present
- **Environment validation**: Environment must be valid
- **Consistency validation**: Configuration consistency checks

## Error Handling

The system provides clear error messages for common issues:

```python
try:
    config = load_config("development")
except ValueError as e:
    print(f"Configuration error: {e}")
```

Common errors:
- Missing required environment variables
- Invalid environment names
- Invalid configuration values
- File not found errors

## Best Practices

1. **Environment Files**: Use separate .env files for each environment
2. **Secrets Management**: Never commit API keys to version control
3. **Default Values**: Use sensible defaults for optional settings
4. **Validation**: Always validate configuration before use
5. **Caching**: Use `get_config()` for cached access, `load_config()` for fresh loading
6. **Testing**: Use test environment with minimal settings for faster tests

## Migration from Current System

To migrate existing code:

1. Replace direct `os.getenv()` calls with configuration access
2. Update agent initialization to use configuration
3. Replace hardcoded values with configuration settings
4. Update environment variable names to match new system

### Before
```python
api_key = os.getenv("GROQ_API_KEY")
model = "llama-3.1-8b-instant"
temperature = 0.1
```

### After
```python
from PlaMol.config import get_llm_config

groq_config = get_llm_config("groq")
api_key = groq_config.api_key
model = groq_config.model
temperature = groq_config.temperature
```

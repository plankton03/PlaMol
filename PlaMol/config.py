"""
PlaMol Configuration System

This module provides a comprehensive configuration system for the PlaMol multi-agent
molecular analysis platform. It supports environment-specific configurations and
centralized management of all system settings.
"""

import os
import logging
from pathlib import Path
from typing import Optional, Dict, Any, List, Literal
from pydantic import BaseModel, Field, field_validator, model_validator
from dotenv import load_dotenv


# =============================================================================
# CONFIGURATION MODELS
# =============================================================================

class LoggingConfig(BaseModel):
    """Logging configuration settings."""
    
    level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO", 
        description="Logging level"
    )
    log_to_file: bool = Field(
        default=True, 
        description="Whether to log to file"
    )
    log_to_console: bool = Field(
        default=True, 
        description="Whether to log to console"
    )
    log_dir: Optional[str] = Field(
        default=None, 
        description="Directory for log files (defaults to ./logs)"
    )
    max_file_size: int = Field(
        default=10 * 1024 * 1024,  # 10MB
        description="Maximum log file size in bytes"
    )
    backup_count: int = Field(
        default=5,
        description="Number of backup log files to keep"
    )


class LLMProviderConfig(BaseModel):
    """Configuration for LLM providers."""
    
    api_key: str = Field(..., description="API key for the provider")
    base_url: Optional[str] = Field(
        default=None, 
        description="Base URL for the API (if different from default)"
    )
    max_tokens: Optional[int] = Field(
        default=None, 
        description="Maximum tokens to generate"
    )
    timeout: int = Field(
        default=30, 
        description="Request timeout in seconds"
    )
    max_retries: int = Field(
        default=3, 
        description="Maximum number of retries"
    )


class SearchConfig(BaseModel):
    """Configuration for search services."""
    
    tavily_api_key: str = Field(..., description="Tavily API key for web search")
    max_search_results: int = Field(
        default=10, 
        description="Maximum number of search results to return"
    )
    search_timeout: int = Field(
        default=30, 
        description="Search request timeout in seconds"
    )
    enable_caching: bool = Field(
        default=True, 
        description="Enable search result caching"
    )
    cache_ttl: int = Field(
        default=3600, 
        description="Cache time-to-live in seconds"
    )


class LitSearchToolConfig(BaseModel):
    """Configuration for literature search tool."""
    
    enabled: bool = Field(default=True, description="Whether literature search tool is enabled")
    llm_provider: str = Field(default="groq", description="LLM provider for keyword extraction")
    model: str = Field(default="llama-3.3-70b-versatile", description="Model for keyword extraction")
    temperature: float = Field(
        default=0.3,
        ge=0.0,
        le=2.0,
        description="Temperature for keyword extraction"
    )
    max_search_results: int = Field(
        default=10,
        description="Maximum number of papers to return from PubMed search"
    )
    top_k_papers: int = Field(
        default=5,
        description="Number of top papers to select via vector search"
    )
    top_k_chunks: int = Field(
        default=5,
        description="Number of top chunks to retrieve for Q&A"
    )
    chunk_size: int = Field(
        default=1000,
        description="Size of text chunks for knowledge base"
    )
    chunk_overlap: int = Field(
        default=200,
        description="Overlap between text chunks"
    )
    enable_pdf_download: bool = Field(
        default=True,
        description="Enable PDF download for papers"
    )
    cache_dir: Optional[str] = Field(
        default=None,
        description="Directory for caching PDFs (defaults to temp directory)"
    )
    cache_max_size_mb: int = Field(
        default=500,
        description="Maximum size of PDF cache in megabytes"
    )
    cache_max_age_days: int = Field(
        default=30,
        description="Maximum age of cached PDFs in days"
    )
    embedding_model: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2",
        description="HuggingFace embedding model for vector search"
    )
    similarity_threshold: float = Field(
        default=0.3,
        ge=0.0,
        le=1.0,
        description="Minimum similarity score for paper relevance"
    )


class BbbpPredictorToolConfig(BaseModel):
    """Configuration for BBBP (Blood-Brain Barrier Penetration) predictor tool."""
    
    enabled: bool = Field(default=True, description="Whether BBBP predictor tool is enabled")
    lazy_init: bool = Field(
        default=True,
        description="Lazy load model (load on first use)"
    )


class PropertyPredictorToolConfig(BaseModel):
    """Base configuration for property predictor tools."""
    
    enabled: bool = Field(default=True, description="Whether tool is enabled")
    lazy_init: bool = Field(
        default=True,
        description="Lazy load model (load on first use)"
    )


# Specific property predictor configs (all use same base config)
class HivInhibitorPredictorToolConfig(PropertyPredictorToolConfig):
    """Configuration for HIV inhibitor predictor tool."""
    pass


class LogdPredictorToolConfig(PropertyPredictorToolConfig):
    """Configuration for LogD predictor tool."""
    pass


class SideEffectPredictorToolConfig(PropertyPredictorToolConfig):
    """Configuration for side effect predictor tool."""
    pass


class SolubilityPredictorToolConfig(PropertyPredictorToolConfig):
    """Configuration for solubility predictor tool."""
    pass


class ToxicityPredictorToolConfig(PropertyPredictorToolConfig):
    """Configuration for toxicity predictor tool."""
    pass


class FunctionalGroupsToolConfig(BaseModel):
    """Configuration for functional groups identification tool."""
    
    enabled: bool = Field(default=True, description="Whether functional groups tool is enabled")


# =============================================================================
# AGENT-SPECIFIC CONFIGURATION MODELS
# =============================================================================

class BaseAgentConfig(BaseModel):
    """Base configuration for all agents."""
    
    name: str = Field(..., description="Agent name")
    description: str = Field(..., description="Agent description")
    enabled: bool = Field(default=True, description="Whether agent is enabled")
    llm_provider: str = Field(..., description="LLM provider to use")
    model: str = Field(..., description="Model name to use for this agent")
    temperature: float = Field(
        default=0.1, 
        ge=0.0, 
        le=2.0, 
        description="Temperature for this agent"
    )
    timeout: int = Field(
        default=300, 
        description="Agent execution timeout in seconds"
    )


class NormalizerAgentConfig(BaseAgentConfig):
    """Configuration for the normalizer agent."""
    
    extract_molecule_ref_prompt: str = Field(
        default="extract_molecule_ref_v1",
        description="Prompt key for molecule reference extraction"
    )
    extract_task_prompt: str = Field(
        default="extract_task_v1",
        description="Prompt key for task extraction"
    )
    enable_pubchem_lookup: bool = Field(
        default=True,
        description="Enable PubChem API lookup for molecule enrichment"
    )
    pubchem_timeout: int = Field(
        default=10,
        description="PubChem API timeout in seconds"
    )


class QuestionerAgentConfig(BaseAgentConfig):
    """Configuration for the questioner agent."""
    
    max_attempts: int = Field(
        default=5,
        description="Maximum attempts for knowledge gathering loop"
    )
    reflection_enabled: bool = Field(
        default=True,
        description="Enable reflection to identify knowledge gaps"
    )
    planner_enabled: bool = Field(
        default=True,
        description="Enable planning to generate sub-questions"
    )
    search_enabled: bool = Field(
        default=True,
        description="Enable search to gather answers"
    )
    max_sub_questions: int = Field(
        default=10,
        description="Maximum number of sub-questions to generate"
    )
    search_attempts_per_question: int = Field(
        default=3,
        description="Maximum search attempts per sub-question"
    )


class ScientistAgentConfig(BaseAgentConfig):
    """Configuration for the scientist agent."""
    
    scientist_ids: List[str] = Field(
        default_factory=lambda: ["scientist_1", "scientist_2", "scientist_3"],
        description="List of scientist IDs for diverse perspectives"
    )
    min_scientists: int = Field(
        default=1,
        description="Minimum number of scientists to run"
    )
    max_scientists: int = Field(
        default=5,
        description="Maximum number of scientists to run"
    )
    enable_parallel_execution: bool = Field(
        default=True,
        description="Enable parallel execution of multiple scientists"
    )
    response_format: str = Field(
        default="json_object",
        description="Response format for LLM (json_object or text)"
    )


class ChiefScientistAgentConfig(BaseAgentConfig):
    """Configuration for the chief scientist agent."""
    
    min_reports_for_consensus: int = Field(
        default=2,
        description="Minimum number of scientist reports needed for consensus"
    )
    consensus_threshold: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="Threshold for consensus agreement (0.0-1.0)"
    )
    enable_feedback_loop: bool = Field(
        default=True,
        description="Enable feedback loop for iterative improvement"
    )
    max_feedback_iterations: int = Field(
        default=3,
        description="Maximum feedback iterations"
    )


class StructuralAnalyzerAgentConfig(BaseAgentConfig):
    """Configuration for the structural analyzer agent."""
    
    # Agent-specific settings
    enable_parallel_processing: bool = Field(
        default=True,
        description="Enable parallel processing of analysis components"
    )
    max_processing_time: int = Field(
        default=120,
        description="Maximum processing time in seconds"
    )
    enable_caching: bool = Field(
        default=True,
        description="Enable caching of analysis results"
    )
    cache_ttl: int = Field(
        default=3600,
        description="Cache time-to-live in seconds"
    )
    
    # Analysis component settings
    descriptors: bool = Field(default=True, description="Compute molecular descriptors")
    ring_stats: bool = Field(default=True, description="Compute ring system statistics")
    fragments: bool = Field(default=True, description="Compute fragment analysis")
    brics: bool = Field(default=True, description="Include BRICS decomposition")
    murcko: bool = Field(default=True, description="Include Murcko scaffolds")
    rdkit_fragment_flags: bool = Field(
        default=True, 
        description="Compute RDKit fragment flags"
    )
    smarts_catalog: bool = Field(
        default=True, 
        description="Compute SMARTS catalog matches"
    )
    smarts_return_atom_indices: bool = Field(
        default=True, 
        description="Return atom indices for SMARTS matches"
    )
    return_all_fragment_smiles: bool = Field(
        default=False, 
        description="Return SMILES for all fragments"
    )
    return_zero_rdkit_flags: bool = Field(
        default=False, 
        description="Include zero-count RDKit flags"
    )


# Legacy AgentConfig for backward compatibility
class AgentConfig(BaseAgentConfig):
    """Legacy configuration for individual agents (deprecated)."""
    
    max_iterations: int = Field(
        default=10, 
        description="Maximum iterations for agent loops (deprecated - use agent-specific configs)"
    )




class SystemConfig(BaseModel):
    """Main system configuration model."""
    
    # Environment settings
    environment: Literal["development", "test", "production"] = Field(
        default="development", 
        description="Current environment"
    )
    debug: bool = Field(
        default=False, 
        description="Enable debug mode"
    )
    
    # Logging configuration
    logging: LoggingConfig = Field(
        default_factory=LoggingConfig, 
        description="Logging settings"
    )
    
    # LLM Provider configurations
    groq: LLMProviderConfig = Field(..., description="Groq LLM configuration")
    metis: LLMProviderConfig = Field(..., description="Metis LLM configuration")
    openai: Optional[LLMProviderConfig] = Field(
        default=None, 
        description="OpenAI LLM configuration (optional)"
    )
    
    # Agent configurations
    agents: Dict[str, Any] = Field(
        default_factory=dict, 
        description="Agent configurations with specific types for each agent"
    )
    
    # Tool configurations
    lit_search: Optional[LitSearchToolConfig] = Field(
        default_factory=LitSearchToolConfig,
        description="Literature search tool configuration"
    )
    bbbp_predictor: Optional[BbbpPredictorToolConfig] = Field(
        default_factory=BbbpPredictorToolConfig,
        description="BBBP predictor tool configuration"
    )
    hiv_inhibitor_predictor: Optional[HivInhibitorPredictorToolConfig] = Field(
        default_factory=HivInhibitorPredictorToolConfig,
        description="HIV inhibitor predictor tool configuration"
    )
    logd_predictor: Optional[LogdPredictorToolConfig] = Field(
        default_factory=LogdPredictorToolConfig,
        description="LogD predictor tool configuration"
    )
    side_effect_predictor: Optional[SideEffectPredictorToolConfig] = Field(
        default_factory=SideEffectPredictorToolConfig,
        description="Side effect predictor tool configuration"
    )
    solubility_predictor: Optional[SolubilityPredictorToolConfig] = Field(
        default_factory=SolubilityPredictorToolConfig,
        description="Solubility predictor tool configuration"
    )
    toxicity_predictor: Optional[ToxicityPredictorToolConfig] = Field(
        default_factory=ToxicityPredictorToolConfig,
        description="Toxicity predictor tool configuration"
    )
    functional_groups: Optional[FunctionalGroupsToolConfig] = Field(
        default_factory=FunctionalGroupsToolConfig,
        description="Functional groups identification tool configuration"
    )
    search: Optional[SearchConfig] = Field(
        default=None,
        description="Search service configuration (Tavily)"
    )
    
    # System performance settings
    max_concurrent_agents: int = Field(
        default=5, 
        description="Maximum concurrent agent executions"
    )
    default_timeout: int = Field(
        default=300, 
        description="Default timeout for operations in seconds"
    )
    
    # Feature flags
    enable_caching: bool = Field(
        default=True, 
        description="Enable system-wide caching"
    )
    enable_metrics: bool = Field(
        default=False, 
        description="Enable metrics collection"
    )
    
    @field_validator('environment')
    @classmethod
    def validate_environment(cls, v):
        """Validate environment setting."""
        if v not in ['development', 'test', 'production']:
            raise ValueError('Environment must be one of: development, test, production')
        return v
    
    @model_validator(mode='after')
    def validate_config(self):
        """Validate overall configuration consistency."""
        # In production, disable debug mode
        if self.environment == 'production' and self.debug:
            self.debug = False
            logging.warning("Debug mode disabled in production environment")
        
        # Set appropriate log level based on environment
        if self.environment == 'development' and not self.debug:
            self.logging.level = 'INFO'
        elif self.environment == 'test':
            self.logging.level = 'WARNING'
        elif self.environment == 'production':
            self.logging.level = 'ERROR'
        
        return self


# =============================================================================
# CONFIGURATION LOADER
# =============================================================================

def load_config(environment: Optional[str] = None) -> SystemConfig:
    """
    Load configuration from environment variables and files.
    
    Args:
        environment: Environment name (development, test, production).
                    If None, will be determined from PLAMOL_ENV or default to 'development'
    
    Returns:
        SystemConfig: Loaded configuration object
        
    Raises:
        ValueError: If required configuration is missing
        FileNotFoundError: If environment file is not found
    """
    
    # Determine environment
    if environment is None:
        environment = os.getenv('PLAMOL_ENV', 'development')
    
    # Load environment-specific .env file
    env_file = f'.env.{environment}'
    if os.path.exists(env_file):
        load_dotenv(env_file)
        print(f"Loaded configuration from {env_file}")
    else:
        # Fallback to default .env file
        if os.path.exists('.env'):
            load_dotenv('.env')
            print("Loaded configuration from .env")
        else:
            print("No .env file found, using environment variables only")
    
    # Load configuration from environment variables
    config_data = _load_from_env(environment)
    
    try:
        return SystemConfig(**config_data)
    except Exception as e:
        raise ValueError(f"Failed to load configuration: {e}")


def _load_from_env(environment: str) -> Dict[str, Any]:
    """Load configuration data from environment variables."""
    
    # Helper function to get required env var
    def get_required(key: str) -> str:
        value = os.getenv(key)
        if not value:
            raise ValueError(f"Required environment variable {key} is not set")
        return value
    
    # Helper function to get optional env var with default
    def get_optional(key: str, default: Any = None) -> Any:
        value = os.getenv(key)
        if value is None:
            return default
        # Convert string booleans
        if value.lower() in ('true', 'false'):
            return value.lower() == 'true'
        # Convert string numbers
        if value.isdigit():
            return int(value)
        if value.replace('.', '').isdigit():
            return float(value)
        return value
    
    def get_optional_list(key: str, default: List[str] = None) -> List[str]:
        """Get environment variable as a comma-separated list."""
        if default is None:
            default = []
        value = os.getenv(key)
        if value is None:
            return default
        # Split by comma and strip whitespace
        return [item.strip() for item in value.split(',') if item.strip()]
    
    # Build configuration data
    config_data = {
        'environment': environment,
        'debug': get_optional('PLAMOL_DEBUG', environment == 'development'),
        
        'logging': {
            'level': get_optional('PLAMOL_LOG_LEVEL', 'INFO'),
            'log_to_file': get_optional('PLAMOL_LOG_TO_FILE', True),
            'log_to_console': get_optional('PLAMOL_LOG_TO_CONSOLE', True),
            'log_dir': get_optional('PLAMOL_LOG_DIR'),
            'max_file_size': get_optional('PLAMOL_LOG_MAX_FILE_SIZE', 10 * 1024 * 1024),
            'backup_count': get_optional('PLAMOL_LOG_BACKUP_COUNT', 5),
        },
        
        'groq': {
            'api_key': get_required('PLAMOL_LLM_GROQ_API_KEY'),
            'base_url': get_optional('PLAMOL_LLM_GROQ_BASE_URL'),
            'max_tokens': get_optional('PLAMOL_LLM_GROQ_MAX_TOKENS'),
            'timeout': get_optional('PLAMOL_LLM_GROQ_TIMEOUT', 30),
            'max_retries': get_optional('PLAMOL_LLM_GROQ_MAX_RETRIES', 3),
        },
        
        'metis': {
            'api_key': get_required('PLAMOL_LLM_METIS_API_KEY'),
            'base_url': get_required('PLAMOL_LLM_METIS_BASE_URL'),
            'max_tokens': get_optional('PLAMOL_LLM_METIS_MAX_TOKENS'),
            'timeout': get_optional('PLAMOL_LLM_METIS_TIMEOUT', 30),
            'max_retries': get_optional('PLAMOL_LLM_METIS_MAX_RETRIES', 3),
        },
        
        'agents': {
            'normalizer': {
                'name': 'normalizer',
                'description': 'Normalize the raw input to a molecule reference and create a task',
                'enabled': get_optional('PLAMOL_AGENT_NORMALIZER_ENABLED', True),
                'llm_provider': get_optional('PLAMOL_AGENT_NORMALIZER_LLM_PROVIDER', 'groq'),
                'model': get_optional('PLAMOL_AGENT_NORMALIZER_MODEL', 'llama-3.1-8b-instant'),
                'temperature': get_optional('PLAMOL_AGENT_NORMALIZER_TEMPERATURE', 0.1),
                'timeout': get_optional('PLAMOL_AGENT_NORMALIZER_TIMEOUT', 60),
                'extract_molecule_ref_prompt': get_optional('PLAMOL_AGENT_NORMALIZER_MOLECULE_REF_PROMPT', 'extract_molecule_ref_v1'),
                'extract_task_prompt': get_optional('PLAMOL_AGENT_NORMALIZER_TASK_PROMPT', 'extract_task_v1'),
                'enable_pubchem_lookup': get_optional('PLAMOL_AGENT_NORMALIZER_PUBCHEM_LOOKUP', True),
                'pubchem_timeout': get_optional('PLAMOL_AGENT_NORMALIZER_PUBCHEM_TIMEOUT', 10),
            },
            'questioner': {
                'name': 'questioner',
                'description': 'Generate and refine questions for knowledge gathering',
                'enabled': get_optional('PLAMOL_AGENT_QUESTIONER_ENABLED', True),
                'llm_provider': get_optional('PLAMOL_AGENT_QUESTIONER_LLM_PROVIDER', 'groq'),
                'model': get_optional('PLAMOL_AGENT_QUESTIONER_MODEL', 'llama-3.1-8b-instant'),
                'temperature': get_optional('PLAMOL_AGENT_QUESTIONER_TEMPERATURE', 0.1),
                'timeout': get_optional('PLAMOL_AGENT_QUESTIONER_TIMEOUT', 300),
                'max_attempts': get_optional('PLAMOL_AGENT_QUESTIONER_MAX_ATTEMPTS', 5),
                'allow_early_stop': get_optional('PLAMOL_AGENT_ALLOW_EARLY_STOP', False),
                'reflection_enabled': get_optional('PLAMOL_AGENT_QUESTIONER_REFLECTION_ENABLED', True),
                'planner_enabled': get_optional('PLAMOL_AGENT_QUESTIONER_PLANNER_ENABLED', True),
                'search_enabled': get_optional('PLAMOL_AGENT_QUESTIONER_SEARCH_ENABLED', True),
                'max_sub_questions': get_optional('PLAMOL_AGENT_QUESTIONER_MAX_SUB_QUESTIONS', 10),
                'search_attempts_per_question': get_optional('PLAMOL_AGENT_QUESTIONER_SEARCH_ATTEMPTS', 3),
                # Search configuration (Tavily)
                'tavily_api_key': get_required('PLAMOL_TOOL_TAVILY_API_KEY'),
                'max_search_results': get_optional('PLAMOL_TOOL_TAVILY_MAX_RESULTS', 5),
                'search_depth': get_optional('PLAMOL_TOOL_TAVILY_SEARCH_DEPTH', 'advanced'),
            },
            'scientist': {
                'name': 'scientist',
                'description': 'Perform scientific reasoning and analysis',
                'enabled': get_optional('PLAMOL_AGENT_SCIENTIST_ENABLED', True),
                'llm_provider': get_optional('PLAMOL_AGENT_SCIENTIST_LLM_PROVIDER', 'groq'),
                'model': get_optional('PLAMOL_AGENT_SCIENTIST_MODEL', 'llama-3.1-8b-instant'),
                'temperature': get_optional('PLAMOL_AGENT_SCIENTIST_TEMPERATURE', 0.1),
                'timeout': get_optional('PLAMOL_AGENT_SCIENTIST_TIMEOUT', 300),
                'scientist_ids': get_optional_list('PLAMOL_AGENT_SCIENTIST_IDS', ['scientist_1', 'scientist_2', 'scientist_3']),
                'min_scientists': get_optional('PLAMOL_AGENT_SCIENTIST_MIN_COUNT', 1),
                'max_scientists': get_optional('PLAMOL_AGENT_SCIENTIST_MAX_COUNT', 5),
                'enable_parallel_execution': get_optional('PLAMOL_AGENT_SCIENTIST_PARALLEL_EXECUTION', True),
                'response_format': get_optional('PLAMOL_AGENT_SCIENTIST_RESPONSE_FORMAT', 'json_object'),
            },
            'chief_scientist': {
                'name': 'chief_scientist',
                'description': 'Review and synthesize multiple scientist reports',
                'enabled': get_optional('PLAMOL_AGENT_CHIEF_SCIENTIST_ENABLED', True),
                'llm_provider': get_optional('PLAMOL_AGENT_CHIEF_SCIENTIST_LLM_PROVIDER', 'groq'),
                'model': get_optional('PLAMOL_AGENT_CHIEF_SCIENTIST_MODEL', 'llama-3.1-8b-instant'),
                'temperature': get_optional('PLAMOL_AGENT_CHIEF_SCIENTIST_TEMPERATURE', 0.1),
                'timeout': get_optional('PLAMOL_AGENT_CHIEF_SCIENTIST_TIMEOUT', 180),
                'min_reports_for_consensus': get_optional('PLAMOL_AGENT_CHIEF_SCIENTIST_MIN_REPORTS', 2),
                'consensus_threshold': get_optional('PLAMOL_AGENT_CHIEF_SCIENTIST_CONSENSUS_THRESHOLD', 0.7),
                'enable_feedback_loop': get_optional('PLAMOL_AGENT_CHIEF_SCIENTIST_FEEDBACK_LOOP', True),
                'max_feedback_iterations': get_optional('PLAMOL_AGENT_CHIEF_SCIENTIST_MAX_FEEDBACK_ITERATIONS', 3),
                'allow_early_stop': get_optional('PLAMOL_AGENT_ALLOW_EARLY_STOP', False),
            },
            'structural_analyzer': {
                'name': 'structural_analyzer',
                'description': 'Comprehensive molecular structural analysis',
                'enabled': get_optional('PLAMOL_AGENT_STRUCTURAL_ANALYZER_ENABLED', True),
                'llm_provider': get_optional('PLAMOL_AGENT_STRUCTURAL_ANALYZER_LLM_PROVIDER', 'groq'),
                'model': get_optional('PLAMOL_AGENT_STRUCTURAL_ANALYZER_MODEL', 'llama-3.1-8b-instant'),
                'temperature': get_optional('PLAMOL_AGENT_STRUCTURAL_ANALYZER_TEMPERATURE', 0.1),
                'timeout': get_optional('PLAMOL_AGENT_STRUCTURAL_ANALYZER_TIMEOUT', 120),
                'enable_parallel_processing': get_optional('PLAMOL_AGENT_STRUCTURAL_ANALYZER_PARALLEL_PROCESSING', True),
                'max_processing_time': get_optional('PLAMOL_AGENT_STRUCTURAL_ANALYZER_MAX_PROCESSING_TIME', 120),
                'enable_caching': get_optional('PLAMOL_AGENT_STRUCTURAL_ANALYZER_ENABLE_CACHING', True),
                'cache_ttl': get_optional('PLAMOL_AGENT_STRUCTURAL_ANALYZER_CACHE_TTL', 3600),
                # Analysis component settings (merged from structural_analyzer_tool)
                'descriptors': get_optional('PLAMOL_AGENT_STRUCTURAL_ANALYZER_DESCRIPTORS', True),
                'ring_stats': get_optional('PLAMOL_AGENT_STRUCTURAL_ANALYZER_RING_STATS', True),
                'fragments': get_optional('PLAMOL_AGENT_STRUCTURAL_ANALYZER_FRAGMENTS', True),
                'brics': get_optional('PLAMOL_AGENT_STRUCTURAL_ANALYZER_BRICS', True),
                'murcko': get_optional('PLAMOL_AGENT_STRUCTURAL_ANALYZER_MURCKO', True),
                'rdkit_fragment_flags': get_optional('PLAMOL_AGENT_STRUCTURAL_ANALYZER_RDKIT_FRAGMENT_FLAGS', True),
                'smarts_catalog': get_optional('PLAMOL_AGENT_STRUCTURAL_ANALYZER_SMARTS_CATALOG', True),
                'smarts_return_atom_indices': get_optional('PLAMOL_AGENT_STRUCTURAL_ANALYZER_SMARTS_ATOM_INDICES', True),
                'return_all_fragment_smiles': get_optional('PLAMOL_AGENT_STRUCTURAL_ANALYZER_ALL_FRAGMENT_SMILES', False),
                'return_zero_rdkit_flags': get_optional('PLAMOL_AGENT_STRUCTURAL_ANALYZER_ZERO_RDKIT_FLAGS', False),
            },
            'property_expert': {
                'name': 'property_expert',
                'description': 'Intelligent GNN tool selector for molecular property prediction',
                'enabled': get_optional('PLAMOL_AGENT_PROPERTY_EXPERT_ENABLED', True),
                'llm_provider': get_optional('PLAMOL_AGENT_PROPERTY_EXPERT_LLM_PROVIDER', 'groq'),
                'model': get_optional('PLAMOL_AGENT_PROPERTY_EXPERT_MODEL', 'llama-3.3-70b-versatile'),
                'temperature': get_optional('PLAMOL_AGENT_PROPERTY_EXPERT_TEMPERATURE', 0.1),
                'timeout': get_optional('PLAMOL_AGENT_PROPERTY_EXPERT_TIMEOUT', 180),
            },
        },
        
        # Literature search tool configuration
        'lit_search': {
            'enabled': get_optional('PLAMOL_TOOL_LIT_SEARCH_ENABLED', True),
            'llm_provider': get_optional('PLAMOL_TOOL_LIT_SEARCH_LLM_PROVIDER', 'groq'),
            'model': get_optional('PLAMOL_TOOL_LIT_SEARCH_MODEL', 'llama-3.3-70b-versatile'),
            'temperature': get_optional('PLAMOL_TOOL_LIT_SEARCH_TEMPERATURE', 0.3),
            'max_search_results': get_optional('PLAMOL_TOOL_LIT_SEARCH_MAX_RESULTS', 10),
            'top_k_papers': get_optional('PLAMOL_TOOL_LIT_SEARCH_TOP_K_PAPERS', 5),
            'top_k_chunks': get_optional('PLAMOL_TOOL_LIT_SEARCH_TOP_K_CHUNKS', 5),
            'chunk_size': get_optional('PLAMOL_TOOL_LIT_SEARCH_CHUNK_SIZE', 1000),
            'chunk_overlap': get_optional('PLAMOL_TOOL_LIT_SEARCH_CHUNK_OVERLAP', 200),
            'enable_pdf_download': get_optional('PLAMOL_TOOL_LIT_SEARCH_ENABLE_PDF_DOWNLOAD', True),
            'cache_dir': get_optional('PLAMOL_TOOL_LIT_SEARCH_CACHE_DIR'),
            'cache_max_size_mb': get_optional('PLAMOL_TOOL_LIT_SEARCH_CACHE_MAX_SIZE_MB', 500),
            'cache_max_age_days': get_optional('PLAMOL_TOOL_LIT_SEARCH_CACHE_MAX_AGE_DAYS', 30),
            'embedding_model': get_optional('PLAMOL_TOOL_LIT_SEARCH_EMBEDDING_MODEL', 'sentence-transformers/all-MiniLM-L6-v2'),
            'similarity_threshold': get_optional('PLAMOL_TOOL_LIT_SEARCH_SIMILARITY_THRESHOLD', 0.3),
        },
        
        # BBBP predictor tool configuration
        'bbbp_predictor': {
            'enabled': get_optional('PLAMOL_TOOL_BBBP_PREDICTOR_ENABLED', True),
            'lazy_init': get_optional('PLAMOL_TOOL_BBBP_PREDICTOR_LAZY_INIT', True),
        },
        
        # Other property predictor tools (use same config pattern)
        'hiv_inhibitor_predictor': {
            'enabled': get_optional('PLAMOL_TOOL_HIV_INHIBITOR_PREDICTOR_ENABLED', True),
            'lazy_init': get_optional('PLAMOL_TOOL_HIV_INHIBITOR_PREDICTOR_LAZY_INIT', True),
        },
        'logd_predictor': {
            'enabled': get_optional('PLAMOL_TOOL_LOGD_PREDICTOR_ENABLED', True),
            'lazy_init': get_optional('PLAMOL_TOOL_LOGD_PREDICTOR_LAZY_INIT', True),
        },
        'side_effect_predictor': {
            'enabled': get_optional('PLAMOL_TOOL_SIDE_EFFECT_PREDICTOR_ENABLED', True),
            'lazy_init': get_optional('PLAMOL_TOOL_SIDE_EFFECT_PREDICTOR_LAZY_INIT', True),
        },
        'solubility_predictor': {
            'enabled': get_optional('PLAMOL_TOOL_SOLUBILITY_PREDICTOR_ENABLED', True),
            'lazy_init': get_optional('PLAMOL_TOOL_SOLUBILITY_PREDICTOR_LAZY_INIT', True),
        },
        'toxicity_predictor': {
            'enabled': get_optional('PLAMOL_TOOL_TOXICITY_PREDICTOR_ENABLED', True),
            'lazy_init': get_optional('PLAMOL_TOOL_TOXICITY_PREDICTOR_LAZY_INIT', True),
        },
        
        # Functional groups tool configuration
        'functional_groups': {
            'enabled': get_optional('PLAMOL_TOOL_FUNCTIONAL_GROUPS_ENABLED', True),
        },
        
        'max_concurrent_agents': get_optional('PLAMOL_MAX_CONCURRENT_AGENTS', 1),
        'default_timeout': get_optional('PLAMOL_DEFAULT_TIMEOUT', 300),
        'enable_caching': get_optional('PLAMOL_ENABLE_CACHING', True),
        'enable_metrics': get_optional('PLAMOL_ENABLE_METRICS', False),
        "allow_early_stop": get_optional('PLAMOL_ALLOW_EARLY_STOP', False),
    }
    
    # Add OpenAI configuration if provided
    if os.getenv('PLAMOL_LLM_OPENAI_API_KEY'):
        config_data['openai'] = {
            'api_key': get_optional('PLAMOL_LLM_OPENAI_API_KEY'),
            'base_url': get_optional('PLAMOL_LLM_OPENAI_BASE_URL'),
            'max_tokens': get_optional('PLAMOL_LLM_OPENAI_MAX_TOKENS'),
            'timeout': get_optional('PLAMOL_LLM_OPENAI_TIMEOUT', 30),
            'max_retries': get_optional('PLAMOL_LLM_OPENAI_MAX_RETRIES', 3),
        }
    
    return config_data


# =============================================================================
# GLOBAL CONFIGURATION SYSTEM
# =============================================================================

class GlobalConfig:
    """
    Global configuration singleton that provides centralized access to system configuration.
    
    This class ensures that configuration is loaded once and cached globally,
    making it easily accessible from anywhere in the application.
    """
    
    _instance = None
    _config = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(GlobalConfig, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not self._initialized:
            self._config = None
            self._initialized = True
    
    def initialize(self, environment: Optional[str] = None) -> SystemConfig:
        """
        Initialize the global configuration.
        
        Args:
            environment: Environment name (optional)
            
        Returns:
            SystemConfig: Loaded configuration
        """
        if self._config is None:
            self._config = load_config(environment)
        return self._config
    
    def get(self) -> SystemConfig:
        """
        Get the current global configuration.
        
        Returns:
            SystemConfig: Current configuration
            
        Raises:
            RuntimeError: If configuration hasn't been initialized
        """
        if self._config is None:
            raise RuntimeError("Global configuration not initialized. Call initialize() first.")
        return self._config
    
    def reload(self, environment: Optional[str] = None) -> SystemConfig:
        """
        Reload the global configuration.
        
        Args:
            environment: Environment name (optional)
            
        Returns:
            SystemConfig: Reloaded configuration
        """
        self._config = load_config(environment)
        return self._config
    
    def reset(self):
        """Reset the global configuration (useful for testing)."""
        self._config = None


# Global configuration instance
global_config = GlobalConfig()


def initialize_global_config(environment: Optional[str] = None) -> SystemConfig:
    """
    Initialize the global configuration system.
    
    This should be called once at application startup to load and cache
    the configuration globally.
    
    Args:
        environment: Environment name (optional)
        
    Returns:
        SystemConfig: Loaded configuration
    """
    return global_config.initialize(environment)


def get_global_config() -> SystemConfig:
    """
    Get the global configuration.
    
    Returns:
        SystemConfig: Current global configuration
    """
    return global_config.get()


def reload_global_config(environment: Optional[str] = None) -> SystemConfig:
    """
    Reload the global configuration.
    
    Args:
        environment: Environment name (optional)
        
    Returns:
        SystemConfig: Reloaded configuration
    """
    return global_config.reload(environment)


def reset_global_config():
    """Reset the global configuration (useful for testing)."""
    global_config.reset()


# =============================================================================
# CONVENIENCE FUNCTIONS
# =============================================================================

def get_config(environment: Optional[str] = None) -> SystemConfig:
    """
    Get the current system configuration.
    
    This function uses the global configuration system for consistency.
    If global config is not initialized, it will initialize it.
    
    Args:
        environment: Environment name (optional)
        
    Returns:
        SystemConfig: Current configuration
    """
    try:
        return get_global_config()
    except RuntimeError:
        # Global config not initialized, initialize it now
        return initialize_global_config(environment)


def reload_config(environment: Optional[str] = None) -> SystemConfig:
    """
    Reload configuration from environment.
    
    Args:
        environment: Environment name (optional)
        
    Returns:
        SystemConfig: Reloaded configuration
    """
    return reload_global_config(environment)


def get_agent_config(agent_name: str) -> AgentConfig:
    """
    Get configuration for a specific agent (legacy method).
    
    Args:
        agent_name: Name of the agent
        
    Returns:
        AgentConfig: Agent configuration
        
    Raises:
        KeyError: If agent configuration not found
    """
    config = get_global_config()
    if agent_name not in config.agents:
        raise KeyError(f"Agent configuration for '{agent_name}' not found")
    return config.agents[agent_name]


def get_normalizer_config() -> NormalizerAgentConfig:
    """Get normalizer agent configuration."""
    config = get_global_config()
    return NormalizerAgentConfig(**config.agents['normalizer'])


def get_questioner_config() -> QuestionerAgentConfig:
    """Get questioner agent configuration."""
    config = get_global_config()
    return QuestionerAgentConfig(**config.agents['questioner'])


def get_scientist_config() -> ScientistAgentConfig:
    """Get scientist agent configuration."""
    config = get_global_config()
    return ScientistAgentConfig(**config.agents['scientist'])


def get_chief_scientist_config() -> ChiefScientistAgentConfig:
    """Get chief scientist agent configuration."""
    config = get_global_config()
    return ChiefScientistAgentConfig(**config.agents['chief_scientist'])


def get_structural_analyzer_config() -> StructuralAnalyzerAgentConfig:
    """Get structural analyzer agent configuration."""
    config = get_global_config()
    return StructuralAnalyzerAgentConfig(**config.agents['structural_analyzer'])


def get_lit_search_config() -> LitSearchToolConfig:
    """
    Get literature search tool configuration.
    
    Returns:
        LitSearchToolConfig: Literature search tool configuration
    """
    config = get_global_config()
    if config.lit_search is None:
        # Return default configuration if not specified
        return LitSearchToolConfig()
    return config.lit_search


def get_bbbp_predictor_config() -> BbbpPredictorToolConfig:
    """
    Get BBBP predictor tool configuration.
    
    Returns:
        BbbpPredictorToolConfig: BBBP predictor tool configuration
    """
    config = get_global_config()
    if config.bbbp_predictor is None:
        # Return default configuration if not specified
        return BbbpPredictorToolConfig()
    return config.bbbp_predictor


def get_llm_config(provider: str) -> LLMProviderConfig:
    """
    Get LLM configuration for a specific provider.
    
    Args:
        provider: LLM provider name (groq, metis, openai)
        
    Returns:
        LLMProviderConfig: LLM provider configuration
        
    Raises:
        KeyError: If provider configuration not found
    """
    config = get_global_config()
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


def get_logging_config() -> LoggingConfig:
    """
    Get logging configuration.
    
    Returns:
        LoggingConfig: Logging configuration settings
    """
    config = get_global_config()
    return config.logging


# =============================================================================
# EXAMPLE USAGE
# =============================================================================

def example_global_config_usage():
    """
    Comprehensive example showing how to initialize and use the global configuration.
    
    This example demonstrates:
    1. Basic initialization
    2. Environment-specific configuration
    3. Accessing different configuration sections
    4. Agent-specific configurations
    5. Error handling
    6. Configuration reloading
    """
    
    print("=" * 60)
    print("GLOBAL CONFIGURATION USAGE EXAMPLES")
    print("=" * 60)
    
    # Example 1: Basic initialization
    print("\n1. Basic Global Config Initialization:")
    print("-" * 40)
    
    try:
        # Initialize global config (this should be done once at app startup)
        config = initialize_global_config("development")
        print(f"✓ Initialized global config for environment: {config.environment}")
        print(f"✓ Debug mode: {config.debug}")
        print(f"✓ Log level: {config.logging.level}")
        
    except Exception as e:
        print(f"✗ Error initializing config: {e}")
        return
    
    # Example 2: Accessing global config after initialization
    print("\n2. Accessing Global Config:")
    print("-" * 40)
    
    try:
        # Get the already initialized config
        config = get_global_config()
        print(f"✓ Retrieved global config for: {config.environment}")
        print(f"✓ Max concurrent agents: {config.max_concurrent_agents}")
        print(f"✓ Default timeout: {config.default_timeout}")
        
    except Exception as e:
        print(f"✗ Error accessing config: {e}")
    
    # Example 3: LLM Provider configurations
    print("\n3. LLM Provider Configurations:")
    print("-" * 40)
    
    try:
        config = get_global_config()
        
        # Access Groq configuration
        groq_config = get_llm_config("groq")
        print(f"✓ Groq API Key: {groq_config.api_key[:10]}...")
        print(f"✓ Groq Timeout: {groq_config.timeout}s")
        print(f"✓ Groq Max Retries: {groq_config.max_retries}")
        
        # Access Metis configuration
        metis_config = get_llm_config("metis")
        print(f"✓ Metis Base URL: {metis_config.base_url}")
        print(f"✓ Metis Timeout: {metis_config.timeout}s")
        
        # Check if OpenAI is configured
        if config.openai:
            openai_config = get_llm_config("openai")
            print(f"✓ OpenAI API Key: {openai_config.api_key[:10]}...")
        else:
            print("ℹ OpenAI not configured")
            
    except Exception as e:
        print(f"✗ Error accessing LLM configs: {e}")
    
    # Example 4: Agent-specific configurations
    print("\n4. Agent-Specific Configurations:")
    print("-" * 40)
    
    try:
        # Normalizer agent config
        normalizer_config = get_normalizer_config()
        print(f"✓ Normalizer enabled: {normalizer_config.enabled}")
        print(f"✓ Normalizer model: {normalizer_config.model}")
        print(f"✓ Normalizer temperature: {normalizer_config.temperature}")
        print(f"✓ PubChem lookup enabled: {normalizer_config.enable_pubchem_lookup}")
        
        # Questioner agent config
        questioner_config = get_questioner_config()
        print(f"✓ Questioner enabled: {questioner_config.enabled}")
        print(f"✓ Max attempts: {questioner_config.max_attempts}")
        print(f"✓ Reflection enabled: {questioner_config.reflection_enabled}")
        print(f"✓ Max sub-questions: {questioner_config.max_sub_questions}")
        
        # Scientist agent config
        scientist_config = get_scientist_config()
        print(f"✓ Scientist enabled: {scientist_config.enabled}")
        print(f"✓ Scientist IDs: {scientist_config.scientist_ids}")
        print(f"✓ Parallel execution: {scientist_config.enable_parallel_execution}")
        
        # Chief Scientist agent config
        chief_config = get_chief_scientist_config()
        print(f"✓ Chief Scientist enabled: {chief_config.enabled}")
        print(f"✓ Consensus threshold: {chief_config.consensus_threshold}")
        print(f"✓ Feedback loop enabled: {chief_config.enable_feedback_loop}")
        
        # Structural Analyzer agent config
        analyzer_config = get_structural_analyzer_config()
        print(f"✓ Structural Analyzer enabled: {analyzer_config.enabled}")
        print(f"✓ Parallel processing: {analyzer_config.enable_parallel_processing}")
        print(f"✓ Descriptors enabled: {analyzer_config.descriptors}")
        print(f"✓ Ring stats enabled: {analyzer_config.ring_stats}")
        
    except Exception as e:
        print(f"✗ Error accessing agent configs: {e}")
    
    # Example 5: Search configuration
    print("\n5. Search Configuration:")
    print("-" * 40)
    
    try:
        config = get_global_config()
        search_config = config.search
        print(f"✓ Tavily API Key: {search_config.tavily_api_key[:10]}...")
        print(f"✓ Max search results: {search_config.max_search_results}")
        print(f"✓ Search timeout: {search_config.search_timeout}s")
        print(f"✓ Caching enabled: {search_config.enable_caching}")
        print(f"✓ Cache TTL: {search_config.cache_ttl}s")
        
    except Exception as e:
        print(f"✗ Error accessing search config: {e}")
    
    # Example 6: Logging configuration
    print("\n6. Logging Configuration:")
    print("-" * 40)
    
    try:
        logging_config = get_logging_config()
        print(f"✓ Log level: {logging_config.level}")
        print(f"✓ Log to file: {logging_config.log_to_file}")
        print(f"✓ Log to console: {logging_config.log_to_console}")
        print(f"✓ Log directory: {logging_config.log_dir}")
        print(f"✓ Max file size: {logging_config.max_file_size} bytes")
        print(f"✓ Backup count: {logging_config.backup_count}")
        
    except Exception as e:
        print(f"✗ Error accessing logging config: {e}")
    
    # Example 7: Configuration reloading
    print("\n7. Configuration Reloading:")
    print("-" * 40)
    
    try:
        # Reload configuration (useful for testing or dynamic updates)
        config = reload_global_config("test")
        print(f"✓ Reloaded config for environment: {config.environment}")
        print(f"✓ New log level: {config.logging.level}")
        
        # Reset back to development
        config = reload_global_config("development")
        print(f"✓ Reset to development environment")
        
    except Exception as e:
        print(f"✗ Error reloading config: {e}")
    
    # Example 8: Error handling
    print("\n8. Error Handling Examples:")
    print("-" * 40)
    
    try:
        # Try to access config before initialization
        reset_global_config()  # Reset for demo
        try:
            config = get_global_config()
        except RuntimeError as e:
            print(f"✓ Caught expected error: {e}")
        
        # Try to access non-existent LLM provider
        initialize_global_config("development")
        try:
            config = get_llm_config("nonexistent")
        except KeyError as e:
            print(f"✓ Caught expected error: {e}")
            
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
    
    print("\n" + "=" * 60)
    print("GLOBAL CONFIGURATION EXAMPLES COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    # Run the comprehensive example
    example_global_config_usage()
    
    # Also show the basic example
    print("\n" + "=" * 60)
    print("BASIC USAGE EXAMPLE")
    print("=" * 60)
    
    try:
        # Load configuration for development environment
        config = load_config("development")
        print(f"Loaded configuration for {config.environment}")
        print(f"Debug mode: {config.debug}")
        print(f"Log level: {config.logging.level}")
        print(f"Groq API Key: {config.groq.api_key[:10]}...")
        print(f"Available agents: {list(config.agents.keys())}")
        
    except Exception as e:
        print(f"Error loading configuration: {e}")

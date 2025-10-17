"""
Normalizer Agent Module

This module implements the NormalizerAgent, which processes raw user input to extract
molecular information and formulate task queries. The agent uses LLM-based extraction
to identify molecules (via SMILES or common names) and enriches them with additional
identifiers from public databases like PubChem.

Key Features:
    - Extracts SMILES strings or common molecule names from raw input
    - Enriches molecules with canonical SMILES, InChI keys, IUPAC names, and formulas
    - Formulates clear, specific task queries for downstream processing
    - Integrates with PubChem API for molecule identification and enrichment

Author: PlaMol Team
"""

import json
from typing import Any, Optional
from langchain_core.messages import SystemMessage, HumanMessage
from ...schemas import GraphState
from .normalizer_schemas import MoleculeRef, Task
from .normalizer_prompts import NORMALIZER_PROMPTS
from .pubchem_client import PubChemClient
from .validator import MoleculeValidator
from .parser import NormalizerParser
from ...config import get_agent_config
from ...wrappers.groq_wrapper import GroqWrapper
from ...wrappers.metis_wrapper import MetisWrapper
from ...utils.logger import PlaMolLogger, get_logger
from ...utils.schema_to_text import print_molecule_ref, print_task


# =============================================================================
# NORMALIZER AGENT
# =============================================================================

class NormalizerAgent:
    """
    Agent that normalizes raw input into structured molecule references and tasks.
    
    The NormalizerAgent performs two main operations:
    1. Extract molecule reference: Identifies and enriches molecular information
    2. Extract task: Formulates a clear task query from the input
    
    Attributes:
        llm: Language model for text processing
        molecule_ref_prompt_key: Key for molecule extraction prompts
        task_prompt_key: Key for task extraction prompts
    """
    
    def __init__(self, stream: bool = False, streaming_handler: Optional[Any] = None, logger: Optional[PlaMolLogger] = None, scope: Optional[str] = None):
        """
        Initialize the normalizer agent with LLM and configuration.
        
        Args:
            stream: Whether to enable streaming for LLM responses
            streaming_handler: Optional custom streaming handler (ConsoleStreamingHandler, etc.)
            logger: Optional PlaMolLogger instance
            scope: Optional scope for logging
            """
        # Set scope for consistent logging
        self.scope = scope +".normalizer" if scope is not None else "normalizer"
        
        # Initialize logger
        self.logger = logger if logger is not None else get_logger(self.scope)
        
        # Get agent configuration from config system
        self.config = get_agent_config("normalizer")
        self.logger.info("Initializing NormalizerAgent", scope=self.scope)
        
        # Initialize LLM wrapper based on configuration
        if self.config['llm_provider'] == 'groq':
            self.llm = GroqWrapper(
                model_name=self.config['model'],
                temperature=self.config['temperature'],
                stream=stream,
                streaming_handler=streaming_handler,
                logger=self.logger,
                scope=self.scope
            )
        elif self.config['llm_provider'] == 'metis':
            self.llm = MetisWrapper(
                model_name=self.config['model'],
                temperature=self.config['temperature'],
                stream=stream,
                streaming_handler=streaming_handler,
                logger=self.logger,
                scope=self.scope
            )
        else:
            raise ValueError(f"Unsupported LLM provider: {self.config['llm_provider']}")
        
        # Load prompt keys from configuration
        self.molecule_ref_prompt_key = self.config["extract_molecule_ref_prompt"]
        self.task_prompt_key = self.config["extract_task_prompt"]
        
        # Initialize dependencies
        pubchem_timeout = self.config.get('pubchem_timeout', 10)
        self.pubchem_client = PubChemClient(timeout=pubchem_timeout)
        self.validator = MoleculeValidator(self.pubchem_client)
        
        # Initialize parser (no dependencies - just parsing/formatting)
        self.parser = NormalizerParser()
        
        self.logger.info(f"NormalizerAgent initialized with {self.config['llm_provider']} provider", scope=self.scope)
    
    # =========================================================================
    # MAIN ENTRY POINT
    # =========================================================================
    
    def __call__(self, state: GraphState) -> GraphState:
        """
        Process raw input and extract molecule reference and task.
        
        Args:
            state: Graph state containing raw_input field
            
        Returns:
            Updated graph state with molecule_ref, task, and messages
        """
        raw_input = state["raw_input"]
        messages = list(state.get("messages", []))
        
        self.logger.info(f"Processing raw input: {raw_input[:100]}...", scope=self.scope)

        # Step 1: Extract molecule reference
        self.logger.debug("Extracting molecule reference", scope=self.scope)
        mol_ref = self.extract_molecule_ref(raw_input)
        if mol_ref is None:
            self.logger.error(f"Failed to extract molecule reference from: {raw_input}", scope=self.scope)
            messages.append(SystemMessage(
                content=f"[{self.scope}] ERROR: Could not extract molecule reference from: {raw_input}"
            ))
            return {**state, "messages": messages}
        
        self.logger.info(f"Extracted molecule: {mol_ref.common_name} ({mol_ref.smiles})", scope=self.scope)

        # Step 2: Extract task
        self.logger.debug("Extracting task query", scope=self.scope)
        task = self.extract_task(mol_ref, raw_input)
        if task is None:
            self.logger.error(f"Failed to extract task from input with molecule: {mol_ref.common_name}", scope=self.scope)
            messages.append(SystemMessage(
                content=f"[{self.scope}] ERROR: Could not extract task from: {raw_input}"
            ))
            return {**state, "molecule_ref": mol_ref, "messages": messages}
        
        self.logger.info(f"Extracted task: {task.task_query}", scope=self.scope)

        # Success: Add confirmation message
        messages.append(SystemMessage(
            content=f"[{self.scope}] Processed molecule: {mol_ref.common_name} ({mol_ref.smiles})"
        ))
        
        self.logger.info("Normalizer processing completed successfully", scope=self.scope)
        print_molecule_ref(mol_ref)
        print_task(task)
        return {
            **state,
            "molecule_ref": mol_ref,
            "task": task,
            "messages": messages
        }



    # =========================================================================
    # MOLECULE EXTRACTION
    # =========================================================================
    
    def extract_molecule_ref(self, raw_input: str) -> Optional[MoleculeRef]:
        """
        Extract and enrich molecule reference from raw input.
        
        This method:
        1. Uses LLM to identify if input contains SMILES or common name
        2. Converts common names to SMILES via PubChem if needed
        3. Validates SMILES using RDKit
        4. Enriches with canonical SMILES, InChI key, IUPAC name, and formula
        
        Args:
            raw_input: Raw input string from user
            
        Returns:
            Enriched MoleculeRef object or None if extraction fails
        """
        # Get LLM response
        prompts = NORMALIZER_PROMPTS[self.molecule_ref_prompt_key]
        prompt = prompts["user"].format(raw_input=raw_input)
        
        # Create messages for LLM wrapper
        messages = [
            SystemMessage(content=prompts["system"]),
            HumanMessage(content=prompt)
        ]
        
        # Use LLM wrapper
        response_text = self.llm.invoke(messages, _scope=self.scope).strip()
        cleaned_response = self.parser.clean_json_response(response_text)
        
        try:
            response_data = json.loads(cleaned_response)
            return self.process_molecule_data(response_data)
            
        except json.JSONDecodeError as e:
            self.logger.error(f"❌ Normalizer parsing failed: {e}")
            return None
        except Exception as e:
            self.logger.error(f"❌ Molecule reference extraction failed: {e}")
            return None
    
    def process_molecule_data(self, response_data: dict) -> Optional[MoleculeRef]:
        """
        Process parsed LLM response data to create enriched MoleculeRef.
        
        Handles the business logic of:
        - Extracting SMILES or common name from parsed data
        - Converting names to SMILES via PubChem if needed
        - Validating and enriching SMILES with molecular identifiers
        
        Args:
            response_data: Parsed JSON response from LLM
            
        Returns:
            Enriched MoleculeRef or None if processing fails
        """
        self.logger.debug("Processing molecule data from LLM response", scope=self.scope)
        exists_smiles = response_data.get("exists_smiles", False)
        smiles = None
        common_name = ""
        
        # Branch 1: Input contains SMILES
        if exists_smiles:
            smiles = response_data.get("smiles", "")
            common_name = response_data.get("common_name", "")
            
            if not smiles:
                print("❌ No SMILES provided")
                return None
        
        # Branch 2: Input contains common name
        else:
            common_name = response_data.get("common_name", "")
            
            if not common_name:
                self.logger.error("No common name provided", scope=self.scope)
                return None
            
            # Convert name to SMILES using PubChem
            smiles = self.pubchem_client.name_to_smiles(common_name)
            if not smiles:
                self.logger.error(f"Could not convert name to SMILES: {common_name}", scope=self.scope)
                return None
        
        # Validate and enrich SMILES using validator
        self.logger.debug(f"Validating and enriching SMILES: {smiles}", scope=self.scope)
        return self.validator.validate_and_enrich_smiles(smiles, common_name)
    
    

    



    # =========================================================================
    # TASK EXTRACTION
    # =========================================================================
    
    def extract_task(
        self, 
        molecule_ref: Optional[MoleculeRef], 
        raw_input: str
    ) -> Optional[Task]:
        """
        Extract and formulate task query from raw input and molecule reference.
        
        Args:
            molecule_ref: Extracted molecule reference (required)
            raw_input: Original raw input string
            
        Returns:
            Task object with formatted task_query or None if extraction fails
        """
        if molecule_ref is None:
            self.logger.warn("❌ Cannot extract task: molecule reference is None")
            return None
        
        # Format molecule information for prompt
        molecule_identifier = self.parser.format_molecule_info(molecule_ref)
        
        # Get LLM response
        prompts = NORMALIZER_PROMPTS[self.task_prompt_key]
        prompt = prompts["user"].format(
            molecule_identifier=molecule_identifier,
            raw_input=raw_input
        )
        
        # Create messages for LLM wrapper
        messages = [
            SystemMessage(content=prompts["system"]),
            HumanMessage(content=prompt)
        ]
        
        # Use LLM wrapper
        response_text = self.llm.invoke(messages, _scope=self.scope).strip()
        return self.parser.process_task_response(response_text, raw_input)


# =============================================================================
# LANGGRAPH NODE FUNCTION
# =============================================================================

def normalizer_node(state: GraphState) -> GraphState:
    """
    LangGraph node function for the normalizer agent.
    
    Args:
        state: Graph state containing raw_input field
        
    Returns:
        Updated graph state with molecule_ref, task, and messages
    """
    scope = "normalizer"
    logger = get_logger(scope)
    logger.debug("Starting normalizer node processing", scope=scope)
    
    agent = NormalizerAgent(scope=scope)
    result = agent(state)
    
    logger.debug("Normalizer node processing completed", scope=scope)
    return result


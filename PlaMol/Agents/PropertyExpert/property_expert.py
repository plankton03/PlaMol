"""
Property Expert Agent Implementation

This module contains the PropertyExpert agent that selects and invokes
the appropriate GNN-based prediction tool based on the task and query.
"""

import json
from typing import Dict, Any, Optional, TYPE_CHECKING
from langchain.schema import HumanMessage, SystemMessage
from langgraph.types import StreamWriter

from .property_expert_schemas import ToolSelection, ExpertAnalysis
from .property_expert_prompts import (
    PROPERTY_EXPERT_SYSTEM_PROMPT,
    create_tool_selection_prompt
)
from .parser import PropertyExpertParser

if TYPE_CHECKING:
    from ...schemas import GraphState

from ...config import get_agent_config
from ...wrappers.groq_wrapper import GroqWrapper
from ...wrappers.metis_wrapper import MetisWrapper
from ...utils.logger import PlaMolLogger, get_logger
from ...utils.schema_to_text import print_expert_analysis
# Import all GNN tools
from ...Tools.BBBP_Predictor.bbbp_predictor import BbbpPredictorTool
from ...Tools.HIV_Inhibitor_Predictor.hiv_inhibitor_predictor import HivInhibitorPredictorTool
from ...Tools.LogD_Predictor.logd_predictor import LogdPredictorTool
from ...Tools.Functional_Groups.functional_groups import FunctionalGroupsTool
from ...Tools.Side_Effect_Predictor.side_effect_predictor import SideEffectPredictorTool
from ...Tools.Solubility_Predictor.solubility_predictor import SolubilityPredictorTool
from ...Tools.Toxicity_Predictor.toxicity_predictor import ToxicityPredictorTool


class PropertyExpertAgent:
    """
    Property Expert agent that selects and invokes GNN prediction tools.
    
    This agent uses an LLM to analyze the task and query, select the most
    appropriate GNN-based prediction tool, and then execute that tool to
    provide expert analysis.
    """
    
    def __init__(self, stream: bool = False, streaming_handler: Optional[Any] = None, logger: Optional[PlaMolLogger] = None, scope: Optional[str] = None):
        """
        Initialize the Property Expert agent.
        
        Args:
            stream: Whether to enable streaming for LLM responses
            streaming_handler: Optional custom streaming handler
            logger: Optional PlaMolLogger instance
            scope: Optional scope for logging
        """
        # Set hierarchical scope for consistent logging
        self.scope = scope +".property_expert" if scope is not None else "property_expert"
        
        # Initialize logger
        self.logger = logger if logger is not None else get_logger(self.scope)
        
        self.logger.info("Initializing PropertyExpertAgent", scope=self.scope)
        
        # Get agent configuration from config system
        # Use scientist config as a template if property_expert config doesn't exist
        try:
            self.config = get_agent_config("property_expert")
        except:
            self.logger.warning("property_expert config not found, using scientist config", scope=self.scope)
            self.config = get_agent_config("scientist")
        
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
        
        # Initialize parser
        self.parser = PropertyExpertParser()
        
        # Initialize tools dictionary (lazy loading)
        self._tools = {}
        
        self.logger.info("PropertyExpertAgent initialized successfully", scope=self.scope)
    
    def _get_tool(self, tool_name: str):
        """
        Get or initialize a tool by name (lazy loading).
        
        Args:
            tool_name: Name of the tool to get
            
        Returns:
            Tool instance
        """
        if tool_name not in self._tools:
            self.logger.info(f"Initializing tool: {tool_name}", scope=self.scope)
            
            if tool_name == "bbbp_predictor":
                self._tools[tool_name] = BbbpPredictorTool(scope=self.scope)
            elif tool_name == "hiv_inhibitor_predictor":
                self._tools[tool_name] = HivInhibitorPredictorTool(scope=self.scope)
            elif tool_name == "logd_predictor":
                self._tools[tool_name] = LogdPredictorTool(scope=self.scope)
            elif tool_name == "functional_groups":
                self._tools[tool_name] = FunctionalGroupsTool(scope=self.scope)
            elif tool_name == "side_effect_predictor":
                self._tools[tool_name] = SideEffectPredictorTool(scope=self.scope)
            elif tool_name == "solubility_predictor":
                self._tools[tool_name] = SolubilityPredictorTool(scope=self.scope)
            elif tool_name == "toxicity_predictor":
                self._tools[tool_name] = ToxicityPredictorTool(scope=self.scope)
            else:
                raise ValueError(f"Unknown tool: {tool_name}")
        
        return self._tools[tool_name]
    
    def _call_tool(self, tool_name: str, smiles: str) -> Dict[str, Any]:
        """
        Call the selected tool with the SMILES string.
        
        Args:
            tool_name: Name of the tool to call
            smiles: SMILES representation of the molecule
            
        Returns:
            Tool prediction result
        """
        tool = self._get_tool(tool_name)
        
        # functional_groups uses 'identify' method, others use 'predict'
        if tool_name == "functional_groups":
            return tool.identify(smiles)
        else:
            return tool.predict(smiles)
    
    def __call__(self, state: "GraphState", writer: Optional[StreamWriter] = None) -> "GraphState":
        """
        Select and invoke appropriate GNN tool based on task and query.
        
        Args:
            state: Current graph state
            writer: Optional stream writer for real-time updates
            
        Returns:
            Updated graph state with expert_analysis
        """
        self.logger.info("PropertyExpert starting analysis", scope=self.scope)
        
        # Extract required data from state
        task_obj = state.get("task")
        molecule_ref = state.get("molecule_ref")
        messages = list(state.get("messages", []))
        
        # Extract values from structured objects
        task = task_obj.task_query if task_obj else ""
        molecule_name = molecule_ref.common_name if molecule_ref else ""
        molecule_smiles = molecule_ref.smiles if molecule_ref else ""
        molecule_iupac = molecule_ref.iupac_name if molecule_ref else ""
        
        self.logger.debug(f"Analyzing {molecule_name} for task: {task}", scope=self.scope)
        
        # Perform tool selection and analysis
        expert_analysis = self.analyze(
            task=task,
            molecule_name=molecule_name,
            molecule_smiles=molecule_smiles,
            molecule_iupac=molecule_iupac
        )
        
        # Update messages for tracing
        messages.append(SystemMessage(content=f"[property_expert] completed analysis using {expert_analysis.selected_tool}"))
        
        # Log the analysis result
        self.logger.info(f"Selected tool: {expert_analysis.selected_tool}", scope=self.scope)
        self.logger.info(f"Confidence: {expert_analysis.confidence}", scope=self.scope)
        self.logger.debug(f"Reasoning: {expert_analysis.tool_reasoning}", scope=self.scope)
        
        print_expert_analysis(expert_analysis)

        return {
            **state,
            "expert_analysis": expert_analysis,
            "messages": messages
        }
    
    def analyze(
        self,
        task: str,
        molecule_name: str,
        molecule_smiles: str,
        molecule_iupac: str
    ) -> ExpertAnalysis:
        """
        Perform tool selection and execute the selected tool.
        
        Args:
            task: The user's query/task
            molecule_name: Common name of the molecule
            molecule_smiles: SMILES representation
            molecule_iupac: IUPAC name
            
        Returns:
            ExpertAnalysis with tool selection and prediction result
        """
        try:
            self.logger.info("Selecting appropriate prediction tool", scope=self.scope)
            
            # Step 1: Use LLM to select the appropriate tool
            tool_selection = self._select_tool(
                task=task,
                molecule_name=molecule_name,
                molecule_smiles=molecule_smiles,
                molecule_iupac=molecule_iupac
            )
            
            self.logger.info(f"Tool selected: {tool_selection.selected_tool}", scope=self.scope)
            
            # Step 2: Call the selected tool
            prediction_result = self._call_tool(
                tool_name=tool_selection.selected_tool,
                smiles=molecule_smiles
            )
            
            # Step 3: Create expert analysis
            expert_analysis = self.parser.create_expert_analysis(
                tool_selection=tool_selection,
                prediction_result=prediction_result,
                smiles=molecule_smiles,
                molecule_name=molecule_name
            )
            
            self.logger.info("PropertyExpert completed analysis", scope=self.scope)
            
            return expert_analysis
            
        except Exception as e:
            self.logger.error(f"PropertyExpert analysis error: {e}", scope=self.scope)
            # Return fallback analysis
            return self._create_fallback_analysis(molecule_name, molecule_smiles)
    
    def _select_tool(
        self,
        task: str,
        molecule_name: str,
        molecule_smiles: str,
        molecule_iupac: str
    ) -> ToolSelection:
        """
        Use LLM to select the most appropriate tool.
        
        Args:
            task: The user's query/task
            molecule_name: Common name of the molecule
            molecule_smiles: SMILES representation
            molecule_iupac: IUPAC name
            
        Returns:
            ToolSelection with selected tool and reasoning
        """
        try:
            # Create the prompt
            prompt = create_tool_selection_prompt(
                task=task,
                molecule_name=molecule_name,
                molecule_smiles=molecule_smiles,
                molecule_iupac=molecule_iupac
            )
            
            # Prepare messages for the LLM
            messages = [
                SystemMessage(content=PROPERTY_EXPERT_SYSTEM_PROMPT),
                HumanMessage(content=prompt)
            ]
            
            # Get response from LLM
            response_text = self.llm.invoke(messages, _scope=self.scope)
            
            # Clean response to extract only JSON
            cleaned_response = self.parser.clean_json_response(response_text)
            
            # Parse the response
            try:
                response_data = json.loads(cleaned_response)
                tool_selection = self.parser.parse_tool_selection(response_data)
                self.logger.info(f"Tool selection successful: {tool_selection.selected_tool}", scope=self.scope)
                return tool_selection
            except json.JSONDecodeError as e:
                self.logger.error(f"Tool selection parsing failed: {e}", scope=self.scope)
                return self.parser.create_fallback_selection()
            
        except Exception as e:
            self.logger.error(f"Tool selection error: {e}", scope=self.scope)
            return self.parser.create_fallback_selection()
    
    def _create_fallback_analysis(self, molecule_name: str, molecule_smiles: str) -> ExpertAnalysis:
        """
        Create fallback analysis when selection or prediction fails.
        
        Args:
            molecule_name: Name of the molecule
            molecule_smiles: SMILES string
            
        Returns:
            Fallback ExpertAnalysis
        """
        return ExpertAnalysis(
            selected_tool="functional_groups",
            tool_reasoning="Analysis failed, defaulting to functional groups identification",
            confidence="low",
            prediction_result={
                "smiles": molecule_smiles,
                "explanation": "Failed to perform analysis due to system error"
            },
            smiles=molecule_smiles,
            molecule_name=molecule_name
        )




import os
import sys
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))
from PlaMol.wrappers.groq_wrapper import GroqWrapper
from langchain_tavily import TavilySearch
import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from openai import OpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from PlaMol.Agents.Normalizer.normalizer_prompts import NORMALIZER_PROMPTS
from PlaMol.config import initialize_global_config
load_dotenv()

# from openai import OpenAI

# initialize_global_config()
# client = OpenAI(api_key = os.getenv("PLAMOL_LLM_METIS_API_KEY"), base_url=os.getenv("PLAMOL_LLM_METIS_BASE_URL"))
#    # Create messages for LLM wrapper
# messages = [
#     SystemMessage(content= "you are a molecule identifier that extracts SMILES or common names from input."),
#     HumanMessage(content="how is solubility of aspirin in water and why?")
# ]

# llm = GroqWrapper(model_name="llama-3.1-8b-instant", temperature=0.1)
# response = llm.invoke(messages)
# print(response)


from langchain_tavily import TavilySearch
tavily_search = TavilySearch(tavily_api_key=os.getenv("PLAMOL_TOOL_TAVILY_API_KEY"), include_answer=True, search_depth="advanced")
response = tavily_search.invoke({"query": "What is the brain concentration of aspirin in human studies?"})
print(response)

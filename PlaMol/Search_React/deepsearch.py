"""
DeepSearch Agent Implementation

This module contains the deepsearch agent that searches for information
to answer sub-questions using web search and LLM reasoning with adaptive
step-by-step searching capabilities.
"""
import os
from langchain.agents import Tool, AgentExecutor, create_react_agent
from langchain_core.prompts import PromptTemplate
from langchain_tavily import TavilySearch
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

# Initialize search tool
tavily_search = TavilySearch(api_key=os.getenv("TAVILY_API_KEY"))
tools = [
    Tool(
        name="WebSearch",
        func=tavily_search.invoke,
        description="""Use this tool to search for information on the web. 
        You can search for molecular information, chemical properties, biological data, 
        scientific literature, and any other relevant information. 
        Be specific in your search queries and adapt them based on what you find.""",
        verbose=True
    )
]

# Initialize LLM with low temperature for more consistent responses

model_name1 = "llama-3.1-8b-instant"
model_name2 = "llama-3.3-70b-versatile"
model_name3 = "meta-llama/llama-4-scout-17b-16e-instruct"
llm = ChatGroq(
    model=model_name3, 
    api_key=os.getenv("GROQ_API_KEY"),
    temperature=0.1
)

# Custom prompt for adaptive step-by-step searching
template = """You are a scientific research assistant with expertise in molecular biology, chemistry, and pharmacology. 
Your task is to search for information step by step, adapting your search strategy based on what you find.

IMPORTANT GUIDELINES:
1. ALWAYS search step by step - never assume you know the answer without searching
2. If you cannot find exact information, search for related or alternative information
3. For molecular queries (SMILES, chemical names, etc.), be extremely careful and precise
4. If you cannot find the exact molecule, search for its descriptors, synonyms, or related compounds
5. Adapt your search queries based on what you learn from previous searches
6. Be honest about what you found and what you didn't find - NO HALLUCINATION
7. If information is not available, clearly state what is missing
8. For chemical/molecular information, verify accuracy and be cautious about similar-sounding compounds

SEARCH STRATEGY:
- Start with the most specific search possible
- If that fails, broaden your search to related terms
- Look for alternative names, synonyms, or descriptors
- Search for related compounds or similar structures if needed
- Always verify molecular information before proceeding

You have access to the following tools:
{tools}

Use the following format:

Question: the input question you must answer
Thought: I need to think about what information I need and how to search for it step by step
Action: the action to take, should be one of [{tool_names}]
Action Input: the specific search query to use
Observation: the result of the action
Thought: Based on this result, I need to [analyze what I found/didn't find and plan next steps]
Action: the next action to take
Action Input: the next search query (adapted based on previous results)
Observation: the result of the action
... (this Thought/Action/Action Input/Observation can repeat N times)
Thought: I now have enough information to provide a comprehensive answer
Final Answer: [Provide a detailed, accurate answer based on all your searches. Clearly state what information you found and what you couldn't find. Be specific about molecular details and avoid any speculation.]

Begin!

Question: {input}
Thought:{agent_scratchpad}"""

prompt = PromptTemplate.from_template(template)

# Create the ReAct agent with custom prompt
search_agent = create_react_agent(llm, tools, prompt)

# Create agent executor
agent_executor = AgentExecutor(
    agent=search_agent,
    tools=tools,
    verbose=True,
    return_intermediate_steps=True,
    handle_parsing_errors=True,
    max_iterations=10,  # Allow more iterations for complex searches
)

def search_question(question):
    """Search for information about a given question using the adaptive ReAct agent."""
    print(f"Searching for: {question}")
    print("=" * 50)
    
    try:
        result = agent_executor.invoke({"input": question})
        print("\n" + "=" * 50)
        print("FINAL RESULT:")
        print(result)
        return result
    except Exception as e:
        print(f"Error occurred: {e}")
        print("This might be due to rate limiting. The agent was working correctly before the error.")
        return None

# Test with a molecular query
if __name__ == "__main__":
    question = "aspirin blood brain barrier permeability"
    question = "aspirin molecular weight"
    search_question(question)
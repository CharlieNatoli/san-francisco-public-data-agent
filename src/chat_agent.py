"""
LangGraph Chat Agent with Tool Calling and Streaming Support
"""
from typing import TypedDict, Annotated, List, Dict, Literal
from typing_extensions import TypedDict
from langchain_core.messages import BaseMessage, AIMessage, SystemMessage, ToolMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.runnables import RunnableConfig
from langchain.chat_models import init_chat_model 
from src.tools.search_datasets import search_datasets
from src.tools.dowload_dataset import download_dataset 
from src.tools.query_database import query_session_database
from src.secrets import secrets_manager
from src.utils.logger import log

from dotenv import load_dotenv 
import os
if os.path.exists(".env"):
    load_dotenv()
 
TOOLS = [
    search_datasets, 
    download_dataset,
    query_session_database
]

# Constants
MAX_STEPS = 30

# CRITICAL: Create a SINGLE shared memory saver instance
# This persists across all requests within the same server session
# It maintains conversation state for different thread_ids
SHARED_MEMORY_SAVER = MemorySaver()

class AgentState(TypedDict):
    """The state maintained throughout the agent's execution"""
    messages: Annotated[List[BaseMessage], add_messages]
    step_count: int
    should_continue: bool
    final_answer: str | None
    thread_id: str  # Added to pass thread_id to tools

# Initialize the model with tools
def create_model_with_tools():
    """Create the language model with bound tools""" 
    model = init_chat_model(
        "claude-sonnet-4-20250514",
        api_key=secrets_manager.get_secret("ANTHROPIC_API_KEY")
        )
 
    return model.bind_tools(TOOLS)
 
def create_model_without_tools():
    """Create the language model without tools"""
    model = init_chat_model(
        "claude-sonnet-4-20250514",
        api_key=secrets_manager.get_secret("ANTHROPIC_API_KEY")
    )
    return model

# Node functions
def agent_node(state: AgentState, config: RunnableConfig) -> Dict:
    """
    The main agent node that reasons about what to do next.
    Generates assistant messages and decides on tool calls.
    """
    messages = state["messages"]
    step_count = state.get("step_count", 0)
    
    # Check if we're at max steps
    if step_count >= MAX_STEPS:
        return {
            "messages": [AIMessage(content="I've reached the maximum number of steps. Let me summarize what I've found so far.")],
            "should_continue": False,
            "step_count": step_count
        }
    
    # Single unified prompt for all situations
    agent_prompt = """You are an intermediate step in a larger AI agent that reflects to where we are in the process of answering a user's question or request, decides if we are done or not, and if not, suggests tool calls to get the information we need.

In the reasoning section, do the following:
- Remind yourself of the ultimate goal of the user's question or request.
- Describe what we've learned so far via tool calls and reasoning.
- Describe if we are able to answer the question or request based on the information we have. 
- If more information is needed, explain what you'll do next and call the appropriate tool. 
- If we are unable to answer the question even with more tool calls, or if we need more information, explain what you'll do next and call the appropriate tool.

Then, in the next step section, say "TOOLS" if more tools are needed, or "RETURN" if we are done, where being done can mean we answered the question, are unable to answer, or need more clarification from the user. 

IMPOTANT: YOU MUST ALWAYS USE THE FOLLOWING FORMATTING:
- If you have resolved the user's question or request, format it as "REASONING: <reasoning> \nNEXT STEP: RETURN",
- If you have not resolved the user's question or request, format it as "REASONING: <reasoning> \nNEXT STEP: TOOLS"
"""

    messages_with_guidance = [SystemMessage(content=agent_prompt)] +  messages + [AIMessage(content="REASONING:")]

    model_with_tools = create_model_with_tools()
    response = model_with_tools.invoke(messages_with_guidance, config)

    verbose = config.get("configurable", {}).get("verbose", True)
    log(f"🧠 Agent reasoning: {response}", verbose)

    ## get reposnse.content (handle case where content is list of dicts and case were just a dict)
    if isinstance(response.content, list):
        response_content = response.content[0].get('text', '').strip()
    else:
        response_content = response.content.strip()

    should_continue = "NEXT STEP: TOOLS" in response_content

    ## handle the case where the response is just the reasoning
    if "NEXT STEP:" in response_content:
        response_content = response_content.strip().split("NEXT STEP: ")[0].strip()
    
    # Handle the case where response has both content and tool_calls
    # Split into separate messages for cleaner streaming
    if response.content and getattr(response, 'tool_calls', None):
        return {
            "messages": [
                AIMessage(content=response_content),  # Thinking/explanation
                AIMessage(content="", tool_calls=response.tool_calls)  # Tool call
            ],
            "step_count": step_count + 1,
            "should_continue": not should_continue
        }
    else:
        return {
            "messages": [AIMessage(content=response_content)],
            "step_count": step_count + 1,
            "should_continue": False
        }

def tool_node(state: AgentState, config: RunnableConfig) -> Dict:
    """
    Execute tool calls and return results.
    Tools that need thread_id access it via InjectedState annotation.
    """
    messages = state["messages"]
    
    # Create ToolNode with our tools
    # The ToolNode will automatically inject the state for tools with InjectedState annotation
    tool_executor = ToolNode(TOOLS)
    
    # Execute tools - pass the full state so InjectedState can access it
    tool_result = tool_executor.invoke({"messages": messages, **state}, config)
    
    return {
        "messages": tool_result["messages"],
    }
    
def summarization_node(state: AgentState, config: RunnableConfig) -> Dict:
    """
    Final node that creates a comprehensive summary of the results.
    """
    messages = state["messages"]
    
    # Create summarization prompt
    summary_prompt = """
    Create a comprehensive final answer to the user's question. Format this as an executive summary using Markdown.

    RESPONSE TYPE GUIDANCE:
    - For simple questions or greetings: Respond naturally without excessive formatting
    - For data analysis questions: Use the structured format below
    - For unclear requests: Ask for clarification in a friendly, conversational way

    STRUCTURE YOUR RESPONSE (for data analysis):
    1. Lead with key findings in ### Key Findings section
    2. Present supporting data/evidence 
    3. Include limitations or caveats if applicable
    4. Ask for clarification if needed

    MARKDOWN FORMATTING GUIDELINES:
    - Use ### for section headers (Key Findings, Data Analysis, Limitations, etc.)
    - Use **bold** for important numbers, percentages, and key terms
    - Use tables for structured data comparisons (3+ data points):
      | Column 1 | Column 2 | Column 3 |
      |----------|----------|----------|
      | Data     | Data     | Data     |
    - Use - bullet points for lists of insights, findings, or recommendations  
    - Use 1. numbered lists for sequential steps or ranked results
    - Use *italics* for dataset names, column names, and technical terms
    - Use regular paragraphs for explanatory text and context

    DATA PRESENTATION:
    - Always reference specific *dataset names* and *table names* used
    - Highlight key statistics with **bold numbers**
    - For comparisons, use tables when showing 3+ data points, lists for 2-3 insights
    - Include record counts (e.g., "Based on **1,247** records from *sf_crime_data*")

    HANDLING INCOMPLETE RESULTS:
    - If partial data: State what was found and what's missing
    - If queries failed: Explain why and suggest alternatives  
    - If data quality issues: Note limitations in ### Data Limitations section
    - If unclear request: Ask specific clarifying questions using bullet points

    ASKING FOR CLARIFICATION:
    When you need more information, be specific:
    - "To provide a more targeted analysis, could you clarify:"
    - Use bullet points to list specific questions
    - Offer concrete examples of what additional analysis is possible
    - Reference the available datasets and suggest related questions

    Remember: The user has already seen all query results and reasoning steps, so focus on synthesizing insights rather than repeating raw data.
    """

    summary_messages = [SystemMessage(content=summary_prompt)] + messages
    model = create_model_without_tools()
    response = model.invoke(summary_messages, config)

    verbose = config.get("configurable", {}).get("verbose", True)
    log(f"📝 Summary response: {response}", verbose)
    
    return {
        "messages": [response],
        "final_answer": response.content
    }

# Conditional edge functions
def more_tools_or_summarize(state: AgentState) -> Literal["tools", "agent", "summarize"]:
    """
    Determines the next step in the graph based on the current state.
    """
    messages = state["messages"]
    step_count = state.get("step_count", 0)
    should_continue = state.get("should_continue", False)

    # Max steps guard
    if step_count >= MAX_STEPS:
        return "summarize"

    # If last AI message includes tool calls, go run tools
    last_message = messages[-1] if messages else None
    if isinstance(last_message, AIMessage) and getattr(last_message, "tool_calls", None):
        return "tools"

    # Otherwise, either continue reasoning or summarize
    return "agent" if should_continue else "summarize"

# Build the graph
def create_agent_graph():
    """
    Creates and compiles the LangGraph agent.
    """
    # Create the graph
    builder = StateGraph(AgentState)
    
    # Add nodes
    builder.add_node("agent", agent_node)
    builder.add_node("tools", tool_node)
    builder.add_node("summarize", summarization_node)
    
    # Set the entry point
    builder.add_edge(START, "agent")
    
    # Add conditional edges from agent node
    builder.add_conditional_edges(
        "agent",
        more_tools_or_summarize,
        {
            "tools": "tools",
            "agent": "agent",
            "summarize": "summarize"
        }
    )
    
    # After tools, always go back to agent for reflection
    builder.add_edge("tools", "agent")
    
    # Summarize always goes to END
    builder.add_edge("summarize", END)
    
    # Compile with SHARED checkpointer for memory persistence
    app = builder.compile(checkpointer=SHARED_MEMORY_SAVER)
    
    return app
"""
LangGraph Chat Agent with Tool Calling and Streaming Support
"""
from typing import TypedDict, Annotated, List, Dict, Literal
from langchain_core.messages import BaseMessage, AIMessage, SystemMessage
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
from src.prompts import AGENT_PROMPT, SUMMARY_PROMPT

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
        "claude-sonnet-4-5-20250929",
        api_key=secrets_manager.get_secret("ANTHROPIC_API_KEY")
        )
 
    return model.bind_tools(TOOLS)
 
def create_model_without_tools():
    """Create the language model without tools"""
    model = init_chat_model(
        "claude-sonnet-4-5-20250929",
        api_key=secrets_manager.get_secret("ANTHROPIC_API_KEY")
    )
    return model.bind()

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

    messages_with_guidance = [SystemMessage(content=AGENT_PROMPT)] +  messages + [AIMessage(content="REASONING:")]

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

    summary_messages =  [
        SystemMessage(content=SUMMARY_PROMPT),
        AIMessage(content=f"PAST CONVERSATION HISTORY:\n\n{messages}\n\nFINAL ANSWER (IN MARKDOWN):")
        ]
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
            # "agent": "agent",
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
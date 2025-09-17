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
from src.tools.weather import get_weather
from src.tools.search_datasets import search_datasets
from src.tools.dowload_dataset import download_dataset 
from src.tools.anlayse_data import analyze_data
 

## TODO - Remove this once we have a proper way to handle environment variables
import logging
import google.cloud.logging

# Instantiates a client
client = google.cloud.logging.Client()

# Connects the logger to the Cloud Logging handler
client.setup_logging()


from dotenv import load_dotenv 
import os
if os.path.exists(".env"):
    load_dotenv()
 
# Get a list of all environment variable names (keys)
env_variable_names = os.environ.keys()

# Iterate and print each name
for name in env_variable_names:
    print(name)


model = init_chat_model(
    "openai:gpt-4o",
    # api_key=os.environ.get("OPENAI_API_KEY"
    )

TOOLS = [get_weather, search_datasets, download_dataset, analyze_data]

# Constants
MAX_STEPS = 8

class AgentState(TypedDict):
    """The state maintained throughout the agent's execution"""
    messages: Annotated[List[BaseMessage], add_messages]
    step_count: int
    should_continue: bool
    final_answer: str | None

# Initialize the model with tools
def create_model_with_tools():
    """Create the language model with bound tools"""  
    return model.bind_tools(TOOLS)

model_with_tools = create_model_with_tools()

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
    agent_prompt = f"""
    Analyze the conversation and decide the next step.
    
    Instructions:
    - If there are recent tool outputs, briefly explain what was found
    - If more information is needed, explain what you'll do next and call the appropriate tool
    - If you can provide a complete answer, format it as "ANSWERED: <answer>"
    - Always provide clear explanations of your reasoning and actions
    
    Steps used so far: {step_count}/{MAX_STEPS}
    """

    messages_with_guidance = messages + [SystemMessage(content=agent_prompt)]
    response = model_with_tools.invoke(messages_with_guidance, config)

    has_answered = "ANSWERED:" in response.content
    
    # Handle the case where response has both content and tool_calls
    # Split into separate messages for cleaner streaming
    if response.content and getattr(response, 'tool_calls', None):
        return {
            "messages": [
                AIMessage(content=response.content),  # Thinking/explanation
                AIMessage(content="", tool_calls=response.tool_calls)  # Tool call
            ],
            "step_count": step_count + 1,
            "should_continue": not has_answered
        }
    else:
        return {
            "messages": [response],
            "step_count": step_count + 1,
            "should_continue": not has_answered
        }

def tool_node(state: AgentState, config: RunnableConfig) -> Dict:
    """
    Execute tool calls and return results.
    """
    messages = state["messages"]
    
    # Create ToolNode with our tools
    tool_executor = ToolNode(TOOLS)
    
    # Execute tools
    tool_result = tool_executor.invoke({"messages": messages}, config)
    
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
    Please provide a clear, concise summary of our conversation:
    
    1. <b> Question Asked</b>: What did the user want to know? <br> 
    2. <b>Information Gathered</b>: What key information was collected? <br>
    3. <b>Tools Used</b>: Which tools were called and what did they provide?
    4. <b>Final Answer</b>: What is the complete answer to the user's question? <br>
    
    Format this as a helpful, final response to the user. Write is as HTML so that we can use the <b> and <br> tags to bold the important parts.
    """
    
    summary_messages = messages + [SystemMessage(content=summary_prompt)]
    response = model_with_tools.invoke(summary_messages, config)
    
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
def create_agent_graph(python_sandbox=None):
    """
    Creates and compiles the LangGraph agent.
    
    Args:
        python_sandbox: Optional python sandbox to be passed through configuration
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
    
    # Compile with checkpointer for memory
    memory = MemorySaver()
    app = builder.compile(checkpointer=memory)
    
    # Store the API connector for access in tools
    if python_sandbox:
        app._python_sandbox = python_sandbox
    
    return app
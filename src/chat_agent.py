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


from dotenv import load_dotenv
load_dotenv()

model = init_chat_model("openai:gpt-4o")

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
    
    # Check if the last message was a tool result
    last_was_tool = len(messages) > 0 and isinstance(messages[-1], ToolMessage)
    
    # Use different prompts for different contexts
    if last_was_tool:
        # Post-tool reflection prompt
        agent_prompt = f"""
        The tool has returned results. Please:
        1. First, briefly explain what the tool found or accomplished
        2. Then decide if you need more information or if you can answer the user's question
        3. If you need another tool, explain why before calling it
        4. If you can answer now, provide the answer in the format "ANSWERED: <answer>"
        
        Steps used so far: {step_count}/{MAX_STEPS}
        """
    else:
        # Initial or continuation prompt
        agent_prompt = f"""
        Decide the next best step given the conversation so far.
        - ALWAYS start with a brief explanation of what you're about to do and why
        - If more information is needed, explain what you need and THEN call the appropriate tool(s)
        - If you can answer now, list the answer in the format "ANSWERED: <answer>"
        - Stay focused on the user's goal.
        Steps used so far: {step_count}/{MAX_STEPS}
        
        IMPORTANT: Always provide a text explanation before making tool calls. For example:
        "I'll search for traffic safety datasets to find relevant information."
        Then make the tool call.
        """

    messages_with_guidance = messages + [SystemMessage(content=agent_prompt)]
    
    # First, try to get the model to explain what it's going to do
    # We'll use parallel_tool_calls=False to encourage explanations
    model_with_explanation = model.bind_tools(TOOLS, parallel_tool_calls=False)
    response = model_with_explanation.invoke(messages_with_guidance, config)

    has_answered = "ANSWERED:" in response.content
    
    print(f"RESPONSE content: '{response.content}'")
    print(f"RESPONSE has tool_calls: {bool(getattr(response, 'tool_calls', None))}")
    
    # If the model is making a tool call but didn't provide explanation content,
    # create an explanation based on the tool being called
    messages_to_add = []
    
    if getattr(response, 'tool_calls', None) and not response.content:
        # Generate an explanation based on the tool call
        tool_call = response.tool_calls[0]
        tool_name = tool_call.get('name', 'unknown')
        
        # Create explanatory text based on the tool
        explanations = {
            'search_datasets': "I'll search for relevant San Francisco datasets.",
            'download_dataset': "I'll download the dataset for analysis.",
            'analyze_data': "I'll analyze the data to extract insights.",
            'get_weather': "I'll check the current weather information."
        }
        
        explanation = explanations.get(tool_name, f"I'll use the {tool_name} tool to gather information.")
        
        # Add an explanation message before the tool call
        explanation_msg = AIMessage(content=explanation)
        messages_to_add.append(explanation_msg)
        print(f"Added explanation: {explanation}")
    
    # Add the original response (with or without content)
    messages_to_add.append(response)

    return {
        "messages": messages_to_add,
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
    
    1. **Question Asked**: What did the user want to know?
    2. **Information Gathered**: What key information was collected?
    3. **Tools Used**: Which tools were called and what did they provide?
    4. **Final Answer**: What is the complete answer to the user's question?
    
    Format this as a helpful, final response to the user.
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

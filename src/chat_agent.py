"""
LangGraph Chat Agent with Tool Calling and Streaming Support
"""
from typing import TypedDict, Annotated, List, Dict, Any, Literal, Union
from typing_extensions import TypedDict
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage, SystemMessage
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.tools import Tool
from langchain_core.runnables import RunnableConfig
import json
from datetime import datetime
from langchain.chat_models import init_chat_model 
from tools.weather import get_weather


model = init_chat_model("openai:gpt-4o")


# Constants
MAX_STEPS = 8

# Define the state structure for the agent
class ChatEvent(TypedDict):
    """Represents a single event in the chat"""
    type: Literal["user", "assistant", "tool_call", "tool_output"]
    content: str
    tool_name: str | None
    tool_inputs: Dict[str, Any] | None
    tool_outputs: Dict[str, Any] | None
    timestamp: str

class AgentState(TypedDict):
    """The state maintained throughout the agent's execution"""
    messages: Annotated[List[BaseMessage], "The conversation messages"]
    chat_events: Annotated[List[ChatEvent], "All chat events including tool calls"]
    step_count: int
    should_continue: bool
    final_answer: str | None

# Initialize the model with tools
def create_model_with_tools():
    """Create the language model with bound tools""" 
    tools = [get_weather, calculate, search_database]
    return model.bind_tools(tools)

model_with_tools = create_model_with_tools()

# Node functions
def agent_node(state: AgentState, config: RunnableConfig) -> Dict:
    """
    The main agent node that reasons about what to do next.
    Generates assistant messages and decides on tool calls.
    """
    messages = state["messages"]
    chat_events = state.get("chat_events", [])
    step_count = state.get("step_count", 0)
    
    # Check if we're at max steps
    if step_count >= MAX_STEPS:
        return {
            "chat_events": chat_events + [{
                "type": "assistant",
                "content": "I've reached the maximum number of steps. Let me summarize what I've found so far.",
                "tool_name": None,
                "tool_inputs": None,
                "tool_outputs": None,
                "timestamp": datetime.now().isoformat()
            }],
            "should_continue": False,
            "step_count": step_count
        }
    
    # Add reflection if we have tool outputs to consider
    if len(messages) > 1 and isinstance(messages[-1], ToolMessage):
        # Add a reflection message about what we learned
        reflection_prompt = """Based on the tool output, let me think about:
        1. What did I learn from this tool call?
        2. Does this answer the user's question completely?
        3. Do I need to call more tools or do I have enough information?"""
        
        messages_with_reflection = messages + [
            SystemMessage(content=reflection_prompt)
        ]
        response = model_with_tools.invoke(messages_with_reflection, config)
    else:
        response = model_with_tools.invoke(messages, config)
    
    # Create assistant event
    assistant_event = {
        "type": "assistant",
        "content": response.content,
        "tool_name": None,
        "tool_inputs": None,
        "tool_outputs": None,
        "timestamp": datetime.now().isoformat()
    }
    
    # Check if there are tool calls
    tool_calls = []
    if hasattr(response, 'tool_calls') and response.tool_calls:
        for tool_call in response.tool_calls:
            tool_event = {
                "type": "tool_call",
                "content": f"Calling tool: {tool_call['name']}",
                "tool_name": tool_call['name'],
                "tool_inputs": tool_call['args'],
                "tool_outputs": None,
                "timestamp": datetime.now().isoformat()
            }
            tool_calls.append(tool_event)
    
    new_events = [assistant_event] + tool_calls
    
    return {
        "messages": [response],
        "chat_events": chat_events + new_events,
        "step_count": step_count + 1,
        "should_continue": len(tool_calls) > 0
    }

def tool_node(state: AgentState, config: RunnableConfig) -> Dict:
    """
    Execute tool calls and return results.
    """
    messages = state["messages"]
    chat_events = state.get("chat_events", [])
    
    # Get the last message which should be an AIMessage with tool calls
    last_message = messages[-1]
    
    # Create ToolNode with our tools
    tools = [get_weather]
    tool_executor = ToolNode(tools)
    
    # Execute tools
    tool_result = tool_executor.invoke({"messages": messages}, config)
    
    # Process tool outputs and create events
    tool_output_events = []
    for msg in tool_result["messages"]:
        if isinstance(msg, ToolMessage):
            # Parse the tool output
            tool_output = {
                "result": msg.content,
                "tool_call_id": msg.tool_call_id if hasattr(msg, 'tool_call_id') else None
            }
            
            tool_output_event = {
                "type": "tool_output",
                "content": f"Tool output: {msg.content}",
                "tool_name": msg.name if hasattr(msg, 'name') else "unknown",
                "tool_inputs": None,
                "tool_outputs": tool_output,
                "timestamp": datetime.now().isoformat()
            }
            tool_output_events.append(tool_output_event)
    
    return {
        "messages": tool_result["messages"],
        "chat_events": chat_events + tool_output_events
    }

def reflection_node(state: AgentState, config: RunnableConfig) -> Dict:
    """
    Reflects on the conversation so far and decides if the question is answered.
    """
    messages = state["messages"]
    chat_events = state.get("chat_events", [])
    step_count = state.get("step_count", 0)
    
    # Create a reflection prompt
    reflection_prompt = f"""
    You are reflecting on a conversation to determine if the user's question has been fully answered.
    
    Step count: {step_count}/{MAX_STEPS}
    
    Review the conversation and determine:
    1. Has the user's question been fully answered?
    2. Is there critical information still missing?
    3. Would additional tool calls provide valuable information?
    
    Respond with your reasoning and a clear decision.
    If the question is answered, start with "ANSWERED:"
    If more work is needed and we haven't hit max steps, start with "CONTINUE:"
    """
    
    reflection_messages = messages + [SystemMessage(content=reflection_prompt)]
    response = model_with_tools.invoke(reflection_messages, config)
    
    # Determine if we should continue
    should_continue = "CONTINUE:" in response.content and step_count < MAX_STEPS
    
    reflection_event = {
        "type": "assistant",
        "content": response.content,
        "tool_name": None,
        "tool_inputs": None,
        "tool_outputs": None,
        "timestamp": datetime.now().isoformat()
    }
    
    return {
        "messages": [response],
        "chat_events": chat_events + [reflection_event],
        "should_continue": should_continue
    }

def summarization_node(state: AgentState, config: RunnableConfig) -> Dict:
    """
    Final node that creates a comprehensive summary of the results.
    """
    messages = state["messages"]
    chat_events = state.get("chat_events", [])
    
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
    response = get_model().invoke(summary_messages, config)
    
    summary_event = {
        "type": "assistant",
        "content": response.content,
        "tool_name": None,
        "tool_inputs": None,
        "tool_outputs": None,
        "timestamp": datetime.now().isoformat()
    }
    
    return {
        "messages": [response],
        "chat_events": chat_events + [summary_event],
        "final_answer": response.content
    }

# Conditional edge functions
def should_continue(state: AgentState) -> Literal["continue", "reflect", "summarize"]:
    """
    Determines the next step in the graph based on the current state.
    """
    messages = state["messages"]
    step_count = state.get("step_count", 0)
    
    # Check if we've hit max steps
    if step_count >= MAX_STEPS:
        return "summarize"
    
    # Check if the last message has tool calls
    last_message = messages[-1] if messages else None
    
    if last_message and hasattr(last_message, 'tool_calls') and last_message.tool_calls:
        return "continue"
    
    # If no tool calls and we've done some work, go to reflection
    if step_count > 0:
        return "reflect"
    
    # Default to summarize if no clear next step
    return "summarize"

def should_continue_after_reflection(state: AgentState) -> Literal["agent", "summarize"]:
    """
    After reflection, decide whether to continue with more agent work or summarize.
    """
    should_continue = state.get("should_continue", False)
    step_count = state.get("step_count", 0)
    
    if should_continue and step_count < MAX_STEPS:
        return "agent"
    return "summarize"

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
    builder.add_node("reflect", reflection_node)
    builder.add_node("summarize", summarization_node)
    
    # Set the entry point
    builder.add_edge(START, "agent")
    
    # Add conditional edges from agent node
    builder.add_conditional_edges(
        "agent",
        should_continue,
        {
            "continue": "tools",
            "reflect": "reflect",
            "summarize": "summarize"
        }
    )
    
    # After tools, always go back to agent for reflection
    builder.add_edge("tools", "agent")
    
    # After reflection, decide whether to continue or summarize
    builder.add_conditional_edges(
        "reflect",
        should_continue_after_reflection,
        {
            "agent": "agent",
            "summarize": "summarize"
        }
    )
    
    # Summarize always goes to END
    builder.add_edge("summarize", END)
    
    # Compile with checkpointer for memory
    memory = MemorySaver()
    app = builder.compile(checkpointer=memory)
    
    return app

# Create the main agent application
agent_app = create_agent_graph()

# Helper function to process a question
async def process_question(question: str, thread_id: str = "default"):
    """
    Process a user question through the agent.
    
    Args:
        question: The user's question
        thread_id: Thread ID for conversation continuity
        
    Yields:
        ChatEvent dictionaries as they are generated
    """
    # Create initial state
    initial_state = {
        "messages": [HumanMessage(content=question)],
        "chat_events": [{
            "type": "user",
            "content": question,
            "tool_name": None,
            "tool_inputs": None,
            "tool_outputs": None,
            "timestamp": datetime.now().isoformat()
        }],
        "step_count": 0,
        "should_continue": True,
        "final_answer": None
    }
    
    # Configuration with thread
    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }
    
    # Stream the agent execution
    async for event in agent_app.astream(initial_state, config, stream_mode="updates"):
        # Extract chat events from the updates
        for node_name, node_output in event.items():
            if "chat_events" in node_output:
                # Yield only the new events
                existing_count = len(initial_state.get("chat_events", []))
                new_events = node_output["chat_events"][existing_count:]
                for chat_event in new_events:
                    yield chat_event
                
                # Update initial state to track what we've already yielded
                initial_state["chat_events"] = node_output["chat_events"]

# Simple invoke function for non-streaming use
def invoke_agent(question: str, thread_id: str = "default") -> Dict[str, Any]:
    """
    Invoke the agent synchronously and return the complete result.
    
    Args:
        question: The user's question
        thread_id: Thread ID for conversation continuity
        
    Returns:
        Complete agent state after processing
    """
    initial_state = {
        "messages": [HumanMessage(content=question)],
        "chat_events": [{
            "type": "user",
            "content": question,
            "tool_name": None,
            "tool_inputs": None,
            "tool_outputs": None,
            "timestamp": datetime.now().isoformat()
        }],
        "step_count": 0,
        "should_continue": True,
        "final_answer": None
    }
    
    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }
    
    result = agent_app.invoke(initial_state, config)
    return result
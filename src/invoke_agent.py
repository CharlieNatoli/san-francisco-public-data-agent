from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from typing import Dict, Any 
from .agent_session import agent_session, agent_session_async
from .message_types import MessageType

async def stream_answer(agent_app, initial_state, config):
    """
    Stream the agent execution by converting LangChain messages to flat message format.
    """
    async for event in agent_app.astream(initial_state, config, stream_mode="updates"):
        for node_name, node_output in event.items():
            if "messages" in node_output:
                for msg in node_output["messages"]:
                    # Convert LangChain message to flat format based on type
                    if isinstance(msg, AIMessage):
                        # Check if it's a tool call or thinking
                        if hasattr(msg, 'tool_calls') and msg.tool_calls:
                            for tool_call in msg.tool_calls:
                                yield {
                                    "type": MessageType.TOOL_CALL.value,
                                    "content": f"Calling {tool_call.get('name', 'tool')}",
                                    "metadata": {
                                        "tool_name": tool_call.get('name'),
                                        "tool_args": tool_call.get('args', {}),
                                        "tool_id": tool_call.get('id')
                                    }
                                }
                        elif msg.content:  # AI thinking/explanation
                            # Check if this is a final answer
                            is_final = node_output.get("final_answer") is not None
                            yield {
                                "type": MessageType.AI_SUMMARY.value if is_final else MessageType.AI_THINKING.value,
                                "content": node_output.get("final_answer") if is_final else msg.content,
                                "metadata": {}
                            }
                    
                    elif isinstance(msg, ToolMessage):
                        # Tool output
                        yield {
                            "type": MessageType.TOOL_RESULT.value,
                            "content": msg.content if hasattr(msg, 'content') else str(msg),
                            "metadata": {
                                "tool_name": msg.name if hasattr(msg, 'name') else 'Unknown Tool'
                            }
                        }
                    
                    elif isinstance(msg, HumanMessage):
                        # Human message (shouldn't typically appear in updates)
                        yield {
                            "type": MessageType.HUMAN.value,
                            "content": msg.content,
                            "metadata": {}
                        }

# Helper function to process a question
async def process_question(question: str, thread_id: str = "default"):
    """
    Process a user question through the agent.
    
    Args:
        question: The user's question
        thread_id: Thread ID for conversation continuity
        
    Yields:
        Flat message dictionaries with type, content, and metadata
    """
    async with agent_session_async() as agent_app:
        # Create initial state
        initial_state = {
            "messages": [HumanMessage(content=question)],
            "step_count": 0,
            "should_continue": True,
            "final_answer": None
        }
        
        # Configuration with thread
        config = {
            "configurable": {
                "thread_id": thread_id,
                "python_sandbox": getattr(agent_app, '_python_sandbox', None)
            }
        }
        
        async for event in stream_answer(agent_app, initial_state, config):
            yield event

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
    with agent_session() as agent_app:
        initial_state = {
            "messages": [HumanMessage(content=question)],
            "step_count": 0,
            "should_continue": True,
            "final_answer": None
        }
        
        config = {
            "configurable": {
                "thread_id": thread_id,
                "python_sandbox": getattr(agent_app, '_python_sandbox', None)
            }
        }
        
        result = agent_app.invoke(initial_state, config)
        return result
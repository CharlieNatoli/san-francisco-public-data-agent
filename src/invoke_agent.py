from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from typing import Dict, Any 
from .chat_agent import create_agent_graph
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
async def process_question(question: str, thread_id: str = "default", verbose: bool = True):
    """
    Process a user question through the agent with conversation memory.
    
    Args:
        question: The user's question
        thread_id: Thread ID for conversation continuity
        verbose: Whether to print debug messages (default True)
        
    Yields:
        Flat message dictionaries with type, content, and metadata
    """
    agent_app = create_agent_graph()
    
    # Configuration with thread and verbosity
    config = {
        "configurable": {
            "thread_id": thread_id,
            "verbose": verbose
        }
    }
    
    # Try to get existing state from memory
    try:
        existing_state = await agent_app.aget_state(config)
        if existing_state and existing_state.values:
            # Append new question to existing messages
            messages = existing_state.values.get("messages", [])
            messages.append(HumanMessage(content=question))
            initial_state = {
                "messages": messages,
                "step_count": 0,  # Reset step count for new question
                "should_continue": True,
                "final_answer": None,
                "thread_id": thread_id  # Pass thread_id for database tools
            }
        else:
            # No existing state, create fresh
            initial_state = {
                "messages": [HumanMessage(content=question)],
                "step_count": 0,
                "should_continue": True,
                "final_answer": None,
                "thread_id": thread_id  # Pass thread_id for database tools
            }
    except Exception as e:
        from src.utils.logger import log
        log(f"🧠❌ Error retrieving state: {e}", verbose)
        # If state retrieval fails, start fresh
        initial_state = {
            "messages": [HumanMessage(content=question)],
            "step_count": 0,
            "should_continue": True,
            "final_answer": None,
            "thread_id": thread_id  # Pass thread_id for database tools
        }
    
    async for event in stream_answer(agent_app, initial_state, config):
        yield event
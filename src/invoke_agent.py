 
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from langchain_core.messages.base import messages_to_dict
from typing import Dict, Any 
from .agent_session import agent_session, agent_session_async

async def stream_answer(agent_app, initial_state, config):

    # Stream the agent execution by watching message updates
    async for event in agent_app.astream(initial_state, config, stream_mode="updates"):
        for node_name, node_output in event.items():
            print(f"[Backend] Processing node: {node_name}")
            print(f"[Backend] Node output keys: {node_output.keys()}")
            
            if "messages" in node_output:
                print(f"[Backend] Processing {len(node_output['messages'])} messages from node")
                for i, msg in enumerate(node_output["messages"]):
                    print(f"[Backend] Message {i}: type={type(msg).__name__}")
                    if isinstance(msg, AIMessage):
                        # Don't use messages_to_dict yet - check the raw message first
                        raw_content = msg.content if hasattr(msg, 'content') else ''
                        has_tool_calls = bool(getattr(msg, 'tool_calls', None))
                        print(f"[Backend] AI Message RAW content: '{raw_content[:100] if raw_content else 'EMPTY'}'")
                        print(f"[Backend] AI Message has tool_calls: {has_tool_calls}")
                        
                        msg_dict = messages_to_dict([msg])[0]
                        content = msg_dict.get('content', '')
                        print(f"[Backend] AI Message DICT content: '{content[:100] if content else 'EMPTY'}'")
                        
                        # Check if this node includes the final_answer
                        is_final = node_output.get("final_answer") is not None
                        
                        # Always send AI messages that have content (check both raw and dict)
                        if content or raw_content:
                            print(f"[Backend] YIELDING AI message with content")
                            yield {
                                "type": "ai_message",
                                "message": msg_dict if content else {"content": raw_content, "type": "ai"},
                                "final_answer": node_output.get("final_answer") if is_final else None
                            }
                        
                        # Separately emit tool call updates if present
                        if has_tool_calls and msg.tool_calls:
                            for tool_call in msg.tool_calls:
                                print(f"[Backend] YIELDING Tool call: {tool_call}")
                                yield {
                                    "type": "tool_call",
                                    "tool_call": tool_call
                                }
                    elif isinstance(msg, ToolMessage):
                        # Treat tool outputs as status updates as well
                        msg_dict = messages_to_dict([msg])[0]
                        print(f"[Backend] Tool output: {msg_dict.get('content', 'NO CONTENT')[:100]}")
                        yield {
                            "type": "tool_output",
                            "message": msg_dict
                        }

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
    async with agent_session_async() as agent_app:
        # Create initial state
        initial_state = {
            "messages": [HumanMessage(content=question)],
            "step_count": 0,
            "should_continue": True,
            "final_answer": None
        }
        
        # Configuration with thread and API connector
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
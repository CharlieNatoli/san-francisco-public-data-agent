from .chat_agent import create_agent_graph
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from langchain_core.messages.base import messages_to_dict
from typing import Dict, Any
from contextlib import asynccontextmanager, contextmanager

@contextmanager
def agent_session_sync():
    """
    Synchronous context manager that handles API connector lifecycle.
    
    Yields:
        Configured agent app with API connector
    """
    from .api.test_connector import TestAPIConnector
    
    connector = TestAPIConnector()
    try:
        connector.connect_sync()
        
        app = create_agent_graph(api_connector=connector)
        yield app
    finally:
        connector.close_sync()

@asynccontextmanager
async def agent_session():
    """
    Async context manager that handles API connector lifecycle.
    
    Yields:
        Configured agent app with API connector
    """
    # Import here to avoid circular imports when TestAPIConnector is created
    from .api.test_connector import TestAPIConnector
    
    connector = TestAPIConnector()
    try:
        await connector.connect()
        
        app = create_agent_graph(api_connector=connector)
        yield app
    finally:
        await connector.close()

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
    async with agent_session() as agent_app:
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
                "api_connector": getattr(agent_app, '_api_connector', None)
            }
        }
        
        # Stream the agent execution by watching message updates
        async for event in agent_app.astream(initial_state, config, stream_mode="updates"):
            for node_name, node_output in event.items():
                if "messages" in node_output:
                    for msg in node_output["messages"]:
                        if isinstance(msg, AIMessage):
                            yield {
                                "type": "ai_message",
                                "message": messages_to_dict([msg])[0]
                            }
                            # Emit tool call updates if present
                            if hasattr(msg, 'tool_calls') and msg.tool_calls:
                                for tool_call in msg.tool_calls:
                                    yield {
                                        "type": "tool_call",
                                        "tool_call": tool_call
                                    }
                        elif isinstance(msg, ToolMessage):
                            # Treat tool outputs as status updates as well
                            yield {
                                "type": "tool_output",
                                "message": messages_to_dict([msg])[0]
                            }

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
    with agent_session_sync() as agent_app:
        initial_state = {
            "messages": [HumanMessage(content=question)],
            "step_count": 0,
            "should_continue": True,
            "final_answer": None
        }
        
        config = {
            "configurable": {
                "thread_id": thread_id,
                "api_connector": getattr(agent_app, '_api_connector', None)
            }
        }
        
        result = agent_app.invoke(initial_state, config)
        return result
from .chat_agent import create_agent_graph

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
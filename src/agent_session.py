from .chat_agent import create_agent_graph

from contextlib import contextmanager, asynccontextmanager

@contextmanager
def agent_session():
    """
    Synchronous context manager that handles API connector lifecycle.
    
    Yields:
        Configured agent app with API connector
    """
    from .code_execution.python_sandbox import SecurePythonSandbox
    
    python_sandbox = SecurePythonSandbox()
    try:
        python_sandbox.start_container()
        
        app = create_agent_graph(python_sandbox=python_sandbox)
        yield app
    finally:
        python_sandbox.stop_container()

@asynccontextmanager
async def agent_session_async():
    """
    Asynchronous context manager that handles API connector lifecycle.
    
    Yields:
        Configured agent app with API connector
    """
    from .code_execution.python_sandbox import SecurePythonSandbox
    
    python_sandbox = SecurePythonSandbox()
    try:
        python_sandbox.start_container()
        
        app = create_agent_graph(python_sandbox=python_sandbox)
        yield app
    finally:
        python_sandbox.stop_container()
 
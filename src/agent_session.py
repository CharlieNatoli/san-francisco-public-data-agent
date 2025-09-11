from .chat_agent import create_agent_graph

from contextlib import contextmanager

@contextmanager
def agent_session():
    """
    Synchronous context manager that handles API connector lifecycle.
    
    Yields:
        Configured agent app with API connector
    """
    from .code_execution.docker_env import JupyterPythonSandbox
    
    python_sandbox = JupyterPythonSandbox()
    try:
        python_sandbox.start_container()
        
        app = create_agent_graph(python_sandbox=python_sandbox)
        yield app
    finally:
        python_sandbox.stop_container()
 
from .chat_agent import create_agent_graph

from contextlib import contextmanager, asynccontextmanager
import os

def is_docker_available():
    """
    Check if Docker is available by checking for the Docker socket.
    
    Returns:
        bool: True if Docker is available, False otherwise
    """
    return os.path.exists('/var/run/docker.sock')

@contextmanager
def agent_session():
    """
    Synchronous context manager that handles API connector lifecycle.
    
    Yields:
        Configured agent app with API connector
    """ 
    app = create_agent_graph(python_sandbox={}) 
    yield app 

@asynccontextmanager
async def agent_session_async():
    """
    Asynchronous context manager that handles API connector lifecycle.
    
    Yields:
        Configured agent app with API connector
    """ 
    app = create_agent_graph(python_sandbox={})
    yield app 
 
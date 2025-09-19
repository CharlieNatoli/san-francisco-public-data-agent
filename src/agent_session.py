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
    python_sandbox = None
    
    # TODO: Replace Docker-based code execution with a cloud-compatible solution
    # Options: Use a serverless function, WebAssembly sandbox, or restricted Python exec
    if is_docker_available():
        try:
            from .code_execution.python_sandbox import SecurePythonSandbox
            python_sandbox = SecurePythonSandbox()
            python_sandbox.start_container()
        except Exception as e:
            print(f"Warning: Could not initialize Python sandbox: {e}")
            python_sandbox = None
    else:
        print("Docker not available - running without Python sandbox")
    
    try:
        app = create_agent_graph(python_sandbox=python_sandbox)
        yield app
    finally:
        if python_sandbox:
            python_sandbox.stop_container()

@asynccontextmanager
async def agent_session_async():
    """
    Asynchronous context manager that handles API connector lifecycle.
    
    Yields:
        Configured agent app with API connector
    """
    python_sandbox = None
    
    # TODO: Replace Docker-based code execution with a cloud-compatible solution
    # Options: Use a serverless function, WebAssembly sandbox, or restricted Python exec
    # if is_docker_available():
    try:
        print("🤖 Initializing Python sandbox")
        from .code_execution.python_sandbox import SecurePythonSandbox
        python_sandbox = SecurePythonSandbox()
        print("🤖 Python sandbox created")
        print(f"🤖 Python sandbox: {python_sandbox}")
        python_sandbox.start_container()
        print("🤖 Python sandbox initialized")
        print(f"🤖 Python sandbox: {python_sandbox}")
    except Exception as e:
        print(f"Warning: Could not initialize Python sandbox: {e}")
        python_sandbox = None
    # else:
    #     print("Docker not available - running without Python sandbox")
    
    try:
        app = create_agent_graph(python_sandbox=python_sandbox)
        yield app
    finally:
        if python_sandbox:
            python_sandbox.stop_container()
 
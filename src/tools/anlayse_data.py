
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig


@tool
def analyze_data(code: str,  config: RunnableConfig = None) -> str:
    """
    Analyze data using a python sandbox. 
    
    Args:
        code: The code to run. It will be executed in a python sandbox.
        For data, you can find any datasets you downloaded with the download dataset tool in the folder /data/sf_datasets.
        
        
    Returns:
        A dictionary with the following keys:
        { 
            'error': errors (if any)
            'last_value':  output of the last line of code executed
        }
    """
    # Get the API connector from the configuration
    print(f"🤖  IN TOOL: Config: {config}")
    python_sandbox = None
    if config and "configurable" in config and config["configurable"]:
        python_sandbox = config["configurable"].get("python_sandbox")
        print(f"IN TOOL: Python sandbox available: {python_sandbox is not None}")
    
    if not python_sandbox:
        # TODO: When Docker is not available, provide alternative code execution
        return "Error: Python code execution is not available in this environment. The code execution sandbox requires Docker, which is not available in the current deployment environment."
    
    try: 
        # Make the API call
        print(f"IN TOOL: Running code: {code}")
        response = python_sandbox.run_code(code)
        print(f"IN TOOL: Response: {response}")
        return response
    except Exception as e:
        return f"Error runing python code '{code}': {str(e)}"


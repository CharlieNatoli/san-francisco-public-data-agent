
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from src.utils.logger import log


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
    verbose = config.get("configurable", {}).get("verbose", True) if config else True
    log(f"🐍 Config: {config}", verbose)
    python_sandbox = None
    if config and "configurable" in config and config["configurable"]:
        python_sandbox = config["configurable"].get("python_sandbox")
        log(f"🐍 Python sandbox available: {python_sandbox is not None}", verbose)
    
    if not python_sandbox:
        # TODO: When Docker is not available, provide alternative code execution
        error_msg = "Error: Python code execution is not available in this environment. The code execution sandbox requires Docker, which is not available in the current deployment environment."
        log(f"🐍❌ {error_msg}", verbose)
        return error_msg
    
    try: 
        # Make the API call
        log(f"🐍 Running code: {code}", verbose)
        response = python_sandbox.run_code(code)
        log(f"🐍✅ Response: {response}", verbose)
        return response
    except Exception as e:
        error_msg = f"Error runing python code '{code}': {str(e)}"
        log(f"🐍❌ {error_msg}", verbose)
        return error_msg


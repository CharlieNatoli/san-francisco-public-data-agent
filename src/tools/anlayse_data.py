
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
    python_sandbox = None
    print(f"IN TOOL: Config: {config['configurable']['python_sandbox']}")
    if config and "configurable" in config:
        python_sandbox = config["configurable"].get("python_sandbox")
    
    if not python_sandbox:
        return "Error: No python sandbox available. Make sure the agent session is properly configured. TOOL CONFIG: {config}"
    
    try: 
        # Make the API call
        print(f"IN TOOL: Running code: {code}")
        response = python_sandbox.run_code(code)
        print(f"IN TOOL: Response: {response}")
        return response
    except Exception as e:
        return f"Error runing python code '{code}': {str(e)}"


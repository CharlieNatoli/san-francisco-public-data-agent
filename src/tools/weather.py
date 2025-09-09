from langchain.tools import tool


@tool
def get_weather(city: str) -> dict:

    """
    Get the current weather for a given city.
    
    Args:
        city: Name of the city to get weather for
        
    Returns:
        Weather information as a dict
    """

    fake_temp = 20.0
    return {
        "summary": f"Clear skies in {city}",
        "temperature_c": fake_temp,
        "provider": "demo-provider"
    }

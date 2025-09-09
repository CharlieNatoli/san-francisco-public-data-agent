from typing import AsyncGenerator, Tuple
from pydantic import Field
from .base import ToolIO, Tool, ToolStatus
###  FROM X Tool, ToolStatu
from pydantic import ValidationError
import asyncio

 
# Example Tool: get_weather (dummy implementation with streaming stages)
class GetWeatherInput(ToolIO):
    location: str = Field(..., description="City name, e.g., 'San Francisco'")


class GetWeatherOutput(ToolIO):
    summary: str
    temperature_c: float
    provider: str


class GetWeatherTool(Tool):
    def __init__(self):
        super().__init__("get_weather", GetWeatherInput, GetWeatherOutput)

    async def arun(self, inputs: dict) -> AsyncGenerator[Tuple[ToolStatus, dict], None]:
        # Validate inputs strictly
        try:
            validated = self.InputSchema(**inputs)
        except ValidationError as e:
            raise ValueError(f"Invalid inputs for {self.name}: {e}")

        # Simulate partial streaming
        await asyncio.sleep(1)
        yield ToolStatus.started, {"message": f"call started for {validated.location}"}

        await asyncio.sleep(1)
        yield ToolStatus.in_progress, {"message": f"resolving provider + fetching weather for {validated.location}"}

        # Simulate latency + final
        await asyncio.sleep(0.5)
        fake_temp = 20.0
        out = self.OutputSchema(summary=f"Clear skies in {validated.location}", temperature_c=fake_temp, provider="demo-provider").model_dump()
        yield ToolStatus.succeeded, out

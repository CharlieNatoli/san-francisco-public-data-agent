"""
Shared message type definitions for the chat system.
"""
from enum import Enum

class MessageType(Enum):
    """Unified message types for the entire system."""
    HUMAN = "human"
    AI_THINKING = "ai_thinking"    # AI explanation/reasoning
    TOOL_CALL = "tool_call"        # Tool being called
    TOOL_RESULT = "tool_result"    # Tool output
    AI_SUMMARY = "ai_summary"      # Final answer/summary
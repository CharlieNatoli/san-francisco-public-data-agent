"""
Tests for the invoke_agent module.
"""
import pytest
from unittest.mock import Mock, AsyncMock, MagicMock, patch
from typing import Dict, Any, List

from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

from src.invoke_agent import (
    process_question,
)
from src.message_types import MessageType


class TestProcessQuestion:
    """Test process_question function - the main public API."""
    
    @pytest.mark.asyncio
    @patch('src.invoke_agent.TrackingDatabaseManager')
    @patch('src.invoke_agent.create_agent_graph')
    async def test_process_question_basic(
        self, 
        mock_create_agent, 
        mock_tracking_db_class
    ):
        """Test basic question processing."""
        mock_tracking_db = Mock()
        mock_tracking_db_class.return_value = mock_tracking_db
        
        mock_app = MagicMock()
        mock_create_agent.return_value = mock_app
        
        mock_state = Mock()
        mock_state.values = None
        mock_app.aget_state = AsyncMock(return_value=mock_state)
        
        mock_event = {
            "node1": {
                "messages": [
                    AIMessage(content="Response", tool_calls=[])
                ]
            }
        }
        
        mock_app.astream = MagicMock(return_value=self._async_generator([mock_event]))
        
        messages = []
        async for msg in process_question(
            "Test question",
            thread_id="thread_123",
            verbose=False
        ):
            messages.append(msg)
        
        assert len(messages) > 0
        assert messages[0]["type"] == MessageType.AI_THINKING.value
        assert messages[0]["content"] == "Response"
        mock_tracking_db.start_conversation.assert_called_once()
        mock_tracking_db.log_message.assert_called()
    
    @pytest.mark.asyncio
    @patch('src.invoke_agent.TrackingDatabaseManager')
    @patch('src.invoke_agent.create_agent_graph')
    async def test_process_question_with_client_info(
        self,
        mock_create_agent,
        mock_tracking_db_class
    ):
        """Test processing question with client information."""
        mock_tracking_db = Mock()
        mock_tracking_db_class.return_value = mock_tracking_db
        
        mock_app = MagicMock()
        mock_create_agent.return_value = mock_app
        
        mock_app.aget_state = AsyncMock(return_value=None)
        mock_app.astream = MagicMock(return_value=self._async_generator([]))
        
        messages = []
        async for msg in process_question(
            "Test question",
            thread_id="thread_123",
            verbose=False,
            client_ip="192.168.1.1",
            user_agent="Mozilla/5.0"
        ):
            messages.append(msg)
        
        mock_tracking_db.start_conversation.assert_called_once_with(
            thread_id="thread_123",
            client_ip="192.168.1.1",
            user_agent="Mozilla/5.0"
        )
    
    @pytest.mark.asyncio
    @patch('src.invoke_agent.TrackingDatabaseManager')
    @patch('src.invoke_agent.create_agent_graph')
    async def test_process_question_with_tool_calls(
        self,
        mock_create_agent,
        mock_tracking_db_class
    ):
        """Test processing question with tool calls."""
        mock_tracking_db = Mock()
        mock_tracking_db_class.return_value = mock_tracking_db
        
        mock_app = MagicMock()
        mock_create_agent.return_value = mock_app
        mock_app.aget_state = AsyncMock(return_value=None)
        
        events = [
            {
                "node1": {
                    "messages": [
                        AIMessage(
                            content="Searching...",
                            tool_calls=[
                                {
                                    "name": "search_tool",
                                    "args": {"query": "test"},
                                    "id": "tool_123"
                                }
                            ]
                        )
                    ]
                }
            }
        ]
        
        mock_app.astream = MagicMock(return_value=self._async_generator(events))
        
        messages = []
        async for msg in process_question("Test with tools", thread_id="thread_123"):
            messages.append(msg)
        
        assert len(messages) == 1
        assert messages[0]["type"] == MessageType.TOOL_CALL.value
        assert "search_tool" in messages[0]["content"]
        assert messages[0]["metadata"]["tool_name"] == "search_tool"
    
    @pytest.mark.asyncio
    @patch('src.invoke_agent.TrackingDatabaseManager')
    @patch('src.invoke_agent.create_agent_graph')
    async def test_process_question_with_final_answer(
        self,
        mock_create_agent,
        mock_tracking_db_class
    ):
        """Test processing question that produces a final answer."""
        mock_tracking_db = Mock()
        mock_tracking_db_class.return_value = mock_tracking_db
        
        mock_app = MagicMock()
        mock_create_agent.return_value = mock_app
        mock_app.aget_state = AsyncMock(return_value=None)
        
        events = [
            {
                "final_node": {
                    "messages": [
                        AIMessage(content="Intermediate thinking", tool_calls=[])
                    ],
                    "final_answer": "This is the final answer"
                }
            }
        ]
        
        mock_app.astream = MagicMock(return_value=self._async_generator(events))
        
        messages = []
        async for msg in process_question("Get final answer", thread_id="thread_123"):
            messages.append(msg)
        
        assert len(messages) == 1
        assert messages[0]["type"] == MessageType.AI_SUMMARY.value
        assert messages[0]["content"] == "This is the final answer"
    
    @pytest.mark.asyncio
    @patch('src.invoke_agent.TrackingDatabaseManager')
    @patch('src.invoke_agent.create_agent_graph')
    async def test_process_question_with_conversation_history(
        self,
        mock_create_agent,
        mock_tracking_db_class
    ):
        """Test processing question with existing conversation history."""
        mock_tracking_db = Mock()
        mock_tracking_db_class.return_value = mock_tracking_db
        
        mock_app = MagicMock()
        mock_create_agent.return_value = mock_app
        
        existing_state = Mock()
        existing_state.values = {
            "messages": [
                HumanMessage(content="Previous question"),
                AIMessage(content="Previous answer", tool_calls=[])
            ]
        }
        mock_app.aget_state = AsyncMock(return_value=existing_state)
        
        mock_event = {
            "node1": {
                "messages": [
                    AIMessage(content="New response", tool_calls=[])
                ]
            }
        }
        
        mock_app.astream = MagicMock(return_value=self._async_generator([mock_event]))
        
        messages = []
        async for msg in process_question("Follow-up question", thread_id="thread_123"):
            messages.append(msg)
        
        assert len(messages) > 0
        # Verify that the conversation continued with history
        mock_app.astream.assert_called_once()
        call_args = mock_app.astream.call_args[0]
        state_messages = call_args[0]["messages"]
        assert len(state_messages) == 3  # 2 from history + 1 new
        assert state_messages[-1].content == "Follow-up question"
    
    @pytest.mark.asyncio
    @patch('src.invoke_agent.TrackingDatabaseManager')
    @patch('src.invoke_agent.create_agent_graph')
    async def test_process_question_with_human_message_in_stream(
        self,
        mock_create_agent,
        mock_tracking_db_class
    ):
        """Test handling human messages in the stream."""
        mock_tracking_db = Mock()
        mock_tracking_db_class.return_value = mock_tracking_db
        
        mock_app = MagicMock()
        mock_create_agent.return_value = mock_app
        mock_app.aget_state = AsyncMock(return_value=None)
        
        events = [
            {
                "node1": {
                    "messages": [
                        HumanMessage(content="User clarification")
                    ]
                }
            }
        ]
        
        mock_app.astream = MagicMock(return_value=self._async_generator(events))
        
        messages = []
        async for msg in process_question("Initial question", thread_id="thread_123"):
            messages.append(msg)
        
        assert len(messages) == 1
        assert messages[0]["type"] == MessageType.HUMAN.value
        assert messages[0]["content"] == "User clarification"
    
    @pytest.mark.asyncio
    @patch('src.invoke_agent.TrackingDatabaseManager')
    @patch('src.invoke_agent.create_agent_graph')
    async def test_process_question_error_recovery(
        self,
        mock_create_agent,
        mock_tracking_db_class
    ):
        """Test error recovery in conversation state retrieval."""
        mock_tracking_db = Mock()
        mock_tracking_db_class.return_value = mock_tracking_db
        
        mock_app = MagicMock()
        mock_create_agent.return_value = mock_app
        
        # Simulate error in getting state
        mock_app.aget_state = AsyncMock(side_effect=Exception("State retrieval failed"))
        
        mock_event = {
            "node1": {
                "messages": [
                    AIMessage(content="Response after error", tool_calls=[])
                ]
            }
        }
        
        mock_app.astream = MagicMock(return_value=self._async_generator([mock_event]))
        
        messages = []
        async for msg in process_question("Question after error", thread_id="thread_123", verbose=False):
            messages.append(msg)
        
        # Should still process despite state retrieval error
        assert len(messages) > 0
        assert messages[0]["content"] == "Response after error"
    
    async def _async_generator(self, items):
        """Helper to create async generator."""
        for item in items:
            yield item


class TestIntegration:
    """Integration tests for end-to-end conversation flows."""
    
    @pytest.mark.asyncio
    @patch('src.invoke_agent.TrackingDatabaseManager')
    @patch('src.invoke_agent.create_agent_graph')
    async def test_full_conversation_with_tools(
        self,
        mock_create_agent,
        mock_tracking_db_class
    ):
        """Test a complete conversation flow with tool calls and responses."""
        mock_tracking_db = Mock()
        mock_tracking_db_class.return_value = mock_tracking_db
        
        mock_app = MagicMock()
        mock_create_agent.return_value = mock_app
        mock_app.aget_state = AsyncMock(return_value=None)
        
        events = [
            {
                "thinking": {
                    "messages": [
                        AIMessage(
                            content="Let me search for that",
                            tool_calls=[
                                {
                                    "name": "search",
                                    "args": {"query": "test"},
                                    "id": "search_1"
                                }
                            ]
                        )
                    ]
                }
            },
            {
                "tools": {
                    "messages": [
                        ToolMessage(
                            content="Search results: found 5 items",
                            name="search",
                            tool_call_id="search_1"
                        )
                    ]
                }
            },
            {
                "final": {
                    "messages": [
                        AIMessage(
                            content="Based on search",
                            tool_calls=[]
                        )
                    ],
                    "final_answer": "Here are the 5 results I found"
                }
            }
        ]
        
        mock_app.astream = MagicMock(return_value=self._async_generator(events))
        
        collected_messages = []
        async for msg in process_question(
            "Find information",
            thread_id="test_thread",
            verbose=False
        ):
            collected_messages.append(msg)
        
        # Verify the complete flow
        assert len(collected_messages) == 3
        
        # Check message types in order
        assert collected_messages[0]["type"] == MessageType.TOOL_CALL.value
        assert collected_messages[1]["type"] == MessageType.TOOL_RESULT.value
        assert collected_messages[2]["type"] == MessageType.AI_SUMMARY.value
        
        # Verify content
        assert "search" in collected_messages[0]["content"].lower()
        assert "5 items" in collected_messages[1]["content"]
        assert collected_messages[2]["content"] == "Here are the 5 results I found"
        
        # Verify tracking was properly initialized and logged
        mock_tracking_db.start_conversation.assert_called_once()
        assert mock_tracking_db.log_message.call_count >= 4  # Initial human + 3 messages
    
    @pytest.mark.asyncio
    @patch('src.invoke_agent.TrackingDatabaseManager')
    @patch('src.invoke_agent.create_agent_graph')
    async def test_multiple_tool_calls_in_sequence(
        self,
        mock_create_agent,
        mock_tracking_db_class
    ):
        """Test handling multiple tool calls in a single response."""
        mock_tracking_db = Mock()
        mock_tracking_db_class.return_value = mock_tracking_db
        
        mock_app = MagicMock()
        mock_create_agent.return_value = mock_app
        mock_app.aget_state = AsyncMock(return_value=None)
        
        events = [
            {
                "multi_tool": {
                    "messages": [
                        AIMessage(
                            content="Using multiple tools",
                            tool_calls=[
                                {"name": "tool1", "args": {}, "id": "1"},
                                {"name": "tool2", "args": {}, "id": "2"}
                            ]
                        )
                    ]
                }
            }
        ]
        
        mock_app.astream = MagicMock(return_value=self._async_generator(events))
        
        messages = []
        async for msg in process_question("Multi-tool test", thread_id="thread_123"):
            messages.append(msg)
        
        assert len(messages) == 2
        assert all(msg["type"] == MessageType.TOOL_CALL.value for msg in messages)
        assert messages[0]["metadata"]["tool_name"] == "tool1"
        assert messages[1]["metadata"]["tool_name"] == "tool2"
    
    @pytest.mark.asyncio
    @patch('src.invoke_agent.TrackingDatabaseManager')
    @patch('src.invoke_agent.create_agent_graph')
    async def test_error_handling_in_tool_results(
        self,
        mock_create_agent,
        mock_tracking_db_class
    ):
        """Test proper handling of errors in tool results."""
        mock_tracking_db = Mock()
        mock_tracking_db_class.return_value = mock_tracking_db
        
        mock_app = MagicMock()
        mock_create_agent.return_value = mock_app
        mock_app.aget_state = AsyncMock(return_value=None)
        
        events = [
            {
                "tools": {
                    "messages": [
                        ToolMessage(
                            content="Error: Failed to execute tool",
                            name="failing_tool",
                            tool_call_id="fail_1"
                        )
                    ]
                }
            },
            {
                "recovery": {
                    "messages": [
                        AIMessage(
                            content="Handling the error",
                            tool_calls=[]
                        )
                    ]
                }
            }
        ]
        
        mock_app.astream = MagicMock(return_value=self._async_generator(events))
        
        messages = []
        async for msg in process_question("Test error handling", thread_id="thread_123"):
            messages.append(msg)
        
        assert len(messages) == 2
        assert messages[0]["type"] == MessageType.TOOL_RESULT.value
        assert "Error" in messages[0]["content"]
        assert messages[1]["type"] == MessageType.AI_THINKING.value
        
        # Verify error was logged with has_error=True
        log_calls = mock_tracking_db.log_message.call_args_list
        tool_result_call = None
        for call in log_calls:
            if call[1].get('message_type') == 'tool_result':
                tool_result_call = call
                break
        
        assert tool_result_call is not None
        assert tool_result_call[1].get('has_error') is True
    
    async def _async_generator(self, items):
        """Helper to create async generator."""
        for item in items:
            yield item
"""
Agent invocation module for processing user questions through LangChain agents.
"""
from typing import Dict, Any, Optional, AsyncGenerator, List
from dataclasses import dataclass

from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from langchain_core.messages import BaseMessage

from .chat_agent import create_agent_graph
from .message_types import MessageType
from .database.tracking_database_manager import TrackingDatabaseManager
from .utils.logger import log


@dataclass
class MessageData:
    """Data structure for message information."""
    type: str
    content: str
    metadata: Dict[str, Any]


@dataclass
class ConversationState:
    """State for conversation tracking."""
    thread_id: str
    messages: List[BaseMessage]
    step_count: int = 0
    should_continue: bool = True
    final_answer: Optional[str] = None


class MessageConverter:
    """Handles conversion of LangChain messages to flat format."""
    
    def convert_ai_message(
        self, 
        msg: AIMessage, 
        node_output: Dict[str, Any]
    ) -> List[MessageData]:
        """
        Convert AI message to flat message format.
        
        Args:
            msg: The AI message to convert
            node_output: Node output containing additional context
            
        Returns:
            List of converted message data objects
        """
        messages = []
        
        if self._has_tool_calls(msg):
            messages.extend(self._process_tool_calls(msg))
        elif msg.content:
            messages.append(self._process_ai_content(msg, node_output))
            
        return messages
    
    def convert_tool_message(self, msg: ToolMessage) -> MessageData:
        """
        Convert tool message to flat format.
        
        Args:
            msg: The tool message to convert
            
        Returns:
            Converted message data object
        """
        tool_name = getattr(msg, 'name', 'Unknown Tool')
        content = getattr(msg, 'content', str(msg))
        
        return MessageData(
            type=MessageType.TOOL_RESULT.value,
            content=content,
            metadata={"tool_name": tool_name}
        )
    
    def convert_human_message(self, msg: HumanMessage) -> MessageData:
        """
        Convert human message to flat format.
        
        Args:
            msg: The human message to convert
            
        Returns:
            Converted message data object
        """
        return MessageData(
            type=MessageType.HUMAN.value,
            content=msg.content,
            metadata={}
        )
    
    def _has_tool_calls(self, msg: AIMessage) -> bool:
        """Check if AI message contains tool calls."""
        return hasattr(msg, 'tool_calls') and msg.tool_calls
    
    def _process_tool_calls(self, msg: AIMessage) -> List[MessageData]:
        """Process tool calls from AI message."""
        messages = []
        for tool_call in msg.tool_calls:
            messages.append(MessageData(
                type=MessageType.TOOL_CALL.value,
                content=f"Calling {tool_call.get('name', 'tool')}",
                metadata={
                    "tool_name": tool_call.get('name'),
                    "tool_args": tool_call.get('args', {}),
                    "tool_id": tool_call.get('id')
                }
            ))
        return messages
    
    def _process_ai_content(
        self, 
        msg: AIMessage, 
        node_output: Dict[str, Any]
    ) -> MessageData:
        """Process AI content message."""
        is_final = node_output.get("final_answer") is not None
        
        return MessageData(
            type=MessageType.AI_SUMMARY.value if is_final else MessageType.AI_THINKING.value,
            content=node_output.get("final_answer") if is_final else msg.content,
            metadata={}
        )


class MessageLogger:
    """Handles logging of messages to tracking database."""
    
    def __init__(self, tracking_db: TrackingDatabaseManager):
        self.tracking_db = tracking_db
        
    def log_ai_tool_call(
        self, 
        thread_id: str, 
        tool_call: Dict[str, Any]
    ) -> None:
        """Log AI tool call to database."""
        self.tracking_db.log_message(
            thread_id=thread_id,
            message_type="tool_call",
            content=f"Calling {tool_call.get('name', 'tool')}",
            tool_name=tool_call.get('name'),
            tool_args=tool_call.get('args', {}),
            metadata={"tool_id": tool_call.get('id')}
        )
    
    def log_ai_content(
        self, 
        thread_id: str, 
        content: str, 
        is_final: bool
    ) -> None:
        """Log AI content message to database."""
        self.tracking_db.log_message(
            thread_id=thread_id,
            message_type="ai_summary" if is_final else "ai_thinking",
            content=content
        )
    
    def log_tool_result(
        self, 
        thread_id: str, 
        content: str, 
        tool_name: str
    ) -> None:
        """Log tool result to database."""
        has_error = self._check_for_error(content)
        
        self.tracking_db.log_message(
            thread_id=thread_id,
            message_type="tool_result",
            content=content,
            tool_name=tool_name,
            has_error=has_error,
            error_message=content if has_error else None
        )
    
    def log_human_message(
        self, 
        thread_id: str, 
        content: str
    ) -> None:
        """Log human message to database."""
        self.tracking_db.log_message(
            thread_id=thread_id,
            message_type="human",
            content=content
        )
    
    def _check_for_error(self, content: str) -> bool:
        """Check if content indicates an error."""
        error_indicators = ["error", "failed"]
        content_lower = content.lower()
        return any(indicator in content_lower for indicator in error_indicators)


class AgentStreamProcessor:
    """Processes agent execution stream."""
    
    def __init__(self, tracking_db: TrackingDatabaseManager):
        self.tracking_db = tracking_db
        self.message_converter = MessageConverter()
        self.message_logger = MessageLogger(tracking_db)
    
    async def process_stream(
        self,
        agent_app: Any,
        initial_state: Dict[str, Any],
        config: Dict[str, Any]
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Process agent stream and yield converted messages.
        
        Args:
            agent_app: The agent application
            initial_state: Initial state for agent execution
            config: Configuration for agent execution
            
        Yields:
            Converted message dictionaries
        """
        thread_id = initial_state.get("thread_id", "default")
        
        async for event in agent_app.astream(
            initial_state, 
            config, 
            stream_mode="updates"
        ):
            async for message in self._process_event(event, thread_id):
                yield message
    
    async def _process_event(
        self, 
        event: Dict[str, Any], 
        thread_id: str
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Process a single event from the agent stream."""
        for node_name, node_output in event.items():
            if "messages" not in node_output:
                continue
                
            for msg in node_output["messages"]:
                async for message_data in self._process_message(
                    msg, 
                    node_output, 
                    thread_id
                ):
                    yield message_data
    
    async def _process_message(
        self,
        msg: BaseMessage,
        node_output: Dict[str, Any],
        thread_id: str
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Process a single message and yield converted data."""
        if isinstance(msg, AIMessage):
            messages = self.message_converter.convert_ai_message(msg, node_output)
            for message_data in messages:
                self._log_ai_message(message_data, thread_id, node_output)
                yield self._message_data_to_dict(message_data)
                
        elif isinstance(msg, ToolMessage):
            message_data = self.message_converter.convert_tool_message(msg)
            self.message_logger.log_tool_result(
                thread_id, 
                message_data.content, 
                message_data.metadata["tool_name"]
            )
            yield self._message_data_to_dict(message_data)
            
        elif isinstance(msg, HumanMessage):
            message_data = self.message_converter.convert_human_message(msg)
            self.message_logger.log_human_message(thread_id, message_data.content)
            yield self._message_data_to_dict(message_data)
    
    def _log_ai_message(
        self, 
        message_data: MessageData, 
        thread_id: str, 
        node_output: Dict[str, Any]
    ) -> None:
        """Log AI message based on its type."""
        if message_data.type == MessageType.TOOL_CALL.value:
            tool_data = {
                'name': message_data.metadata.get('tool_name'),
                'args': message_data.metadata.get('tool_args', {}),
                'id': message_data.metadata.get('tool_id')
            }
            self.message_logger.log_ai_tool_call(thread_id, tool_data)
        else:
            is_final = node_output.get("final_answer") is not None
            self.message_logger.log_ai_content(
                thread_id, 
                message_data.content, 
                is_final
            )
    
    def _message_data_to_dict(self, message_data: MessageData) -> Dict[str, Any]:
        """Convert MessageData to dictionary."""
        return {
            "type": message_data.type,
            "content": message_data.content,
            "metadata": message_data.metadata
        }


class ConversationManager:
    """Manages conversation state and history."""
    
    def __init__(self, verbose: bool = True):
        self.verbose = verbose
    
    async def get_initial_state(
        self,
        agent_app: Any,
        question: str,
        thread_id: str,
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Get initial state for conversation.
        
        Args:
            agent_app: The agent application
            question: User's question
            thread_id: Thread identifier
            config: Configuration dictionary
            
        Returns:
            Initial state dictionary
        """
        try:
            existing_state = await agent_app.aget_state(config)
            return self._build_state_with_history(
                existing_state, 
                question, 
                thread_id
            )
        except Exception as e:
            log(f"🧠❌ Error retrieving state: {e}", self.verbose)
            return self._build_fresh_state(question, thread_id)

    def _build_state_with_history(
        self,
        existing_state: Any,
        question: str,
        thread_id: str
    ) -> Dict[str, Any]:
        """Build state including conversation history."""
        if existing_state and existing_state.values:
            messages = existing_state.values.get("messages", [])
            messages.append(HumanMessage(content=question))
        else:
            messages = [HumanMessage(content=question)]
            
        return self._create_state_dict(messages, thread_id)
    
    def _build_fresh_state(
        self, 
        question: str, 
        thread_id: str
    ) -> Dict[str, Any]:
        """Build fresh state for new conversation."""
        return self._create_state_dict(
            [HumanMessage(content=question)], 
            thread_id
        )
    
    def _create_state_dict(
        self, 
        messages: List[BaseMessage], 
        thread_id: str
    ) -> Dict[str, Any]:
        """Create standard state dictionary."""
        return {
            "messages": messages,
            "step_count": 0,
            "should_continue": True,
            "final_answer": None,
            "thread_id": thread_id
        }


async def process_question(
    question: str,
    thread_id: str = "default",
    verbose: bool = True,
    client_ip: Optional[str] = None,
    user_agent: Optional[str] = None
) -> AsyncGenerator[Dict[str, Any], None]:
    """
    Process a user question through the agent with conversation memory.
    
    Args:
        question: The user's question
        thread_id: Thread ID for conversation continuity
        verbose: Whether to print debug messages
        client_ip: Client IP address for tracking
        user_agent: Client user agent for tracking
        
    Yields:
        Flat message dictionaries with type, content, and metadata
    """
    tracking_db = TrackingDatabaseManager()
    _initialize_conversation_tracking(
        tracking_db, 
        thread_id, 
        client_ip, 
        user_agent, 
        question
    )
    
    agent_app = create_agent_graph()
    config = _create_config(thread_id, verbose)
    
    conversation_manager = ConversationManager(verbose)
    initial_state = await conversation_manager.get_initial_state(
        agent_app, 
        question, 
        thread_id, 
        config
    )
    
    processor = AgentStreamProcessor(tracking_db)
    async for message in processor.process_stream(agent_app, initial_state, config):
        yield message


def _initialize_conversation_tracking(
    tracking_db: TrackingDatabaseManager,
    thread_id: str,
    client_ip: Optional[str],
    user_agent: Optional[str],
    question: str
) -> None:
    """Initialize conversation tracking in database."""
    tracking_db.start_conversation(
        thread_id=thread_id,
        client_ip=client_ip,
        user_agent=user_agent
    )
    
    tracking_db.log_message(
        thread_id=thread_id,
        message_type="human",
        content=question
    )


def _create_config(thread_id: str, verbose: bool) -> Dict[str, Any]:
    """Create configuration dictionary."""
    return {
        "configurable": {
            "thread_id": thread_id,
            "verbose": verbose
        }
    }
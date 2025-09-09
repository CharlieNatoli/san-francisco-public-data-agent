"""
FastAPI application for the LangGraph Chat Agent with Server-Sent Events (SSE) streaming
"""
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, AsyncGenerator
import json
import asyncio
import uuid
from datetime import datetime
from contextlib import asynccontextmanager

from chat_agent import process_question, invoke_agent, agent_app

# Lifespan context manager for startup/shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle application startup and shutdown"""
    print("🚀 Starting LangGraph Chat Agent API...")
    yield
    print("👋 Shutting down LangGraph Chat Agent API...")

# Create FastAPI app
app = FastAPI(
    title="LangGraph Chat Agent API",
    description="A streaming chat agent with tool calling capabilities",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware for browser access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request/Response models
class ChatRequest(BaseModel):
    """Request model for chat endpoint"""
    question: str = Field(..., description="The user's question")
    thread_id: Optional[str] = Field(None, description="Thread ID for conversation continuity")
    stream: bool = Field(True, description="Whether to stream the response")

class ChatResponse(BaseModel):
    """Response model for non-streaming chat"""
    chat_events: list[Dict[str, Any]]
    final_answer: Optional[str]
    thread_id: str

# SSE helper function
def format_sse(data: Dict[str, Any], event: Optional[str] = None) -> str:
    """Format data as Server-Sent Event"""
    message = ""
    if event:
        message += f"event: {event}\n"
    message += f"data: {json.dumps(data)}\n\n"
    return message

# Streaming generator
async def event_stream_generator(question: str, thread_id: str) -> AsyncGenerator[str, None]:
    """
    Generate Server-Sent Events for the chat stream.
    
    Args:
        question: The user's question
        thread_id: Thread ID for conversation
        
    Yields:
        SSE formatted strings
    """
    try:
        # Send initial connection event
        yield format_sse({
            "type": "connection",
            "message": "Connected to agent",
            "thread_id": thread_id,
            "timestamp": datetime.now().isoformat()
        }, event="connection")
        
        # Stream chat events from the agent
        event_count = 0
        async for chat_event in process_question(question, thread_id):
            event_count += 1
            
            # Determine event type for SSE
            if chat_event["type"] == "user":
                event_type = "user_message"
            elif chat_event["type"] == "assistant":
                event_type = "assistant_message"
            elif chat_event["type"] == "tool_call":
                event_type = "tool_call"
            elif chat_event["type"] == "tool_output":
                event_type = "tool_output"
            else:
                event_type = "update"
            
            # Send the event
            yield format_sse({
                "event_number": event_count,
                **chat_event
            }, event=event_type)
            
            # Small delay to prevent overwhelming the client
            await asyncio.sleep(0.01)
        
        # Send completion event
        yield format_sse({
            "type": "complete",
            "message": "Agent processing complete",
            "total_events": event_count,
            "timestamp": datetime.now().isoformat()
        }, event="complete")
        
    except Exception as e:
        # Send error event
        yield format_sse({
            "type": "error",
            "message": str(e),
            "timestamp": datetime.now().isoformat()
        }, event="error")
        raise

# API Endpoints
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "name": "LangGraph Chat Agent API",
        "version": "1.0.0",
        "endpoints": {
            "/agent_chat": "POST - Main chat endpoint (streaming/non-streaming)",
            "/health": "GET - Health check",
            "/playground": "GET - Interactive playground",
            "/docs": "GET - Interactive API documentation"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }

@app.post("/agent_chat")
async def agent_chat(request: ChatRequest):
    """
    Main chat endpoint that can return either streaming or non-streaming responses.
    
    For streaming: Returns Server-Sent Events
    For non-streaming: Returns complete JSON response
    """
    # Generate thread_id if not provided
    thread_id = request.thread_id or str(uuid.uuid4())
    
    if request.stream:
        # Return streaming response with SSE
        return StreamingResponse(
            event_stream_generator(request.question, thread_id),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",  # Disable Nginx buffering
                "X-Thread-ID": thread_id
            }
        )
    else:
        # Return non-streaming response
        try:
            result = invoke_agent(request.question, thread_id)
            return ChatResponse(
                chat_events=result.get("chat_events", []),
                final_answer=result.get("final_answer"),
                thread_id=thread_id
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

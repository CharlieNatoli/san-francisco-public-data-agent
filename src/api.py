"""
FastAPI application for the LangGraph Chat Agent with Server-Sent Events (SSE) streaming
"""
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, AsyncGenerator
import json
import asyncio
import uuid
import os
import re
from datetime import datetime
from contextlib import asynccontextmanager
from src.invoke_agent import process_question 
from src.rate_limiter import rate_limiter, query_rate_limiter, RateLimitExceeded
from fastapi.responses import ORJSONResponse

# Lifespan context manager for startup/shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle application startup and shutdown"""
    print("🚀🚀🚀 Starting LangGraph Chat Agent API...")
    
    # Start background cleanup task for temporary databases
    from src.database import TemporaryDatabaseHandler
    
    async def cleanup_task():
        """Periodically clean up old database sessions"""
        while True:
            await asyncio.sleep(3600)  # Run every hour
            try:
                await TemporaryDatabaseHandler.cleanup_old_sessions(max_age_hours=24)
                print(f"🛢️ [{datetime.now()}] Database cleanup task completed")
            except Exception as e:
                print(f"🛢️ [{datetime.now()}] Database cleanup error: {e}")
    
    # Create the cleanup task
    cleanup_task_handle = asyncio.create_task(cleanup_task())
    
    yield
    
    # Cancel cleanup task on shutdown
    cleanup_task_handle.cancel()
    try:
        await cleanup_task_handle
    except asyncio.CancelledError:
        pass
    
    print("👋 Shutting down LangGraph Chat Agent API...")

# Create FastAPI app
app = FastAPI(
    title="LangGraph Chat Agent API",
    description="A streaming chat agent with tool calling capabilities",
    version="1.0.0",
    lifespan=lifespan,
    default_response_class=ORJSONResponse
)

# Add CORS middleware for browser access
# Get allowed origins from environment variable, fallback to localhost for development
allowed_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")
allowed_origins = [origin.strip() for origin in allowed_origins if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


# Request/Response models
class ChatRequest(BaseModel):
    """Request model for chat endpoint"""
    question: str = Field(..., description="The user's question")
    thread_id: Optional[str] = Field(None, description="Thread ID for conversation continuity")

class DatabaseQueryRequest(BaseModel):
    """Request model for database query endpoint"""
    query: str = Field(..., description="SQL query to execute")
    thread_id: str = Field(..., description="Thread ID for the session database")
    offset: int = Field(0, description="Number of rows to skip for pagination")
    limit: int = Field(10, description="Maximum number of rows to return")


# SSE helper function
def format_sse(data: Dict[str, Any], event: Optional[str] = None) -> str:
    """Format data as Server-Sent Event"""
    message = ""
    if event:
        message += f"event: {event}\n"
    message += f"data: {json.dumps(data)}\n\n"
    return message

# Streaming generator
async def event_stream_generator(question: str, thread_id: str, client_ip: Optional[str] = None, user_agent: Optional[str] = None) -> AsyncGenerator[str, None]:
    """
    Generate Server-Sent Events for the chat stream.
    
    Args:
        question: The user's question
        thread_id: Thread ID for conversation
        client_ip: Client IP address for tracking
        user_agent: Client user agent for tracking
        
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
        
        # Stream chat events from the agent (AI messages and tool updates only)
        async for chat_event in process_question(question, thread_id, client_ip=client_ip, user_agent=user_agent):
            event_type = chat_event.get("type", "update")
            # Forward event as-is; consumers can inspect payload
            yield format_sse({
                **chat_event
            }, event=event_type)
            
            # Small delay to prevent overwhelming the client
            await asyncio.sleep(0.01)
        
        # Send completion event
        yield format_sse({
            "type": "complete",
            "message": "Agent processing complete",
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
            "/agent_chat": "POST - Main chat endpoint (streaming)",
            "/health": "GET - Health check",
            "/query_database": "POST - Query session database",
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
async def agent_chat(request: ChatRequest, http_request: Request):
    """
    Main chat endpoint that returns streaming responses via Server-Sent Events.
    """
    # Generate thread_id if not provided
    thread_id = request.thread_id or str(uuid.uuid4())
    
    # Extract client IP and user agent from HTTP request
    # Handle proxies/load balancers (like Cloud Run)
    client_ip = (
        http_request.headers.get("X-Forwarded-For", "").split(",")[0].strip() or
        http_request.headers.get("X-Real-IP") or
        getattr(http_request.client, "host", None)
    )
    
    user_agent = http_request.headers.get("User-Agent")
    
    # Check rate limit BEFORE processing request
    try:
        await rate_limiter.check_and_increment(client_ip)
    except RateLimitExceeded as e:
        print(f"🚦 API sending reset_time: {e.reset_time} (type: {type(e.reset_time)})")
        raise HTTPException(
            status_code=429,
            detail={
                "error": "Rate limit exceeded",
                "message": str(e),
                "ip_address": e.ip_address,
                "daily_limit": e.daily_limit,
                "current_count": e.current_count,
                "remaining": e.remaining,
                "reset_time": e.reset_time,
                "first_request_at": e.first_request_at
            }
        )
    except RuntimeError as e:
        # Rate limiting system failure - fail loudly
        raise HTTPException(
            status_code=500,
            detail={
                "error": "Rate limiting system error",
                "message": str(e)
            }
        )
    
    # Return streaming response with SSE
    return StreamingResponse(
        event_stream_generator(request.question, thread_id, client_ip, user_agent),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable Nginx buffering
            "X-Thread-ID": thread_id
        }
    )

@app.post("/query_database")
async def query_database(request: DatabaseQueryRequest, http_request: Request):
    """
    Execute a SQL query on the session-specific database with pagination support.
    Used by frontend components to display table data.
    """
    from src.database import TemporaryDatabaseHandler
    
    # Extract client IP and check rate limit for query database endpoint
    client_ip = (
        http_request.headers.get("X-Forwarded-For", "").split(",")[0].strip() or
        http_request.headers.get("X-Real-IP") or
        getattr(http_request.client, "host", None)
    )
    
    # Check query database rate limit BEFORE processing request
    try:
        await query_rate_limiter.check_and_increment(client_ip)
    except RateLimitExceeded as e:
        print(f"🚦 Query DB API sending reset_time: {e.reset_time} (type: {type(e.reset_time)})")
        raise HTTPException(
            status_code=429,
            detail={
                "error": "Rate limit exceeded",
                "message": str(e),
                "ip_address": e.ip_address,
                "daily_limit": e.daily_limit,
                "current_count": e.current_count,
                "remaining": e.remaining,
                "reset_time": e.reset_time,
                "first_request_at": e.first_request_at,
                "endpoint": "query_database"
            }
        )
    except RuntimeError as e:
        # Rate limiting system failure - fail loudly
        raise HTTPException(
            status_code=500,
            detail={
                "error": "Rate limiting system error",
                "message": str(e)
            }
        )

    try:
        # Get the database handler for this session
        db_handler = TemporaryDatabaseHandler.get_or_create(request.thread_id)
        
        # Add LIMIT and OFFSET to the query for pagination
        # Strip any trailing semicolon to avoid "multiple statements" error
        clean_query = request.query.rstrip().rstrip(';')

        # remove any lIMIT or OFFSET, plus the number, from the query. Use regex to find the number and replace it with an empty string 
        clean_query = re.sub(r'LIMIT\s+\d+', '', clean_query)
        clean_query = re.sub(r'OFFSET\s+\d+', '', clean_query)


        paginated_query = f"{clean_query} LIMIT {request.limit} OFFSET {request.offset};"

        # Execute the query
        results = db_handler.query_data(paginated_query)
        
        # If it's an error message (string), return error
        if isinstance(results, str):
            return {
                "success": False,
                "error": results,
                "data": [],
                "total_count": 0
            }

        # Get total count for pagination (without LIMIT/OFFSET)
        count_query = f"SELECT COUNT(*) as total FROM ({clean_query}) as subquery"
        count_result = db_handler.query_data(count_query)
        total_count = count_result[0]["total"] if count_result and len(count_result) > 0 else len(results)
        
        return {
            "success": True,
            "data": results,
            "total_count": total_count,
            "offset": request.offset,
            "limit": request.limit,
            "has_more": (request.offset + len(results)) < total_count
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "data": [],
            "total_count": 0
        }

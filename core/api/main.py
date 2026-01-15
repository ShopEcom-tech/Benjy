"""
🧠 BENJY - FastAPI Server
Main API server for Benjy agent
"""

from typing import Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import structlog

# Configure logging
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer()
    ]
)

logger = structlog.get_logger()


# === Request/Response Models ===

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    language: str = "fr"


class ChatResponse(BaseModel):
    success: bool
    message: str
    session_id: str
    mood: Optional[str] = None
    error: Optional[str] = None


class ToolRequest(BaseModel):
    tool_name: str
    parameters: dict = {}


# === Lifespan ===

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan"""
    logger.info("🧠 Starting Benjy server...")
    
    # Initialize Benjy
    from ..agent.benjy import get_benjy
    from ..memory.palace import get_memory_palace
    from ..tools.tools import get_tool_registry
    
    benjy = get_benjy()
    memory = get_memory_palace()
    tools = get_tool_registry()
    
    logger.info("✅ Benjy is ready!")
    
    yield
    
    logger.info("👋 Benjy shutting down...")


# === App ===

app = FastAPI(
    title="🧠 Benjy",
    description="Next-generation autonomous AI agent with personality",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# === Routes ===

@app.get("/")
async def root():
    """Root endpoint - Benjy info"""
    return {
        "name": "🧠 Benjy",
        "version": "1.0.0",
        "status": "online",
        "tagline": "Intelligence meets personality",
        "endpoints": {
            "chat": "/api/chat",
            "tools": "/api/tools",
            "memory": "/api/memory",
            "ws": "/ws/chat"
        }
    }


@app.get("/health")
async def health():
    """Health check"""
    return {"status": "healthy", "agent": "benjy"}


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Chat with Benjy.
    
    Main endpoint for conversing with Benjy.
    """
    from ..agent.benjy import get_benjy
    
    benjy = get_benjy()
    
    result = await benjy.chat(
        message=request.message,
        session_id=request.session_id,
        user_id=request.user_id,
        language=request.language
    )
    
    return ChatResponse(
        success=result.get("success", False),
        message=result.get("message", ""),
        session_id=result.get("session_id", ""),
        mood=result.get("mood"),
        error=result.get("error")
    )


@app.get("/api/greeting")
async def greeting(user_name: Optional[str] = None, language: str = "fr"):
    """Get Benjy's greeting"""
    from ..agent.benjy import get_benjy
    
    benjy = get_benjy()
    greeting_msg = benjy.get_greeting(user_name, language)
    
    return {"greeting": greeting_msg}


@app.get("/api/tools")
async def list_tools():
    """List available tools"""
    from ..tools.tools import get_tool_registry
    
    registry = get_tool_registry()
    return {
        "tools": registry.list_tools(),
        "schemas": registry.get_schemas()
    }


@app.post("/api/tools/execute")
async def execute_tool(request: ToolRequest):
    """Execute a specific tool"""
    from ..tools.tools import get_tool_registry
    
    registry = get_tool_registry()
    result = await registry.execute(request.tool_name, **request.parameters)
    
    return {
        "success": result.success,
        "output": result.output,
        "error": result.error,
        "metadata": result.metadata
    }


@app.get("/api/memory/recent")
async def recent_memory(n: int = 5):
    """Get recent conversation context"""
    from ..memory.palace import get_memory_palace
    
    palace = get_memory_palace()
    context = palace.get_recent_context(n)
    
    return {"context": context}


@app.get("/api/memory/user/{user_id}")
async def user_profile(user_id: str):
    """Get user profile from memory"""
    from ..memory.palace import get_memory_palace
    
    palace = get_memory_palace()
    profile = palace.get_user_profile(user_id)
    
    return {"user_id": user_id, "profile": profile}


# === WebSocket ===

@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):
    """WebSocket endpoint for real-time chat"""
    await websocket.accept()
    
    from ..agent.benjy import get_benjy
    benjy = get_benjy()
    
    # Create session for this connection
    session_id = benjy.create_session()
    
    try:
        # Send greeting
        greeting = benjy.get_greeting(language="fr")
        await websocket.send_json({
            "type": "greeting",
            "message": greeting,
            "session_id": session_id
        })
        
        while True:
            # Receive message
            data = await websocket.receive_json()
            message = data.get("message", "")
            language = data.get("language", "fr")
            
            # Send thinking indicator
            await websocket.send_json({
                "type": "thinking",
                "message": "..."
            })
            
            # Process message
            result = await benjy.chat(
                message=message,
                session_id=session_id,
                language=language
            )
            
            # Send response
            await websocket.send_json({
                "type": "response",
                "message": result.get("message", ""),
                "mood": result.get("mood"),
                "session_id": session_id
            })
            
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected: {session_id}")


# === Entry Point ===

def main():
    import uvicorn
    import os
    
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    
    uvicorn.run(
        "core.api.main:app",
        host=host,
        port=port,
        reload=True
    )


if __name__ == "__main__":
    main()

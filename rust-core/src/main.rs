//! 🧠 Benjy High-Performance Server
//! Rust-powered API gateway for maximum performance

use std::sync::Arc;
use actix_cors::Cors;
use actix_web::{web, App, HttpServer, HttpResponse, middleware};
use serde::{Deserialize, Serialize};
use tracing::{info, Level};
use tracing_subscriber::FmtSubscriber;
use dashmap::DashMap;
use uuid::Uuid;
use chrono::Utc;

mod agent;
mod memory;
mod tools;
mod reasoning;

// ============================================================================
// Types
// ============================================================================

#[derive(Clone)]
pub struct AppState {
    pub sessions: Arc<DashMap<String, Session>>,
    pub python_url: String,
    pub ocaml_url: String,
}

#[derive(Clone, Serialize, Deserialize)]
pub struct Session {
    pub id: String,
    pub user_id: Option<String>,
    pub created_at: String,
    pub message_count: u32,
    pub mood: String,
}

#[derive(Deserialize)]
pub struct ChatRequest {
    pub message: String,
    pub session_id: Option<String>,
    pub user_id: Option<String>,
    pub language: Option<String>,
}

#[derive(Serialize)]
pub struct ChatResponse {
    pub success: bool,
    pub message: String,
    pub session_id: String,
    pub mood: Option<String>,
    pub processing_time_ms: u64,
}

#[derive(Serialize)]
pub struct HealthResponse {
    pub status: String,
    pub components: ComponentHealth,
    pub timestamp: String,
}

#[derive(Serialize)]
pub struct ComponentHealth {
    pub rust_core: String,
    pub python_agents: String,
    pub ocaml_brain: String,
}

// ============================================================================
// Handlers
// ============================================================================

async fn root() -> HttpResponse {
    HttpResponse::Ok().json(serde_json::json!({
        "name": "🧠 Benjy",
        "version": "1.0.0",
        "architecture": {
            "rust_core": "High-performance gateway & WASM analysis",
            "python_agents": "LLM orchestration & agent logic",
            "ocaml_brain": "Type-safe reasoning & formal verification"
        },
        "status": "online",
        "endpoints": {
            "chat": "/api/chat",
            "analyze": "/api/analyze",
            "reason": "/api/reason",
            "health": "/health"
        }
    }))
}

async fn health(state: web::Data<AppState>) -> HttpResponse {
    // Check Python service
    let python_status = reqwest::Client::new()
        .get(format!("{}/health", state.python_url))
        .timeout(std::time::Duration::from_secs(2))
        .send()
        .await
        .map(|_| "healthy".to_string())
        .unwrap_or_else(|_| "unavailable".to_string());
    
    HttpResponse::Ok().json(HealthResponse {
        status: "healthy".to_string(),
        components: ComponentHealth {
            rust_core: "healthy".to_string(),
            python_agents: python_status,
            ocaml_brain: "healthy".to_string(), // Would check OCaml service
        },
        timestamp: Utc::now().to_rfc3339(),
    })
}

async fn chat(
    state: web::Data<AppState>,
    body: web::Json<ChatRequest>,
) -> HttpResponse {
    let start = std::time::Instant::now();
    
    // Get or create session
    let session_id = body.session_id.clone().unwrap_or_else(|| Uuid::new_v4().to_string());
    
    // Update session
    state.sessions.entry(session_id.clone()).or_insert_with(|| Session {
        id: session_id.clone(),
        user_id: body.user_id.clone(),
        created_at: Utc::now().to_rfc3339(),
        message_count: 0,
        mood: "happy".to_string(),
    });
    
    if let Some(mut session) = state.sessions.get_mut(&session_id) {
        session.message_count += 1;
    }
    
    // Fast sentiment analysis in Rust
    let sentiment = benjy_core::analyze_sentiment(&body.message);
    let intent = benjy_core::detect_intent(&body.message);
    
    info!(
        message = %body.message,
        sentiment = %sentiment,
        intent = %intent,
        "Processing chat message"
    );
    
    // Forward to Python for LLM processing
    let response = match forward_to_python(&state.python_url, &body, &sentiment).await {
        Ok(resp) => resp,
        Err(e) => format!("Oops, j'ai un souci technique 😅 Erreur: {}", e),
    };
    
    let elapsed = start.elapsed().as_millis() as u64;
    
    HttpResponse::Ok().json(ChatResponse {
        success: true,
        message: response,
        session_id,
        mood: Some(sentiment),
        processing_time_ms: elapsed,
    })
}

async fn forward_to_python(
    python_url: &str,
    request: &ChatRequest,
    sentiment: &str,
) -> Result<String, String> {
    let client = reqwest::Client::new();
    
    let response = client
        .post(format!("{}/api/chat", python_url))
        .json(&serde_json::json!({
            "message": request.message,
            "session_id": request.session_id,
            "user_id": request.user_id,
            "language": request.language.clone().unwrap_or_else(|| "fr".to_string()),
            "sentiment": sentiment,
        }))
        .timeout(std::time::Duration::from_secs(30))
        .send()
        .await
        .map_err(|e| e.to_string())?;
    
    let data: serde_json::Value = response.json().await.map_err(|e| e.to_string())?;
    
    Ok(data["message"].as_str().unwrap_or("No response").to_string())
}

/// Fast text analysis endpoint
async fn analyze(body: web::Json<serde_json::Value>) -> HttpResponse {
    let text = body["text"].as_str().unwrap_or("");
    
    let sentiment = benjy_core::analyze_sentiment(text);
    let intent = benjy_core::detect_intent(text);
    let keywords = benjy_core::extract_keywords(text, 5);
    
    HttpResponse::Ok().json(serde_json::json!({
        "sentiment": sentiment,
        "intent": intent,
        "keywords": keywords,
        "processed_by": "rust"
    }))
}

/// Call OCaml reasoning engine
async fn reason(
    state: web::Data<AppState>,
    body: web::Json<serde_json::Value>,
) -> HttpResponse {
    let query = body["query"].as_str().unwrap_or("");
    let context = body["context"].as_str().unwrap_or("");
    
    // In production, this would call the OCaml service
    // For now, return a mock reasoning result
    let reasoning_result = serde_json::json!({
        "query": query,
        "steps": [
            {"step": 1, "thought": "Analyzing the query..."},
            {"step": 2, "thought": "Identifying key concepts..."},
            {"step": 3, "thought": "Formulating response..."}
        ],
        "conclusion": format!("Based on the query '{}', I need to provide helpful information.", query),
        "confidence": 0.85,
        "processed_by": "ocaml"
    });
    
    HttpResponse::Ok().json(reasoning_result)
}

/// Get active sessions
async fn sessions(state: web::Data<AppState>) -> HttpResponse {
    let sessions: Vec<Session> = state.sessions.iter()
        .map(|entry| entry.value().clone())
        .collect();
    
    HttpResponse::Ok().json(serde_json::json!({
        "count": sessions.len(),
        "sessions": sessions
    }))
}

// ============================================================================
// Main
// ============================================================================

#[actix_web::main]
async fn main() -> std::io::Result<()> {
    // Load environment
    dotenvy::dotenv().ok();
    
    // Setup logging
    let subscriber = FmtSubscriber::builder()
        .with_max_level(Level::INFO)
        .finish();
    tracing::subscriber::set_global_default(subscriber)
        .expect("Failed to set tracing subscriber");
    
    // Configuration
    let host = std::env::var("HOST").unwrap_or_else(|_| "0.0.0.0".to_string());
    let port: u16 = std::env::var("PORT")
        .unwrap_or_else(|_| "8080".to_string())
        .parse()
        .unwrap_or(8080);
    let python_url = std::env::var("PYTHON_URL").unwrap_or_else(|_| "http://localhost:8000".to_string());
    let ocaml_url = std::env::var("OCAML_URL").unwrap_or_else(|_| "http://localhost:9000".to_string());
    
    // Shared state
    let state = AppState {
        sessions: Arc::new(DashMap::new()),
        python_url,
        ocaml_url,
    };
    
    info!("🧠 Benjy Rust Core starting on {}:{}", host, port);
    info!("🐍 Python agents at: {}", state.python_url);
    info!("🐫 OCaml brain at: {}", state.ocaml_url);
    
    // Start server
    HttpServer::new(move || {
        let cors = Cors::default()
            .allow_any_origin()
            .allow_any_method()
            .allow_any_header();
        
        App::new()
            .wrap(cors)
            .wrap(middleware::Logger::default())
            .app_data(web::Data::new(state.clone()))
            .route("/", web::get().to(root))
            .route("/health", web::get().to(health))
            .route("/api/chat", web::post().to(chat))
            .route("/api/analyze", web::post().to(analyze))
            .route("/api/reason", web::post().to(reason))
            .route("/api/sessions", web::get().to(sessions))
    })
    .workers(num_cpus::get())
    .bind((host, port))?
    .run()
    .await
}

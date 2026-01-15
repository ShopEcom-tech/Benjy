//! 🧠 Benjy Rust Core
//! High-performance AI agent core with WASM support

pub mod agent;
pub mod memory;
pub mod tools;
pub mod reasoning;

use wasm_bindgen::prelude::*;

// When the `wee_alloc` feature is enabled, use `wee_alloc` as the global allocator.
#[cfg(feature = "wee_alloc")]
#[global_allocator]
static ALLOC: wee_alloc::WeeAlloc = wee_alloc::WeeAlloc::INIT;

/// Initialize Benjy WASM module
#[wasm_bindgen(start)]
pub fn init() {
    #[cfg(feature = "console_error_panic_hook")]
    console_error_panic_hook::set_once();
    
    web_sys::console::log_1(&"🧠 Benjy WASM module initialized!".into());
}

/// Benjy's personality traits
#[wasm_bindgen]
#[derive(Clone, Debug)]
pub struct Personality {
    wit: f32,
    helpfulness: f32,
    curiosity: f32,
    sarcasm: f32,
}

#[wasm_bindgen]
impl Personality {
    #[wasm_bindgen(constructor)]
    pub fn new() -> Self {
        Self {
            wit: 0.85,
            helpfulness: 0.95,
            curiosity: 0.90,
            sarcasm: 0.40,
        }
    }
    
    pub fn get_response_style(&self, mood: &str) -> String {
        match mood {
            "happy" => format!("Enthusiastic! Wit: {:.0}%", self.wit * 100.0),
            "focused" => "Direct and efficient".to_string(),
            "curious" => format!("Inquisitive! Curiosity: {:.0}%", self.curiosity * 100.0),
            "sarcastic" => format!("Witty edge! Sarcasm: {:.0}%", self.sarcasm * 100.0),
            _ => "Balanced and helpful".to_string(),
        }
    }
}

/// Fast text analysis (runs in WASM)
#[wasm_bindgen]
pub fn analyze_sentiment(text: &str) -> String {
    let text_lower = text.to_lowercase();
    
    let positive_words = ["merci", "super", "génial", "excellent", "parfait", "love", "great"];
    let negative_words = ["problème", "erreur", "nul", "horrible", "bad", "terrible"];
    let frustrated_words = ["urgent", "!!", "inacceptable", "furieux"];
    
    let positive_count = positive_words.iter().filter(|w| text_lower.contains(*w)).count();
    let negative_count = negative_words.iter().filter(|w| text_lower.contains(*w)).count();
    let frustrated_count = frustrated_words.iter().filter(|w| text_lower.contains(*w)).count();
    
    if frustrated_count >= 2 {
        "frustrated".to_string()
    } else if negative_count > positive_count {
        "negative".to_string()
    } else if positive_count > negative_count {
        "positive".to_string()
    } else {
        "neutral".to_string()
    }
}

/// Fast intent detection
#[wasm_bindgen]
pub fn detect_intent(text: &str) -> String {
    let text_lower = text.to_lowercase();
    
    if text_lower.starts_with("bonjour") || text_lower.starts_with("salut") || text_lower.starts_with("hey") {
        return "greeting".to_string();
    }
    if text_lower.contains("prix") || text_lower.contains("coût") || text_lower.contains("combien") {
        return "asking_price".to_string();
    }
    if text_lower.contains("comment") || text_lower.contains("pourquoi") || text_lower.contains("?") {
        return "question".to_string();
    }
    if text_lower.contains("merci") || text_lower.contains("thanks") {
        return "thanking".to_string();
    }
    if text_lower.contains("au revoir") || text_lower.contains("bye") {
        return "goodbye".to_string();
    }
    
    "general".to_string()
}

/// Fast keyword extraction using Rust performance
#[wasm_bindgen]
pub fn extract_keywords(text: &str, max_keywords: usize) -> String {
    let stopwords = ["le", "la", "les", "de", "du", "des", "un", "une", "et", "ou", "je", "tu", "il", "elle",
                     "the", "a", "an", "and", "or", "is", "are", "was", "were", "i", "you", "he", "she"];
    
    let words: Vec<&str> = text
        .split(|c: char| !c.is_alphanumeric())
        .filter(|w| w.len() > 2)
        .filter(|w| !stopwords.contains(&w.to_lowercase().as_str()))
        .take(max_keywords)
        .collect();
    
    words.join(", ")
}

/// Calculate text similarity (for memory retrieval)
#[wasm_bindgen]
pub fn text_similarity(text1: &str, text2: &str) -> f32 {
    let words1: std::collections::HashSet<_> = text1.to_lowercase().split_whitespace().collect();
    let words2: std::collections::HashSet<_> = text2.to_lowercase().split_whitespace().collect();
    
    if words1.is_empty() || words2.is_empty() {
        return 0.0;
    }
    
    let intersection = words1.intersection(&words2).count();
    let union = words1.union(&words2).count();
    
    intersection as f32 / union as f32
}

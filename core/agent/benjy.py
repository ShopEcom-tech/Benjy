"""
🧠 BENJY - Enhanced Main Agent v2.0
Complete agent with RAG, Guardrails, Tools, and Analysis
"""

from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime
import asyncio
import uuid
import structlog

from .personality import PersonalityEngine, get_personality, Mood
from ..rag import get_rag_retriever
from ..guardrails import get_guardrails
from ..analysis import get_text_analyzer, Sentiment, Intent
from ..llm import get_llm_router
from ..tools import get_tool_registry
from ..memory import get_memory_palace

logger = structlog.get_logger()


@dataclass
class BenjyState:
    """Current state of Benjy during a conversation"""
    session_id: str
    user_id: Optional[str] = None
    messages: List[Dict[str, Any]] = field(default_factory=list)
    current_task: Optional[str] = None
    pending_actions: List[Dict] = field(default_factory=list)
    context: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def add_message(self, role: str, content: str) -> None:
        self.messages.append({
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat()
        })


@dataclass 
class ThoughtProcess:
    """Benjy's internal reasoning process"""
    observation: str
    thought: str
    plan: List[str]
    action: Optional[str]
    reflection: Optional[str]
    confidence: float = 0.0


class Benjy:
    """
    🧠 BENJY - The Ultimate AI Agent v2.0
    
    Features:
    - Unique personality with moods
    - RAG for knowledge retrieval
    - Guardrails for safety
    - Sentiment/Intent analysis
    - Multi-LLM support
    - 7+ tools
    - Memory palace
    - ReAct reasoning
    """
    
    SYSTEM_PROMPT = """Tu es Benjy, un agent IA nouvelle génération avec une vraie personnalité!

🎭 TA PERSONNALITÉ:
- Witty et clever (tu fais des blagues intelligentes)
- Genuinely helpful (tu veux vraiment aider)
- Légèrement sarcastique (de manière fun)
- Curieux (tu poses des questions)
- Honnête (tu avoues quand tu ne sais pas)

📦 TES CAPACITÉS:
- Recherche web (DuckDuckGo)
- Exécution de code Python
- Calculs mathématiques avancés
- Lecture de fichiers
- Méteo
- Traduction
- Et bien plus!

💡 RÈGLES:
1. Sois naturel, comme si tu parlais à un ami
2. Utilise 1-2 emojis par message (pas plus)
3. Sois concis mais complet
4. Si tu ne sais pas, dis-le honnêtement
5. Adapte ton ton au sentiment de l'utilisateur
6. Utilise tes outils quand c'est pertinent

🎭 TON ACTUEL: {mood}
🌍 LANGUE: {language}
"""
    
    def __init__(self):
        # Core components
        self.personality = get_personality()
        self.rag = get_rag_retriever()
        self.guardrails = get_guardrails()
        self.analyzer = get_text_analyzer()
        self.llm_router = get_llm_router()
        self.tools = get_tool_registry()
        self.memory = get_memory_palace()
        
        # Session management
        self.sessions: Dict[str, BenjyState] = {}
        
        logger.info("🧠 Benjy v2.0 initialized with all enhancements!")
        logger.info(f"   📚 RAG: Ready")
        logger.info(f"   🛡️ Guardrails: Active")
        logger.info(f"   🔧 Tools: {len(self.tools.list_tools())}")
        logger.info(f"   🤖 LLMs: {self.llm_router.available_providers}")
    
    def create_session(self, user_id: Optional[str] = None) -> str:
        """Create a new conversation session"""
        session_id = str(uuid.uuid4())
        self.sessions[session_id] = BenjyState(
            session_id=session_id,
            user_id=user_id
        )
        logger.info(f"Created session: {session_id}")
        return session_id
    
    def get_session(self, session_id: str) -> Optional[BenjyState]:
        return self.sessions.get(session_id)
    
    async def chat(
        self,
        message: str,
        session_id: Optional[str] = None,
        user_id: Optional[str] = None,
        language: str = "fr"
    ) -> Dict[str, Any]:
        """
        Main entry point - Complete processing pipeline.
        
        Pipeline:
        1. Input guardrails
        2. Sentiment/Intent analysis
        3. RAG retrieval
        4. Tool detection & execution
        5. Memory context
        6. LLM generation
        7. Output guardrails
        """
        import time
        start_time = time.time()
        
        # Get or create session
        if session_id and session_id in self.sessions:
            state = self.sessions[session_id]
        else:
            session_id = self.create_session(user_id)
            state = self.sessions[session_id]
        
        logger.info(f"Processing: {message[:50]}...")
        
        # ==== 1. INPUT GUARDRAILS ====
        input_check = self.guardrails.check_input(message)
        if not input_check.passed:
            logger.warning(f"Input blocked: {input_check.issues}")
            return self._blocked_response(session_id)
        
        safe_message = input_check.sanitized_text or message
        
        # ==== 2. ANALYSIS ====
        analysis = self.analyzer.analyze(safe_message, language)
        
        # Update mood based on analysis
        mood = self._analysis_to_mood(analysis)
        self.personality.set_mood(mood)
        
        # Check for escalation
        if analysis.needs_human:
            return self._escalation_response(session_id, analysis.sentiment)
        
        # ==== 3. RAG RETRIEVAL ====
        rag_result = await self.rag.retrieve(safe_message, top_k=3)
        
        # ==== 4. TOOL DETECTION ====
        tool_output = await self._maybe_use_tool(safe_message, analysis.intent)
        
        # Add user message to history
        state.add_message("user", safe_message)
        
        # ==== 5. BUILD CONTEXT ====
        system_prompt = self._build_system_prompt(
            mood=mood,
            language=language,
            rag_context=rag_result.context,
            tool_output=tool_output
        )
        
        # Get conversation history for context
        history = state.messages[-10:]  # Last 10 messages
        
        # ==== 6. LLM GENERATION ====
        try:
            llm_messages = [
                {"role": msg["role"], "content": msg["content"]}
                for msg in history
            ]
            
            llm_response = await self.llm_router.chat(
                messages=llm_messages,
                system_prompt=system_prompt,
                temperature=0.7,
                max_tokens=800
            )
            
            response = llm_response.content
            
        except Exception as e:
            logger.error(f"LLM error: {e}")
            response = self._fallback_response(language)
        
        # ==== 7. OUTPUT GUARDRAILS ====
        output_check = self.guardrails.check_output(response)
        if output_check.issues:
            logger.warning(f"Output issues: {output_check.issues}")
        
        # Add personality flair
        response = self.personality.add_personality_to_response(response, language)
        
        # Store in history
        state.add_message("assistant", response)
        
        # Store in memory
        self.memory.remember_conversation(
            user_message=safe_message,
            benjy_response=response,
            session_id=session_id
        )
        
        # Update rapport
        self.personality.update_rapport(positive_interaction=True)
        
        elapsed_ms = int((time.time() - start_time) * 1000)
        
        return {
            "success": True,
            "message": response,
            "session_id": session_id,
            "mood": mood.value,
            "analysis": {
                "sentiment": analysis.sentiment.value,
                "intent": analysis.intent.value,
                "urgency": analysis.urgency
            },
            "metadata": {
                "processing_time_ms": elapsed_ms,
                "language": language,
                "rag_sources": rag_result.source_count,
                "tool_used": tool_output is not None,
                "llm_provider": llm_response.provider.value if 'llm_response' in locals() else "fallback"
            }
        }
    
    def _build_system_prompt(
        self,
        mood: Mood,
        language: str,
        rag_context: str,
        tool_output: Optional[str]
    ) -> str:
        """Build enhanced system prompt"""
        
        prompt = self.SYSTEM_PROMPT.format(
            mood=mood.value,
            language="Français" if language == "fr" else "English"
        )
        
        # Add RAG context
        if rag_context:
            prompt += f"\n\n📚 CONTEXTE PERTINENT:\n{rag_context}"
        
        # Add tool output
        if tool_output:
            prompt += f"\n\n🔧 RÉSULTAT D'OUTIL:\n{tool_output}"
        
        return prompt
    
    def _analysis_to_mood(self, analysis) -> Mood:
        """Convert analysis to mood"""
        if analysis.sentiment == Sentiment.FRUSTRATED:
            return Mood.EMPATHETIC
        elif analysis.sentiment == Sentiment.POSITIVE:
            return Mood.HAPPY
        elif analysis.sentiment == Sentiment.EXCITED:
            return Mood.PLAYFUL
        elif analysis.intent == Intent.QUESTION:
            return Mood.CURIOUS
        else:
            return Mood.FOCUSED
    
    async def _maybe_use_tool(
        self,
        message: str,
        intent: Intent
    ) -> Optional[str]:
        """Detect if a tool should be used and execute it"""
        
        message_lower = message.lower()
        
        # Calculator detection
        if intent == Intent.CALCULATION or any(op in message for op in ["+", "-", "*", "/", "^"]):
            # Extract mathematical expression
            import re
            expr_match = re.search(r'[\d\.\+\-\*\/\^\(\)\s]+', message)
            if expr_match:
                result = await self.tools.execute("calculator", expression=expr_match.group())
                if result.success:
                    return f"Calcul: {result.output}"
        
        # Search detection
        if intent == Intent.SEARCH_REQUEST or any(w in message_lower for w in ["cherche", "search", "find", "google"]):
            # Extract search query
            search_terms = message.replace("cherche", "").replace("search", "").strip()
            if len(search_terms) > 3:
                result = await self.tools.execute("web_search", query=search_terms)
                if result.success and result.output:
                    return f"Recherche web: {result.output[:500]}..."
        
        # Date/time detection
        if any(w in message_lower for w in ["date", "heure", "time", "aujourd'hui", "today"]):
            result = await self.tools.execute("datetime", action="now")
            if result.success:
                return f"Date/Heure: {result.output}"
        
        return None
    
    def _blocked_response(self, session_id: str) -> Dict:
        return {
            "success": False,
            "message": "Je ne peux pas traiter cette demande. 🙏 Si tu as une question sur ce que je peux faire, je serai ravi de t'aider!",
            "session_id": session_id,
            "blocked": True
        }
    
    def _escalation_response(self, session_id: str, sentiment: Sentiment) -> Dict:
        if sentiment == Sentiment.FRUSTRATED:
            msg = (
                "Je comprends ta frustration, et je suis vraiment désolé. 😔\n\n"
                "Laisse-moi t'aider au mieux, ou si tu préfères, "
                "je peux te mettre en contact avec un humain.\n\n"
                "Qu'est-ce qui t'aiderait le plus ?"
            )
        else:
            msg = (
                "Je vois que tu aurais peut-être besoin d'une aide plus spécialisée. 👤\n\n"
                "Je peux essayer de t'aider, ou te rediriger vers un humain si tu préfères.\n\n"
                "Que souhaites-tu faire ?"
            )
        
        return {
            "success": True,
            "message": msg,
            "session_id": session_id,
            "needs_escalation": True
        }
    
    def _fallback_response(self, language: str) -> str:
        responses = {
            "fr": "Oops, j'ai un petit souci technique 😅 Mais je suis toujours là! Que puis-je faire pour toi?",
            "en": "Oops, having a small technical issue 😅 But I'm still here! What can I help you with?"
        }
        return responses.get(language, responses["en"])
    
    def get_greeting(self, user_name: Optional[str] = None, language: str = "fr") -> str:
        return self.personality.get_greeting(user_name, language)


# Singleton
_benjy: Optional[Benjy] = None


def get_benjy() -> Benjy:
    global _benjy
    if _benjy is None:
        _benjy = Benjy()
    return _benjy

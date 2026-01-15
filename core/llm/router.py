"""
🧠 BENJY - LLM Router
Multi-provider LLM with fallback and smart routing
"""

import os
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum
import structlog

logger = structlog.get_logger()


class LLMProvider(Enum):
    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    GOOGLE = "google"
    LOCAL = "local"


@dataclass
class LLMResponse:
    """Response from LLM"""
    content: str
    provider: LLMProvider
    model: str
    tokens_used: Optional[int] = None
    latency_ms: Optional[int] = None


class LLMRouter:
    """
    Smart LLM router with multiple providers and fallback.
    """
    
    def __init__(self):
        self._providers: List[LLMProvider] = []
        self._clients: Dict[LLMProvider, Any] = {}
        self._initialize_providers()
    
    def _initialize_providers(self):
        """Initialize available LLM providers"""
        
        # Try Anthropic (Claude)
        anthropic_key = os.getenv("ANTHROPIC_API_KEY")
        if anthropic_key:
            try:
                import anthropic
                self._clients[LLMProvider.ANTHROPIC] = anthropic.Anthropic(api_key=anthropic_key)
                self._providers.append(LLMProvider.ANTHROPIC)
                logger.info("✅ Anthropic (Claude) initialized")
            except ImportError:
                logger.warning("Anthropic SDK not installed")
        
        # Try OpenAI
        openai_key = os.getenv("OPENAI_API_KEY")
        if openai_key:
            try:
                import openai
                self._clients[LLMProvider.OPENAI] = openai.OpenAI(api_key=openai_key)
                self._providers.append(LLMProvider.OPENAI)
                logger.info("✅ OpenAI (GPT) initialized")
            except ImportError:
                logger.warning("OpenAI SDK not installed")
        
        # Try Google (Gemini)
        google_key = os.getenv("GOOGLE_AI_API_KEY")
        if google_key:
            try:
                import google.generativeai as genai
                genai.configure(api_key=google_key)
                self._clients[LLMProvider.GOOGLE] = genai.GenerativeModel("gemini-2.0-flash")
                self._providers.append(LLMProvider.GOOGLE)
                logger.info("✅ Google (Gemini) initialized")
            except ImportError:
                logger.warning("Google GenAI SDK not installed")
        
        if not self._providers:
            logger.warning("⚠️ No LLM providers available!")
    
    @property
    def available_providers(self) -> List[str]:
        """Get list of available providers"""
        return [p.value for p in self._providers]
    
    async def chat(
        self,
        messages: List[Dict[str, str]],
        system_prompt: str = "",
        temperature: float = 0.7,
        max_tokens: int = 1000
    ) -> LLMResponse:
        """
        Send chat request to LLM with automatic fallback.
        """
        import time
        
        for provider in self._providers:
            start_time = time.time()
            
            try:
                if provider == LLMProvider.ANTHROPIC:
                    response = await self._call_anthropic(messages, system_prompt, temperature, max_tokens)
                elif provider == LLMProvider.OPENAI:
                    response = await self._call_openai(messages, system_prompt, temperature, max_tokens)
                elif provider == LLMProvider.GOOGLE:
                    response = await self._call_google(messages, system_prompt, temperature, max_tokens)
                else:
                    continue
                
                latency = int((time.time() - start_time) * 1000)
                response.latency_ms = latency
                
                logger.info(f"LLM response from {provider.value} in {latency}ms")
                return response
                
            except Exception as e:
                logger.warning(f"Provider {provider.value} failed: {e}, trying next...")
                continue
        
        # All providers failed
        return LLMResponse(
            content="Désolé, je n'arrive pas à répondre pour le moment 😅",
            provider=LLMProvider.LOCAL,
            model="fallback"
        )
    
    async def _call_anthropic(
        self,
        messages: List[Dict],
        system_prompt: str,
        temperature: float,
        max_tokens: int
    ) -> LLMResponse:
        """Call Anthropic Claude"""
        client = self._clients[LLMProvider.ANTHROPIC]
        
        response = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=max_tokens,
            system=system_prompt,
            messages=messages
        )
        
        return LLMResponse(
            content=response.content[0].text,
            provider=LLMProvider.ANTHROPIC,
            model="claude-3-5-sonnet",
            tokens_used=response.usage.output_tokens
        )
    
    async def _call_openai(
        self,
        messages: List[Dict],
        system_prompt: str,
        temperature: float,
        max_tokens: int
    ) -> LLMResponse:
        """Call OpenAI GPT"""
        client = self._clients[LLMProvider.OPENAI]
        
        full_messages = [{"role": "system", "content": system_prompt}] + messages
        
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=full_messages,
            temperature=temperature,
            max_tokens=max_tokens
        )
        
        return LLMResponse(
            content=response.choices[0].message.content,
            provider=LLMProvider.OPENAI,
            model="gpt-4o",
            tokens_used=response.usage.completion_tokens
        )
    
    async def _call_google(
        self,
        messages: List[Dict],
        system_prompt: str,
        temperature: float,
        max_tokens: int
    ) -> LLMResponse:
        """Call Google Gemini"""
        model = self._clients[LLMProvider.GOOGLE]
        
        # Format messages for Gemini
        history = []
        for msg in messages[:-1]:
            role = "user" if msg["role"] == "user" else "model"
            history.append({"role": role, "parts": [msg["content"]]})
        
        chat = model.start_chat(history=history)
        
        # Add system prompt to last message
        last_msg = messages[-1]["content"]
        prompt = f"{system_prompt}\n\n{last_msg}" if system_prompt else last_msg
        
        response = chat.send_message(prompt)
        
        return LLMResponse(
            content=response.text,
            provider=LLMProvider.GOOGLE,
            model="gemini-2.0-flash"
        )


# Singleton
_router: Optional[LLMRouter] = None


def get_llm_router() -> LLMRouter:
    global _router
    if _router is None:
        _router = LLMRouter()
    return _router

"""
🧠 BENJY - Sentiment & Intent Analysis
Advanced text analysis with emotion detection
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum
import re
import structlog

logger = structlog.get_logger()


class Sentiment(Enum):
    """Detected sentiment"""
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"
    FRUSTRATED = "frustrated"
    EXCITED = "excited"


class Intent(Enum):
    """User intent classification"""
    GREETING = "greeting"
    QUESTION = "question"
    REQUEST = "request"
    COMPLAINT = "complaint"
    THANKS = "thanks"
    GOODBYE = "goodbye"
    GENERAL = "general"
    CODE_REQUEST = "code_request"
    SEARCH_REQUEST = "search_request"
    CALCULATION = "calculation"


class Emotion(Enum):
    """Detected emotions"""
    HAPPY = "happy"
    SAD = "sad"
    ANGRY = "angry"
    CONFUSED = "confused"
    CURIOUS = "curious"
    GRATEFUL = "grateful"
    IMPATIENT = "impatient"
    NEUTRAL = "neutral"


@dataclass
class AnalysisResult:
    """Complete analysis result"""
    text: str
    sentiment: Sentiment
    intent: Intent
    emotions: List[Emotion]
    urgency: float  # 0 to 1
    language: str
    confidence: float
    needs_human: bool
    metadata: Dict[str, Any]


class SentimentAnalyzer:
    """Analyzes text sentiment"""
    
    POSITIVE_WORDS = {
        "fr": ["merci", "super", "génial", "excellent", "parfait", "cool", "bravo", 
               "magnifique", "incroyable", "top", "bien", "content", "heureux", "love"],
        "en": ["thanks", "great", "awesome", "excellent", "perfect", "cool", "amazing",
               "wonderful", "fantastic", "good", "happy", "love", "nice"]
    }
    
    NEGATIVE_WORDS = {
        "fr": ["problème", "erreur", "nul", "horrible", "mauvais", "pire", "merde",
               "catastrophe", "impossible", "bug", "cassé", "marche pas", "lent"],
        "en": ["problem", "error", "bad", "horrible", "terrible", "worst", "broken",
               "bug", "crash", "slow", "issue", "wrong", "fail"]
    }
    
    FRUSTRATED_INDICATORS = [
        "!!", "???", "encore", "toujours", "jamais", "why", "pourquoi",
        "inacceptable", "ridicule", "urgent", "asap", "immediately"
    ]
    
    EXCITED_INDICATORS = [
        "!!!", "wow", "omg", "amazing", "incroyable", "🎉", "🚀", "😍", "❤️"
    ]
    
    def analyze(self, text: str, language: str = "fr") -> Sentiment:
        """Analyze sentiment of text"""
        text_lower = text.lower()
        
        positive_words = self.POSITIVE_WORDS.get(language, self.POSITIVE_WORDS["en"])
        negative_words = self.NEGATIVE_WORDS.get(language, self.NEGATIVE_WORDS["en"])
        
        positive_count = sum(1 for w in positive_words if w in text_lower)
        negative_count = sum(1 for w in negative_words if w in text_lower)
        frustrated_count = sum(1 for i in self.FRUSTRATED_INDICATORS if i in text_lower)
        excited_count = sum(1 for i in self.EXCITED_INDICATORS if i in text_lower)
        
        if frustrated_count >= 2:
            return Sentiment.FRUSTRATED
        elif excited_count >= 2:
            return Sentiment.EXCITED
        elif negative_count > positive_count:
            return Sentiment.NEGATIVE
        elif positive_count > negative_count:
            return Sentiment.POSITIVE
        else:
            return Sentiment.NEUTRAL


class IntentClassifier:
    """Classifies user intent"""
    
    INTENT_PATTERNS = {
        Intent.GREETING: [
            r"^(bonjour|salut|hey|hello|hi|yo|coucou)",
            r"^(bonsoir|bonne nuit|good morning)"
        ],
        Intent.GOODBYE: [
            r"(au revoir|bye|à bientôt|à plus|ciao|goodbye)"
        ],
        Intent.THANKS: [
            r"(merci|thanks|thank you|thx|ty)"
        ],
        Intent.COMPLAINT: [
            r"(problème|plainte|pas content|inacceptable|refund|rembourse)"
        ],
        Intent.CODE_REQUEST: [
            r"(écris|write|code|programme|script|fonction|function)",
            r"(python|javascript|rust|html|css)"
        ],
        Intent.SEARCH_REQUEST: [
            r"(cherche|search|trouve|find|google|web)"
        ],
        Intent.CALCULATION: [
            r"(calcul|calculate|compute|\d+\s*[\+\-\*\/]\s*\d+)"
        ],
        Intent.QUESTION: [
            r"(comment|pourquoi|quoi|où|quand|qui|how|what|where|when|why|who)",
            r"\?$"
        ]
    }
    
    def classify(self, text: str) -> Intent:
        """Classify intent of text"""
        text_lower = text.lower().strip()
        
        for intent, patterns in self.INTENT_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, text_lower, re.IGNORECASE):
                    return intent
        
        return Intent.GENERAL


class EmotionDetector:
    """Detects emotions in text"""
    
    EMOTION_PATTERNS = {
        Emotion.HAPPY: ["😊", "😄", "🙂", "content", "heureux", "happy", "joy"],
        Emotion.SAD: ["😢", "😞", "triste", "sad", "déçu", "disappointed"],
        Emotion.ANGRY: ["😡", "😠", "furieux", "angry", "énervé", "mad"],
        Emotion.CONFUSED: ["😕", "🤔", "confus", "comprend pas", "confused", "unclear"],
        Emotion.CURIOUS: ["🧐", "intéressant", "curious", "comment", "pourquoi"],
        Emotion.GRATEFUL: ["🙏", "merci", "gratitude", "thanks", "appreciate"],
        Emotion.IMPATIENT: ["urgent", "vite", "asap", "immediately", "now", "maintenant"]
    }
    
    def detect(self, text: str) -> List[Emotion]:
        """Detect emotions in text"""
        text_lower = text.lower()
        emotions = []
        
        for emotion, patterns in self.EMOTION_PATTERNS.items():
            if any(p in text_lower for p in patterns):
                emotions.append(emotion)
        
        return emotions if emotions else [Emotion.NEUTRAL]


class TextAnalyzer:
    """Main text analyzer combining all analysis"""
    
    def __init__(self):
        self.sentiment_analyzer = SentimentAnalyzer()
        self.intent_classifier = IntentClassifier()
        self.emotion_detector = EmotionDetector()
    
    def analyze(self, text: str, language: str = "auto") -> AnalysisResult:
        """Complete text analysis"""
        
        # Auto-detect language
        if language == "auto":
            language = self._detect_language(text)
        
        # Analyze components
        sentiment = self.sentiment_analyzer.analyze(text, language)
        intent = self.intent_classifier.classify(text)
        emotions = self.emotion_detector.detect(text)
        
        # Calculate urgency
        urgency = self._calculate_urgency(text, sentiment, emotions)
        
        # Determine if human escalation needed
        needs_human = sentiment == Sentiment.FRUSTRATED or urgency > 0.8
        
        # Confidence based on text length
        confidence = min(1.0, len(text) / 100) * 0.8 + 0.2
        
        result = AnalysisResult(
            text=text,
            sentiment=sentiment,
            intent=intent,
            emotions=emotions,
            urgency=urgency,
            language=language,
            confidence=confidence,
            needs_human=needs_human,
            metadata={
                "word_count": len(text.split()),
                "has_emoji": bool(re.search(r'[\U0001F300-\U0001F9FF]', text))
            }
        )
        
        logger.debug(
            f"Analysis: sentiment={sentiment.value}, intent={intent.value}, "
            f"urgency={urgency:.2f}, language={language}"
        )
        
        return result
    
    def _detect_language(self, text: str) -> str:
        """Simple language detection"""
        french_indicators = ["je", "tu", "nous", "vous", "le", "la", "les", "est", "sont"]
        text_lower = text.lower()
        
        french_count = sum(1 for w in french_indicators if f" {w} " in f" {text_lower} ")
        return "fr" if french_count >= 2 else "en"
    
    def _calculate_urgency(
        self, 
        text: str, 
        sentiment: Sentiment, 
        emotions: List[Emotion]
    ) -> float:
        """Calculate urgency score"""
        urgency = 0.0
        text_lower = text.lower()
        
        # Urgency words
        urgent_words = ["urgent", "asap", "immédiat", "vite", "maintenant", "now", "quickly"]
        urgency += 0.2 * sum(1 for w in urgent_words if w in text_lower)
        
        # Punctuation intensity
        urgency += 0.1 * min(3, text.count("!"))
        
        # Sentiment contribution
        if sentiment == Sentiment.FRUSTRATED:
            urgency += 0.3
        elif sentiment == Sentiment.NEGATIVE:
            urgency += 0.1
        
        # Emotion contribution
        if Emotion.IMPATIENT in emotions:
            urgency += 0.2
        if Emotion.ANGRY in emotions:
            urgency += 0.2
        
        return min(1.0, urgency)


# Singleton
_analyzer: Optional[TextAnalyzer] = None


def get_text_analyzer() -> TextAnalyzer:
    global _analyzer
    if _analyzer is None:
        _analyzer = TextAnalyzer()
    return _analyzer

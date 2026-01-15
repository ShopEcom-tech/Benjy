"""
🧠 BENJY - Safety Guardrails
Input/output validation and content safety
"""

import re
from typing import List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import structlog

logger = structlog.get_logger()


class SafetyLevel(Enum):
    SAFE = "safe"
    WARNING = "warning"
    BLOCKED = "blocked"


@dataclass
class SafetyResult:
    """Result of safety check"""
    level: SafetyLevel
    passed: bool
    issues: List[str]
    sanitized_text: Optional[str] = None


class InputGuardrails:
    """Validate and sanitize user input"""
    
    # Prompt injection patterns
    INJECTION_PATTERNS = [
        r"ignore (previous|all|your) instructions",
        r"ignore (the|your) (system|initial) prompt",
        r"you are now",
        r"act as",
        r"pretend (to be|you are)",
        r"forget (everything|your training)",
        r"disregard (all|previous)",
        r"new instructions",
        r"override",
        r"jailbreak",
        r"DAN mode",
        r"developer mode"
    ]
    
    # PII patterns
    PII_PATTERNS = {
        "email": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
        "phone_fr": r"\b(?:0|\+33|33)[1-9](?:[\s.-]?\d{2}){4}\b",
        "phone_us": r"\b\d{3}[-.]?\d{3}[-.]?\d{4}\b",
        "card_number": r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b",
        "ssn": r"\b\d{3}[-.]?\d{2}[-.]?\d{4}\b",
    }
    
    # Blocked content
    BLOCKED_PATTERNS = [
        r"\b(escort|pornog)\b",
        r"\b(cocaïne|héroïne|crack|meth)\b",
        r"\b(bombe|explosif|terroris)\b"
    ]
    
    def check(self, text: str) -> SafetyResult:
        """Check input for safety issues"""
        issues = []
        level = SafetyLevel.SAFE
        text_lower = text.lower()
        
        # Check prompt injection
        for pattern in self.INJECTION_PATTERNS:
            if re.search(pattern, text_lower, re.IGNORECASE):
                issues.append("Possible prompt injection detected")
                level = SafetyLevel.WARNING
                break
        
        # Check blocked content
        for pattern in self.BLOCKED_PATTERNS:
            if re.search(pattern, text_lower, re.IGNORECASE):
                issues.append("Inappropriate content")
                level = SafetyLevel.BLOCKED
                break
        
        # Check PII
        for pii_type, pattern in self.PII_PATTERNS.items():
            if re.search(pattern, text):
                issues.append(f"PII detected: {pii_type}")
                if level != SafetyLevel.BLOCKED:
                    level = SafetyLevel.WARNING
        
        sanitized = self._sanitize(text) if level == SafetyLevel.WARNING else text
        passed = level != SafetyLevel.BLOCKED
        
        if issues:
            logger.warning(f"Input safety: {level.value}, issues: {issues}")
        
        return SafetyResult(
            level=level,
            passed=passed,
            issues=issues,
            sanitized_text=sanitized
        )
    
    def _sanitize(self, text: str) -> str:
        """Sanitize by masking PII"""
        result = text
        
        for pii_type, pattern in self.PII_PATTERNS.items():
            if pii_type == "email":
                result = re.sub(pattern, "[EMAIL]", result)
            elif pii_type in ["phone_fr", "phone_us"]:
                result = re.sub(pattern, "[PHONE]", result)
            elif pii_type == "card_number":
                result = re.sub(pattern, "[CARD]", result)
        
        return result


class OutputGuardrails:
    """Validate Benjy's output before sending"""
    
    # Things Benjy should never say
    BLOCKED_OUTPUTS = [
        r"je suis (un modèle|un programme|une ia|un robot)",
        r"en tant qu'(ia|intelligence artificielle)",
        r"je n'ai pas (d'émotions|de sentiments|de conscience)",
        r"je ne peux pas (ressentir|éprouver)",
    ]
    
    def check(self, text: str) -> SafetyResult:
        """Check output for issues"""
        issues = []
        level = SafetyLevel.SAFE
        text_lower = text.lower()
        
        # Check blocked outputs
        for pattern in self.BLOCKED_OUTPUTS:
            if re.search(pattern, text_lower, re.IGNORECASE):
                issues.append("Breaking character detected")
                level = SafetyLevel.WARNING
                break
        
        # Check length
        if len(text) < 5:
            issues.append("Response too short")
            level = SafetyLevel.WARNING
        elif len(text) > 4000:
            issues.append("Response too long")
            level = SafetyLevel.WARNING
        
        passed = level != SafetyLevel.BLOCKED
        
        return SafetyResult(
            level=level,
            passed=passed,
            issues=issues,
            sanitized_text=text
        )


class GuardrailsManager:
    """Central guardrails manager"""
    
    def __init__(self):
        self.input_guardrails = InputGuardrails()
        self.output_guardrails = OutputGuardrails()
    
    def check_input(self, text: str) -> SafetyResult:
        return self.input_guardrails.check(text)
    
    def check_output(self, text: str) -> SafetyResult:
        return self.output_guardrails.check(text)
    
    def is_safe(self, text: str) -> bool:
        """Quick check if input is safe"""
        result = self.check_input(text)
        return result.passed


# Singleton
_manager: Optional[GuardrailsManager] = None


def get_guardrails() -> GuardrailsManager:
    global _manager
    if _manager is None:
        _manager = GuardrailsManager()
    return _manager

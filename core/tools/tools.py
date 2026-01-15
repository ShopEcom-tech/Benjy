"""
🧠 BENJY - Enhanced Tools System
Complete toolset for Benjy with web search, code execution, and more
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass
import httpx
import asyncio
import subprocess
import os
import math
import re
from datetime import datetime, timedelta
import structlog

logger = structlog.get_logger()


@dataclass
class ToolResult:
    """Result from tool execution"""
    success: bool
    output: Any
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    execution_time_ms: Optional[int] = None


class BaseTool(ABC):
    """Base class for all tools"""
    
    name: str
    description: str
    examples: List[str] = []
    
    @abstractmethod
    async def execute(self, **kwargs) -> ToolResult:
        pass
    
    def get_schema(self) -> Dict:
        return {
            "name": self.name,
            "description": self.description,
            "examples": self.examples,
            "parameters": self._get_parameters()
        }
    
    def _get_parameters(self) -> Dict:
        return {}


class WebSearchTool(BaseTool):
    """Search the web using DuckDuckGo"""
    
    name = "web_search"
    description = "Search the web for current information"
    examples = ["Search for latest Python news", "Find info about Rust programming"]
    
    async def execute(self, query: str, max_results: int = 5) -> ToolResult:
        import time
        start = time.time()
        
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(
                    "https://api.duckduckgo.com/",
                    params={"q": query, "format": "json", "no_html": "1"}
                )
                data = response.json()
            
            results = []
            
            # Abstract
            if data.get("Abstract"):
                results.append({
                    "type": "answer",
                    "text": data["Abstract"],
                    "source": data.get("AbstractSource", ""),
                    "url": data.get("AbstractURL", "")
                })
            
            # Related topics
            for topic in data.get("RelatedTopics", [])[:max_results]:
                if isinstance(topic, dict) and "Text" in topic:
                    results.append({
                        "type": "related",
                        "text": topic["Text"],
                        "url": topic.get("FirstURL", "")
                    })
            
            elapsed_ms = int((time.time() - start) * 1000)
            
            return ToolResult(
                success=True,
                output=results,
                metadata={"query": query, "result_count": len(results)},
                execution_time_ms=elapsed_ms
            )
            
        except Exception as e:
            return ToolResult(success=False, output=None, error=str(e))


class CodeExecutorTool(BaseTool):
    """Execute Python code safely"""
    
    name = "code_executor"
    description = "Execute Python code and return the result"
    examples = ["Calculate 2 + 2", "Generate a list of squares"]
    
    FORBIDDEN = [
        "os.system", "subprocess", "eval(", "exec(", "__import__",
        "open(", "file(", "input(", "raw_input", "compile(",
        "globals(", "locals(", "vars(", "dir(", "getattr",
        "setattr", "delattr", "exec", "execfile"
    ]
    
    async def execute(self, code: str, timeout: int = 5) -> ToolResult:
        import time
        start = time.time()
        
        # Security check
        for forbidden in self.FORBIDDEN:
            if forbidden in code:
                return ToolResult(
                    success=False,
                    output=None,
                    error=f"Opération interdite: {forbidden}"
                )
        
        try:
            # Safe builtins
            safe_builtins = {
                "print": print, "len": len, "range": range, "str": str,
                "int": int, "float": float, "bool": bool, "list": list,
                "dict": dict, "set": set, "tuple": tuple, "sum": sum,
                "min": min, "max": max, "abs": abs, "round": round,
                "sorted": sorted, "reversed": reversed, "enumerate": enumerate,
                "zip": zip, "map": map, "filter": filter, "any": any,
                "all": all, "type": type, "isinstance": isinstance,
                "True": True, "False": False, "None": None,
                # Math functions
                "sqrt": math.sqrt, "sin": math.sin, "cos": math.cos,
                "tan": math.tan, "log": math.log, "exp": math.exp,
                "pi": math.pi, "e": math.e, "pow": pow,
            }
            
            # Capture stdout
            from io import StringIO
            import sys
            
            old_stdout = sys.stdout
            sys.stdout = captured = StringIO()
            
            result = None
            try:
                # Try as expression first
                result = eval(code, {"__builtins__": safe_builtins})
            except SyntaxError:
                # Run as statements
                exec(code, {"__builtins__": safe_builtins})
            finally:
                output = captured.getvalue()
                sys.stdout = old_stdout
            
            elapsed_ms = int((time.time() - start) * 1000)
            
            return ToolResult(
                success=True,
                output=result if result is not None else output or "Code exécuté ✓",
                metadata={"code_length": len(code)},
                execution_time_ms=elapsed_ms
            )
            
        except Exception as e:
            return ToolResult(success=False, output=None, error=str(e))


class CalculatorTool(BaseTool):
    """Advanced mathematical calculator"""
    
    name = "calculator"
    description = "Perform mathematical calculations"
    examples = ["2 + 2", "sqrt(16)", "sin(pi/2)"]
    
    async def execute(self, expression: str) -> ToolResult:
        safe_dict = {
            "abs": abs, "round": round, "min": min, "max": max,
            "sum": sum, "pow": pow, "sqrt": math.sqrt,
            "sin": math.sin, "cos": math.cos, "tan": math.tan,
            "asin": math.asin, "acos": math.acos, "atan": math.atan,
            "log": math.log, "log10": math.log10, "log2": math.log2,
            "exp": math.exp, "floor": math.floor, "ceil": math.ceil,
            "pi": math.pi, "e": math.e, "inf": math.inf,
            "factorial": math.factorial, "gcd": math.gcd,
        }
        
        try:
            # Clean expression
            clean = expression.replace("^", "**").replace("×", "*").replace("÷", "/")
            result = eval(clean, {"__builtins__": {}}, safe_dict)
            
            return ToolResult(
                success=True,
                output={"expression": expression, "result": result}
            )
        except Exception as e:
            return ToolResult(success=False, output=None, error=str(e))


class DateTimeTool(BaseTool):
    """Date and time operations"""
    
    name = "datetime"
    description = "Get current date/time or calculate dates"
    examples = ["Get current time", "Date in 30 days"]
    
    async def execute(
        self,
        action: str = "now",
        days_offset: int = 0,
        format: str = "iso"
    ) -> ToolResult:
        now = datetime.now()
        
        if action == "now":
            return ToolResult(
                success=True,
                output={
                    "date": now.strftime("%Y-%m-%d"),
                    "time": now.strftime("%H:%M:%S"),
                    "day": now.strftime("%A"),
                    "iso": now.isoformat(),
                    "timestamp": int(now.timestamp())
                }
            )
        elif action == "future" or action == "offset":
            target = now + timedelta(days=days_offset)
            return ToolResult(
                success=True,
                output={
                    "date": target.strftime("%Y-%m-%d"),
                    "day": target.strftime("%A"),
                    "days_from_now": days_offset,
                    "iso": target.isoformat()
                }
            )
        elif action == "format":
            return ToolResult(
                success=True,
                output=now.strftime(format)
            )
        else:
            return ToolResult(success=False, error=f"Unknown action: {action}")


class FileReaderTool(BaseTool):
    """Read files from the filesystem"""
    
    name = "file_reader"
    description = "Read content from a file"
    examples = ["Read README.md", "Show config.json"]
    
    ALLOWED_EXTENSIONS = [
        ".txt", ".md", ".json", ".py", ".js", ".ts", ".html", ".css",
        ".yaml", ".yml", ".toml", ".xml", ".csv", ".log"
    ]
    MAX_SIZE = 100 * 1024  # 100KB
    
    async def execute(self, path: str, max_lines: int = 100) -> ToolResult:
        try:
            # Security checks
            ext = os.path.splitext(path)[1].lower()
            if ext not in self.ALLOWED_EXTENSIONS:
                return ToolResult(
                    success=False,
                    error=f"Extension non autorisée: {ext}"
                )
            
            if not os.path.exists(path):
                return ToolResult(success=False, error="Fichier non trouvé")
            
            if os.path.getsize(path) > self.MAX_SIZE:
                return ToolResult(success=False, error="Fichier trop volumineux (>100KB)")
            
            with open(path, "r", encoding="utf-8") as f:
                lines = f.readlines()[:max_lines]
                content = "".join(lines)
            
            return ToolResult(
                success=True,
                output=content,
                metadata={"path": path, "lines": len(lines), "size": len(content)}
            )
            
        except Exception as e:
            return ToolResult(success=False, error=str(e))


class WeatherTool(BaseTool):
    """Get weather information"""
    
    name = "weather"
    description = "Get current weather for a location"
    examples = ["Weather in Paris", "Temperature in London"]
    
    async def execute(self, city: str) -> ToolResult:
        # Note: In production, use a real weather API
        # This is a mock for demonstration
        mock_weather = {
            "paris": {"temp": 12, "condition": "Nuageux", "humidity": 75},
            "london": {"temp": 8, "condition": "Rainy", "humidity": 85},
            "tokyo": {"temp": 18, "condition": "Sunny", "humidity": 60},
            "new york": {"temp": 5, "condition": "Cold", "humidity": 65},
        }
        
        city_lower = city.lower()
        if city_lower in mock_weather:
            data = mock_weather[city_lower]
            return ToolResult(
                success=True,
                output={
                    "city": city,
                    "temperature": f"{data['temp']}°C",
                    "condition": data["condition"],
                    "humidity": f"{data['humidity']}%"
                }
            )
        else:
            return ToolResult(
                success=True,
                output={
                    "city": city,
                    "temperature": "15°C",
                    "condition": "Unknown",
                    "note": "Using default values (API not configured)"
                }
            )


class TranslatorTool(BaseTool):
    """Simple translation helper"""
    
    name = "translator"
    description = "Translate between languages"
    examples = ["Translate 'hello' to French"]
    
    COMMON_TRANSLATIONS = {
        "hello": {"fr": "bonjour", "es": "hola", "de": "hallo"},
        "goodbye": {"fr": "au revoir", "es": "adiós", "de": "auf wiedersehen"},
        "thank you": {"fr": "merci", "es": "gracias", "de": "danke"},
        "yes": {"fr": "oui", "es": "sí", "de": "ja"},
        "no": {"fr": "non", "es": "no", "de": "nein"},
    }
    
    async def execute(
        self,
        text: str,
        target_lang: str = "fr"
    ) -> ToolResult:
        text_lower = text.lower()
        
        if text_lower in self.COMMON_TRANSLATIONS:
            translations = self.COMMON_TRANSLATIONS[text_lower]
            if target_lang in translations:
                return ToolResult(
                    success=True,
                    output={
                        "original": text,
                        "translated": translations[target_lang],
                        "target_language": target_lang
                    }
                )
        
        return ToolResult(
            success=False,
            error="Traduction non disponible (utiliser un LLM pour les traductions complexes)"
        )


class ToolRegistry:
    """Registry for all available tools"""
    
    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}
        self._register_defaults()
    
    def _register_defaults(self):
        """Register all default tools"""
        default_tools = [
            WebSearchTool(),
            CodeExecutorTool(),
            CalculatorTool(),
            DateTimeTool(),
            FileReaderTool(),
            WeatherTool(),
            TranslatorTool(),
        ]
        
        for tool in default_tools:
            self.register(tool)
        
        logger.info(f"🔧 Registered {len(self._tools)} tools")
    
    def register(self, tool: BaseTool) -> None:
        self._tools[tool.name] = tool
    
    def get(self, name: str) -> Optional[BaseTool]:
        return self._tools.get(name)
    
    def list_tools(self) -> List[str]:
        return list(self._tools.keys())
    
    def get_schemas(self) -> List[Dict]:
        return [tool.get_schema() for tool in self._tools.values()]
    
    async def execute(self, tool_name: str, **kwargs) -> ToolResult:
        tool = self.get(tool_name)
        if not tool:
            return ToolResult(success=False, error=f"Tool not found: {tool_name}")
        return await tool.execute(**kwargs)


# Singleton
_registry: Optional[ToolRegistry] = None


def get_tool_registry() -> ToolRegistry:
    global _registry
    if _registry is None:
        _registry = ToolRegistry()
    return _registry

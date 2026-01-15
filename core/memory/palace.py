"""
🧠 BENJY - Memory Palace
Advanced memory system with episodic, semantic, and working memory
"""

from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from collections import deque
import json
import hashlib
import structlog

logger = structlog.get_logger()


@dataclass
class MemoryItem:
    """A single memory item"""
    id: str
    content: Any
    memory_type: str  # episodic, semantic, procedural
    created_at: str
    last_accessed: str
    access_count: int = 0
    importance: float = 0.5  # 0 to 1
    decay_rate: float = 0.1  # How fast the memory fades
    associations: List[str] = field(default_factory=list)  # Related memory IDs
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> "MemoryItem":
        return cls(**data)
    
    def get_strength(self) -> float:
        """Calculate current memory strength (considering decay)"""
        now = datetime.utcnow()
        created = datetime.fromisoformat(self.created_at)
        age_hours = (now - created).total_seconds() / 3600
        
        # Strength decays over time but access boosts it
        base_strength = self.importance
        decay_factor = max(0.1, 1 - (age_hours * self.decay_rate / 100))
        access_boost = min(0.3, self.access_count * 0.05)
        
        return min(1.0, base_strength * decay_factor + access_boost)


class EpisodicMemory:
    """
    Memory of specific events and experiences.
    "What happened" memory.
    """
    
    def __init__(self, max_episodes: int = 1000):
        self._episodes: Dict[str, MemoryItem] = {}
        self._timeline: List[str] = []  # Chronological order
        self._max_episodes = max_episodes
    
    def remember_episode(
        self,
        content: Dict[str, Any],
        importance: float = 0.5,
        metadata: Optional[Dict] = None
    ) -> str:
        """Store a new episode"""
        
        episode_id = self._generate_id(content)
        now = datetime.utcnow().isoformat()
        
        memory = MemoryItem(
            id=episode_id,
            content=content,
            memory_type="episodic",
            created_at=now,
            last_accessed=now,
            importance=importance,
            metadata=metadata or {}
        )
        
        self._episodes[episode_id] = memory
        self._timeline.append(episode_id)
        
        # Prune old memories if needed
        self._prune()
        
        logger.debug(f"Stored episode: {episode_id}")
        return episode_id
    
    def recall(self, episode_id: str) -> Optional[Dict]:
        """Recall a specific episode"""
        if episode_id in self._episodes:
            memory = self._episodes[episode_id]
            memory.last_accessed = datetime.utcnow().isoformat()
            memory.access_count += 1
            return memory.content
        return None
    
    def recall_recent(self, n: int = 10) -> List[Dict]:
        """Recall n most recent episodes"""
        recent_ids = self._timeline[-n:]
        episodes = []
        for eid in reversed(recent_ids):
            if eid in self._episodes:
                episodes.append(self._episodes[eid].content)
        return episodes
    
    def search(self, query: str, max_results: int = 5) -> List[MemoryItem]:
        """Search episodes by content"""
        query_lower = query.lower()
        matches = []
        
        for memory in self._episodes.values():
            content_str = json.dumps(memory.content).lower()
            if query_lower in content_str:
                matches.append(memory)
        
        # Sort by strength
        matches.sort(key=lambda m: m.get_strength(), reverse=True)
        return matches[:max_results]
    
    def _generate_id(self, content: Dict) -> str:
        content_str = json.dumps(content, sort_keys=True)
        hash_val = hashlib.md5(content_str.encode()).hexdigest()[:8]
        timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        return f"ep_{timestamp}_{hash_val}"
    
    def _prune(self) -> None:
        """Remove old, weak memories"""
        if len(self._episodes) > self._max_episodes:
            # Find weakest memories
            sorted_memories = sorted(
                self._episodes.values(),
                key=lambda m: m.get_strength()
            )
            
            # Remove bottom 10%
            to_remove = len(self._episodes) - int(self._max_episodes * 0.9)
            for memory in sorted_memories[:to_remove]:
                del self._episodes[memory.id]
                if memory.id in self._timeline:
                    self._timeline.remove(memory.id)


class SemanticMemory:
    """
    Memory of facts and knowledge.
    "What you know" memory.
    """
    
    def __init__(self):
        self._facts: Dict[str, MemoryItem] = {}
        self._categories: Dict[str, List[str]] = {}  # category -> fact IDs
    
    def learn(
        self,
        key: str,
        fact: Any,
        category: str = "general",
        importance: float = 0.7
    ) -> str:
        """Learn a new fact"""
        
        fact_id = f"fact_{hashlib.md5(key.encode()).hexdigest()[:8]}"
        now = datetime.utcnow().isoformat()
        
        memory = MemoryItem(
            id=fact_id,
            content={"key": key, "value": fact},
            memory_type="semantic",
            created_at=now,
            last_accessed=now,
            importance=importance,
            decay_rate=0.01,  # Facts decay slowly
            metadata={"category": category}
        )
        
        self._facts[fact_id] = memory
        
        # Add to category
        if category not in self._categories:
            self._categories[category] = []
        self._categories[category].append(fact_id)
        
        logger.debug(f"Learned fact: {key} = {fact}")
        return fact_id
    
    def recall_fact(self, key: str) -> Optional[Any]:
        """Recall a fact by key"""
        for memory in self._facts.values():
            if memory.content.get("key") == key:
                memory.last_accessed = datetime.utcnow().isoformat()
                memory.access_count += 1
                return memory.content.get("value")
        return None
    
    def get_facts_by_category(self, category: str) -> List[Dict]:
        """Get all facts in a category"""
        fact_ids = self._categories.get(category, [])
        facts = []
        for fid in fact_ids:
            if fid in self._facts:
                facts.append(self._facts[fid].content)
        return facts
    
    def update_fact(self, key: str, new_value: Any) -> bool:
        """Update an existing fact"""
        for memory in self._facts.values():
            if memory.content.get("key") == key:
                memory.content["value"] = new_value
                memory.last_accessed = datetime.utcnow().isoformat()
                memory.access_count += 1
                return True
        return False


class WorkingMemory:
    """
    Short-term, active memory.
    Currently processing information.
    """
    
    def __init__(self, capacity: int = 7):  # Miller's Law: 7±2 items
        self._items: deque = deque(maxlen=capacity)
        self._focus: Optional[Any] = None
    
    def hold(self, item: Any) -> None:
        """Hold an item in working memory"""
        self._items.append({
            "content": item,
            "added_at": datetime.utcnow().isoformat()
        })
    
    def get_all(self) -> List[Any]:
        """Get all items in working memory"""
        return [item["content"] for item in self._items]
    
    def set_focus(self, item: Any) -> None:
        """Set the current focus of attention"""
        self._focus = item
    
    def get_focus(self) -> Optional[Any]:
        """Get the current focus"""
        return self._focus
    
    def clear(self) -> None:
        """Clear working memory"""
        self._items.clear()
        self._focus = None


class MemoryPalace:
    """
    The unified memory system.
    Coordinates all memory types.
    """
    
    def __init__(self):
        self.episodic = EpisodicMemory()
        self.semantic = SemanticMemory()
        self.working = WorkingMemory()
        
        logger.info("🏛️ Memory Palace initialized")
    
    # === Episodic Memory Shortcuts ===
    def remember_event(
        self,
        event_type: str,
        data: Dict[str, Any],
        importance: float = 0.5
    ) -> str:
        """Remember an event that happened"""
        content = {
            "type": event_type,
            "data": data,
            "timestamp": datetime.utcnow().isoformat()
        }
        return self.episodic.remember_episode(content, importance)
    
    def remember_conversation(
        self,
        user_message: str,
        benjy_response: str,
        session_id: str,
        importance: float = 0.6
    ) -> str:
        """Remember a conversation exchange"""
        return self.remember_event(
            "conversation",
            {
                "user": user_message,
                "benjy": benjy_response,
                "session_id": session_id
            },
            importance
        )
    
    def get_recent_context(self, n: int = 5) -> str:
        """Get recent context as a string"""
        episodes = self.episodic.recall_recent(n)
        lines = []
        for ep in episodes:
            if ep.get("type") == "conversation":
                lines.append(f"User: {ep['data']['user']}")
                lines.append(f"Benjy: {ep['data']['benjy']}")
        return "\n".join(lines)
    
    # === Semantic Memory Shortcuts ===
    def learn_about_user(self, user_id: str, key: str, value: Any) -> None:
        """Learn something about a user"""
        self.semantic.learn(
            f"user:{user_id}:{key}",
            value,
            category=f"user_{user_id}",
            importance=0.8
        )
    
    def recall_about_user(self, user_id: str, key: str) -> Optional[Any]:
        """Recall something about a user"""
        return self.semantic.recall_fact(f"user:{user_id}:{key}")
    
    def get_user_profile(self, user_id: str) -> Dict[str, Any]:
        """Get everything known about a user"""
        facts = self.semantic.get_facts_by_category(f"user_{user_id}")
        profile = {}
        for fact in facts:
            key = fact["key"].replace(f"user:{user_id}:", "")
            profile[key] = fact["value"]
        return profile
    
    # === Working Memory Shortcuts ===
    def hold_thought(self, thought: str) -> None:
        """Hold a thought in working memory"""
        self.working.hold(thought)
    
    def focus_on(self, task: str) -> None:
        """Set current focus"""
        self.working.set_focus(task)
    
    def get_current_thoughts(self) -> List[str]:
        """Get current thoughts"""
        return self.working.get_all()


# Singleton
_memory_palace: Optional[MemoryPalace] = None


def get_memory_palace() -> MemoryPalace:
    """Get the memory palace singleton"""
    global _memory_palace
    if _memory_palace is None:
        _memory_palace = MemoryPalace()
    return _memory_palace

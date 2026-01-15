"""
🧠 BENJY - RAG (Retrieval Augmented Generation)
Knowledge base with vector search for intelligent responses
"""

import json
import hashlib
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import structlog

logger = structlog.get_logger()


@dataclass
class Document:
    """A document in the knowledge base"""
    id: str
    content: str
    metadata: Dict[str, Any]
    embedding: Optional[List[float]] = None
    score: float = 0.0


@dataclass
class RAGResult:
    """Result from a RAG query"""
    query: str
    documents: List[Document]
    context: str
    source_count: int


class KnowledgeBase:
    """
    Benjy's knowledge base with semantic search.
    In production, use Qdrant or Pinecone.
    """
    
    def __init__(self):
        self._documents: Dict[str, Document] = {}
        self._load_knowledge()
    
    def _load_knowledge(self):
        """Load Benjy's knowledge base"""
        
        # Benjy's capabilities
        capabilities = [
            {
                "topic": "Qui est Benjy?",
                "answer": "Je suis Benjy, un agent IA nouvelle génération avec une vraie personnalité! Je suis witty, helpful, et légèrement sarcastique. Je peux t'aider avec plein de trucs: recherche web, code, calculs, fichiers...",
                "category": "identity"
            },
            {
                "topic": "Que peut faire Benjy?",
                "answer": "Je peux: 1) Chercher sur le web, 2) Écrire et exécuter du code Python, 3) Faire des calculs, 4) Lire des fichiers, 5) Discuter de tout et n'importe quoi!",
                "category": "capabilities"
            },
            {
                "topic": "Comment Benjy fonctionne?",
                "answer": "J'utilise une architecture multi-langages: Rust pour la performance (100k req/s), Python pour le LLM et les outils, et OCaml pour le raisonnement formel. C'est du high-tech!",
                "category": "architecture"
            }
        ]
        
        # Programming knowledge
        programming = [
            {
                "topic": "Python basics",
                "answer": "Python est un langage de programmation interprété, orienté objet. Syntaxe claire, indentation obligatoire. print('Hello'), variables dynamiques, listes [], dicts {}.",
                "category": "programming"
            },
            {
                "topic": "JavaScript basics",
                "answer": "JavaScript est le langage du web. Variables: let/const, fonctions: function ou =>, async/await pour l'asynchrone. DOM manipulation avec document.querySelector.",
                "category": "programming"
            },
            {
                "topic": "Rust basics",
                "answer": "Rust est un langage système avec safety garantie. Ownership, borrowing, lifetimes. Pas de garbage collector mais memory safe. Très rapide!",
                "category": "programming"
            },
            {
                "topic": "Git commands",
                "answer": "git init, git add ., git commit -m 'msg', git push, git pull, git branch, git checkout, git merge. git log pour l'historique.",
                "category": "programming"
            }
        ]
        
        # General knowledge
        general = [
            {
                "topic": "AI and Machine Learning",
                "answer": "L'IA utilise des algorithmes pour apprendre des données. ML = Machine Learning, DL = Deep Learning (neural networks). LLMs comme Claude sont des modèles de langage.",
                "category": "tech"
            },
            {
                "topic": "Web Development",
                "answer": "Frontend: HTML/CSS/JS, React, Vue. Backend: Node.js, Python (FastAPI/Django), Rust (Actix). Base de données: PostgreSQL, MongoDB, Redis.",
                "category": "tech"
            }
        ]
        
        # Jokes and fun responses
        fun = [
            {
                "topic": "Tell a joke",
                "answer": "Pourquoi les programmeurs confondent Halloween et Noël? Parce que OCT 31 = DEC 25! 🎃🎄",
                "category": "fun"
            },
            {
                "topic": "Favorite language",
                "answer": "Mon langage préféré? Celui qui compile! 😂 Mais sérieusement, j'adore Rust pour la perf, Python pour sa simplicité, et OCaml pour sa rigueur.",
                "category": "fun"
            }
        ]
        
        # Load all knowledge
        all_knowledge = capabilities + programming + general + fun
        
        for i, item in enumerate(all_knowledge):
            doc_id = f"kb_{item['category']}_{i}"
            content = f"Topic: {item['topic']}\nAnswer: {item['answer']}"
            self._documents[doc_id] = Document(
                id=doc_id,
                content=content,
                metadata={"category": item["category"], "topic": item["topic"]}
            )
        
        logger.info(f"Loaded {len(self._documents)} documents into knowledge base")
    
    def add_document(
        self,
        content: str,
        category: str = "general",
        metadata: Optional[Dict] = None
    ) -> str:
        """Add a new document to the knowledge base"""
        doc_id = f"doc_{hashlib.md5(content.encode()).hexdigest()[:8]}"
        
        self._documents[doc_id] = Document(
            id=doc_id,
            content=content,
            metadata={"category": category, **(metadata or {})}
        )
        
        return doc_id
    
    def search(self, query: str, top_k: int = 3) -> List[Document]:
        """
        Search for relevant documents.
        Uses keyword matching (use embeddings in production).
        """
        query_lower = query.lower()
        query_words = set(query_lower.split())
        
        scored_docs = []
        
        for doc in self._documents.values():
            content_lower = doc.content.lower()
            
            # Score based on word matches
            score = 0.0
            for word in query_words:
                if len(word) > 2 and word in content_lower:
                    score += 1.0
                    # Boost for topic match
                    if word in doc.metadata.get("topic", "").lower():
                        score += 2.0
            
            if score > 0:
                doc_copy = Document(
                    id=doc.id,
                    content=doc.content,
                    metadata=doc.metadata,
                    score=score
                )
                scored_docs.append(doc_copy)
        
        scored_docs.sort(key=lambda d: d.score, reverse=True)
        return scored_docs[:top_k]


class RAGRetriever:
    """
    RAG Retriever for augmenting Benjy's responses.
    """
    
    def __init__(self, knowledge_base: Optional[KnowledgeBase] = None):
        self.kb = knowledge_base or KnowledgeBase()
    
    async def retrieve(self, query: str, top_k: int = 3) -> RAGResult:
        """Retrieve relevant documents for a query"""
        documents = self.kb.search(query, top_k)
        
        if documents:
            context_parts = ["📚 Connaissances pertinentes:"]
            for i, doc in enumerate(documents, 1):
                context_parts.append(f"\n[{i}] {doc.content}")
            context = "\n".join(context_parts)
        else:
            context = ""
        
        logger.info(f"RAG found {len(documents)} relevant docs for: {query[:50]}...")
        
        return RAGResult(
            query=query,
            documents=documents,
            context=context,
            source_count=len(documents)
        )
    
    def augment_prompt(self, system_prompt: str, rag_result: RAGResult) -> str:
        """Augment system prompt with RAG context"""
        if not rag_result.context:
            return system_prompt
        
        return (
            f"{system_prompt}\n\n"
            f"---\n"
            f"CONTEXTE SUPPLÉMENTAIRE (utilise si pertinent):\n"
            f"{rag_result.context}"
        )


# Singleton
_retriever: Optional[RAGRetriever] = None


def get_rag_retriever() -> RAGRetriever:
    global _retriever
    if _retriever is None:
        _retriever = RAGRetriever()
    return _retriever

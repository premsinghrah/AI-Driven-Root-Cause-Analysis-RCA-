"""
Vector Store — ChromaDB-based similarity search for past incidents.
Falls back to simple text matching if ChromaDB is not available.
"""
import json
import os
import re
from typing import List

# Try to import ChromaDB; fall back to text-based matching
try:
    import chromadb
    from chromadb.config import Settings
    HAS_CHROMA = True
except ImportError:
    HAS_CHROMA = False
    print("[VectorStore] ChromaDB not available, using text-based similarity fallback")


class VectorStore:
    """Manages past incident storage and similarity search."""

    def __init__(self, persist_dir: str = None):
        self.incidents = []  # in-memory fallback
        self.collection = None

        if HAS_CHROMA and persist_dir:
            try:
                os.makedirs(persist_dir, exist_ok=True)
                self.client = chromadb.Client(Settings(
                    anonymized_telemetry=False,
                    is_persistent=True,
                    persist_directory=persist_dir,
                ))
                self.collection = self.client.get_or_create_collection(
                    name="incidents",
                    metadata={"hnsw:space": "cosine"}
                )
                print(f"[VectorStore] ChromaDB initialized at {persist_dir}")
            except Exception as e:
                print(f"[VectorStore] ChromaDB init failed: {e}, using fallback")
                self.collection = None

    def add_incident(self, incident_id: str, title: str, description: str, 
                     root_cause: str, fix_applied: str, severity: str = "SEV3", tags: str = ""):
        """Add an incident to the vector store."""
        text = f"{title} {description} {root_cause} {fix_applied} {tags}"
        
        incident_data = {
            "id": incident_id,
            "title": title,
            "description": description,
            "root_cause": root_cause,
            "fix_applied": fix_applied,
            "severity": severity,
            "tags": tags,
        }

        if self.collection is not None:
            try:
                self.collection.upsert(
                    ids=[incident_id],
                    documents=[text],
                    metadatas=[incident_data]
                )
                return
            except Exception as e:
                print(f"[VectorStore] ChromaDB upsert failed: {e}")

        # Fallback: in-memory
        self.incidents = [i for i in self.incidents if i["id"] != incident_id]
        incident_data["_text"] = text
        self.incidents.append(incident_data)

    def search_similar(self, query: str, top_k: int = 3) -> List[dict]:
        """Search for similar past incidents."""
        if not query or not query.strip():
            return []

        if self.collection is not None:
            try:
                results = self.collection.query(
                    query_texts=[query],
                    n_results=min(top_k, max(1, self.collection.count()))
                )
                
                incidents = []
                if results and results["metadatas"] and results["metadatas"][0]:
                    for i, meta in enumerate(results["metadatas"][0]):
                        distance = results["distances"][0][i] if results.get("distances") else 0.5
                        similarity = max(0, 1 - distance)
                        incidents.append({
                            "title": meta.get("title", ""),
                            "similarity_score": round(similarity, 3),
                            "root_cause": meta.get("root_cause", ""),
                            "fix_applied": meta.get("fix_applied", ""),
                            "severity": meta.get("severity", "SEV3"),
                        })
                return incidents
            except Exception as e:
                print(f"[VectorStore] ChromaDB query failed: {e}")

        # Fallback: simple text matching
        return self._text_search(query, top_k)

    def _text_search(self, query: str, top_k: int) -> List[dict]:
        """Simple keyword-based similarity search fallback."""
        if not self.incidents:
            return []

        query_words = set(re.findall(r'\w+', query.lower()))
        scored = []
        
        for incident in self.incidents:
            text = incident.get("_text", "").lower()
            text_words = set(re.findall(r'\w+', text))
            
            if not text_words:
                continue
            
            # Jaccard-like similarity
            intersection = len(query_words & text_words)
            union = len(query_words | text_words)
            score = intersection / union if union > 0 else 0
            
            scored.append((score, incident))

        scored.sort(key=lambda x: -x[0])
        
        results = []
        for score, incident in scored[:top_k]:
            if score > 0.05:  # minimum threshold
                results.append({
                    "title": incident.get("title", ""),
                    "similarity_score": round(score, 3),
                    "root_cause": incident.get("root_cause", ""),
                    "fix_applied": incident.get("fix_applied", ""),
                    "severity": incident.get("severity", "SEV3"),
                })
        
        return results

    def load_demo_incidents(self, incidents_data: list):
        """Load demo incidents from JSON data."""
        for inc in incidents_data:
            self.add_incident(
                incident_id=inc.get("id", ""),
                title=inc.get("title", ""),
                description=inc.get("description", ""),
                root_cause=inc.get("root_cause", ""),
                fix_applied=inc.get("fix_applied", ""),
                severity=inc.get("severity", "SEV3"),
                tags=inc.get("tags", ""),
            )
        print(f"[VectorStore] Loaded {len(incidents_data)} demo incidents")


# Global instance
_store: VectorStore = None


def get_vector_store() -> VectorStore:
    """Get or create the global vector store instance."""
    global _store
    if _store is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        persist_dir = os.path.join(base_dir, "data", "chroma_db")
        _store = VectorStore(persist_dir=persist_dir)
    return _store

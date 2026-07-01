# =============================================================================
# Setu — FAISS Index / Numpy Fallback Similarity Search
# =============================================================================

import logging
from typing import Dict, List, Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)


class FAISSIndex:
    """Vector similarity index with FAISS and numpy fallback.
    
    In lightweight mode or when FAISS isn't installed, uses numpy
    dot product for similarity search. Functionally identical for
    small-to-medium datasets (< 10K vectors).
    """
    
    def __init__(self, dimension: int, use_faiss: bool = True):
        self.dimension = dimension
        self._index = None
        self._ids: List[str] = []
        self._vectors: Optional[np.ndarray] = None
        self._use_faiss = use_faiss
        
        if use_faiss:
            try:
                import faiss
                self._index = faiss.IndexFlatIP(dimension)  # Inner product
                logger.info(f"FAISS index created (dim={dimension})")
            except ImportError:
                logger.info("FAISS not available, using numpy fallback")
                self._use_faiss = False
    
    def add(self, vectors: np.ndarray, ids: List[str]) -> None:
        """Add vectors to the index.
        
        Args:
            vectors: Normalized embedding vectors (N x dim)
            ids: List of string identifiers for each vector
        """
        if len(vectors) == 0:
            return
        
        vectors = vectors.astype(np.float32)
        
        if self._use_faiss and self._index is not None:
            self._index.add(vectors)
        
        # Always maintain numpy copy for fallback/ID lookup
        if self._vectors is None:
            self._vectors = vectors
        else:
            self._vectors = np.vstack([self._vectors, vectors])
        
        self._ids.extend(ids)
    
    def search(
        self, 
        query_vector: np.ndarray, 
        top_k: int = 10
    ) -> List[Tuple[str, float]]:
        """Search for most similar vectors.
        
        Args:
            query_vector: Query embedding (1 x dim or dim,)
            top_k: Number of results to return
            
        Returns:
            List of (id, similarity_score) tuples, sorted by score desc
        """
        if self._vectors is None or len(self._ids) == 0:
            return []
        
        query = query_vector.reshape(1, -1).astype(np.float32)
        top_k = min(top_k, len(self._ids))
        
        if self._use_faiss and self._index is not None:
            distances, indices = self._index.search(query, top_k)
            results = []
            for dist, idx in zip(distances[0], indices[0]):
                if idx >= 0 and idx < len(self._ids):
                    results.append((self._ids[idx], float(dist)))
            return results
        
        # Numpy fallback
        similarities = np.dot(self._vectors, query.T).flatten()
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        return [
            (self._ids[i], float(similarities[i]))
            for i in top_indices
            if i < len(self._ids)
        ]
    
    @property
    def size(self) -> int:
        """Number of vectors in the index."""
        return len(self._ids)

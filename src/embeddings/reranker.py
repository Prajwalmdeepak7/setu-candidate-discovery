# =============================================================================
# Setu — Optional Cross-Encoder Re-Ranker
# =============================================================================

import logging
from typing import List, Tuple

logger = logging.getLogger(__name__)


class CrossEncoderReranker:
    """Optional cross-encoder for precision re-ranking of top-K candidates.
    
    When enabled, takes the top-K candidates from bi-encoder retrieval
    and re-scores them with a cross-encoder for higher precision.
    Disabled by default for speed.
    """
    
    def __init__(
        self, 
        model_name: str = 'BAAI/bge-reranker-base', 
        enabled: bool = False
    ):
        self.model_name = model_name
        self.enabled = enabled
        self._model = None
        
        if enabled:
            self._try_load()
    
    def _try_load(self):
        """Attempt to load the cross-encoder model."""
        try:
            from sentence_transformers import CrossEncoder
            self._model = CrossEncoder(self.model_name)
            logger.info(f"Loaded cross-encoder: {self.model_name}")
        except (ImportError, Exception) as e:
            logger.warning(f"Cross-encoder not available: {e}")
            self.enabled = False
    
    def rerank(
        self, 
        query: str, 
        candidates: List[Tuple[str, float]], 
        top_k: int = 10
    ) -> List[Tuple[str, float]]:
        """Re-rank candidates using cross-encoder.
        
        Args:
            query: Query text (JD requirement)
            candidates: List of (candidate_text, initial_score) tuples
            top_k: Number of results to return after re-ranking
            
        Returns:
            Re-ranked list of (candidate_text, new_score) tuples
        """
        if not self.enabled or self._model is None or not candidates:
            return candidates[:top_k]
        
        try:
            # Create pairs for cross-encoder
            pairs = [(query, cand_text) for cand_text, _ in candidates]
            
            scores = self._model.predict(pairs)
            
            # Combine with candidates
            scored = list(zip([c[0] for c in candidates], scores))
            scored.sort(key=lambda x: x[1], reverse=True)
            
            return [(text, float(score)) for text, score in scored[:top_k]]
            
        except Exception as e:
            logger.error(f"Re-ranking failed: {e}")
            return candidates[:top_k]

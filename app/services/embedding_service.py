from typing import List

from threading import Lock


def _get_optimal_device() -> str:
    """Determine the optimal PyTorch device, falling back to CPU if CUDA CC is unsupported."""
    import torch

    if not torch.cuda.is_available():
        return "cpu"
    try:
        major, minor = torch.cuda.get_device_capability()
        # Modern PyTorch wheels require compute capability >= 7.5 (Turing/Ampere/Ada/Hopper)
        if major > 7 or (major == 7 and minor >= 5):
            return "cuda"
    except Exception:
        pass
    return "cpu"


class EmbeddingService:
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        self.model_name = model_name
        self._model = None
        self._lock = Lock()

    def embed_texts(self, texts: List[str]):
        # Returns np.ndarray [n, dim]
        with self._lock:
            if self._model is None:
                from sentence_transformers import SentenceTransformer
                self._model = SentenceTransformer(self.model_name, device=_get_optimal_device())
            return self._model.encode(texts, normalize_embeddings=True)


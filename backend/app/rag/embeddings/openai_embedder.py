import threading
from typing import List
from openai import OpenAI
from app.core.config import settings
import structlog

logger = structlog.get_logger(__name__)

_local_model = None
_local_model_lock = threading.Lock()
_EMBED_DIM = 1536
_GEMINI_BATCH_SIZE = 50


def _normalize_dim(vec: List[float]) -> List[float]:
    if len(vec) < _EMBED_DIM:
        vec = vec + [0.0] * (_EMBED_DIM - len(vec))
    return vec[:_EMBED_DIM]


class OpenAIEmbedder:
    def __init__(self):
        self.api_key = settings.OPENAI_API_KEY
        if self.api_key:
            self.client = OpenAI(api_key=self.api_key)
        else:
            self.client = None
        self.model = settings.DEFAULT_EMBEDDING_MODEL

        self.gemini_api_key = settings.GEMINI_API_KEY
        self.gemini_model = settings.GEMINI_EMBEDDING_MODEL
        if self.gemini_api_key:
            from google import genai
            self.gemini_client = genai.Client(api_key=self.gemini_api_key)
        else:
            self.gemini_client = None

    def _get_local_model(self):
        global _local_model
        if _local_model is None:
            with _local_model_lock:
                if _local_model is None:
                    from sentence_transformers import SentenceTransformer
                    logger.info("Initializing local SentenceTransformer model 'all-MiniLM-L6-v2' as RAG fallback...")
                    _local_model = SentenceTransformer("all-MiniLM-L6-v2")
                    logger.info("Local SentenceTransformer initialized successfully.")
        return _local_model

    def _embed_locally(self, texts: List[str]) -> List[List[float]]:
        model = self._get_local_model()
        embeddings = model.encode(texts)
        return [_normalize_dim(emb.tolist()) for emb in embeddings]

    def _embed_with_gemini(self, texts: List[str], task_type: str) -> List[List[float]]:
        from google.genai import types

        all_embeddings: List[List[float]] = []
        config = types.EmbedContentConfig(
            output_dimensionality=_EMBED_DIM,
            task_type=task_type,
        )
        for i in range(0, len(texts), _GEMINI_BATCH_SIZE):
            batch = texts[i : i + _GEMINI_BATCH_SIZE]
            response = self.gemini_client.models.embed_content(
                model=self.gemini_model,
                contents=batch,
                config=config,
            )
            all_embeddings.extend(_normalize_dim(list(e.values)) for e in response.embeddings)
        return all_embeddings

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        if self.client:
            try:
                response = self.client.embeddings.create(input=texts, model=self.model)
                return [data.embedding for data in response.data]
            except Exception as e:
                logger.warn("OpenAI embed_documents failed, trying fallback", error=str(e))
        if self.gemini_client:
            try:
                return self._embed_with_gemini(texts, task_type="RETRIEVAL_DOCUMENT")
            except Exception as e:
                logger.warn("Gemini embed_documents failed, falling back to local SentenceTransformers", error=str(e))
        return self._embed_locally(texts)

    def embed_query(self, text: str) -> List[float]:
        if self.client:
            try:
                response = self.client.embeddings.create(input=[text], model=self.model)
                return response.data[0].embedding
            except Exception as e:
                logger.warn("OpenAI embed_query failed, trying fallback", error=str(e))
        if self.gemini_client:
            try:
                return self._embed_with_gemini([text], task_type="RETRIEVAL_QUERY")[0]
            except Exception as e:
                logger.warn("Gemini embed_query failed, falling back to local SentenceTransformers", error=str(e))
        return self._embed_locally([text])[0]

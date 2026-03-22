import torch
from sentence_transformers import SentenceTransformer


class BGEEmbeddings:
    def __init__(self, model_name="BAAI/bge-large-en-v1.5", device="auto", normalize=True):
        if device == "auto":
            if torch.cuda.is_available():
                device = "cuda"
            elif torch.backends.mps.is_available():
                device = "mps"
            else:
                device = "cpu"
        self.model = SentenceTransformer(model_name, device=device)
        self.normalize = normalize

    def embed_documents(self, texts, batch_size=32):
        return self.model.encode(
            texts, batch_size=batch_size,
            normalize_embeddings=self.normalize,
            show_progress_bar=False,
        ).tolist()

    def embed_query(self, text):
        return self.model.encode(
            text, normalize_embeddings=self.normalize,
        ).tolist()

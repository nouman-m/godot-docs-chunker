import os
import shutil
import chromadb
from ..parser.crossref_remover import clean_file


class ChromaDBStore:
    def __init__(self, path, collection_name, embedding_fn):
        self.path = path
        self.collection_name = collection_name
        self.embedding_fn = embedding_fn
        self.client = chromadb.PersistentClient(path=path)
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def add_chunks(self, chunks, batch_size=100):
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i + batch_size]
            texts = [c.text for c in batch]
            embeddings = self.embedding_fn(texts)
            ids = [f"{self.collection_name}_{i + j}" for j in range(len(batch))]
            metadatas = []
            for c in batch:
                # ChromaDB only supports str, int, float, bool metadata values
                meta = {}
                for k, v in c.metadata.items():
                    if isinstance(v, (str, int, float, bool)):
                        meta[k] = v
                    else:
                        meta[k] = str(v)
                metadatas.append(meta)
            self.collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=texts,
                metadatas=metadatas,
            )
            print("Chunk {} done out of {}".format(i, len(chunks)))

    def query(self, query_embedding, n_results=5):
        """Query and return full file contents for matched chunks.

        Returns list of dicts with: file_path, full_content, chunk_text, metadata, distance
        """
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            include=["documents", "metadatas", "distances"],
        )

        seen_files = set()
        output = []

        if not results['ids'][0]:
            return output

        for doc, meta, dist in zip(
            results['documents'][0],
            results['metadatas'][0],
            results['distances'][0],
        ):
            file_path = meta.get('file_path') or meta.get('source_file', '')

            if file_path in seen_files:
                continue
            seen_files.add(file_path)

            # Read and clean the full source file
            full_content = ''
            if file_path and os.path.exists(file_path):
                try:
                    full_content = clean_file(file_path)
                except Exception:
                    full_content = doc  # fallback to chunk text

            output.append({
                'file_path': file_path,
                'full_content': full_content,
                'chunk_text': doc,
                'metadata': meta,
                'distance': dist,
            })

        return output

    def reset(self):
        self.client.delete_collection(self.collection_name)
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def count(self):
        return self.collection.count()

    @staticmethod
    def delete_all_data(path):
        """Delete the entire ChromaDB directory."""
        if os.path.exists(path):
            shutil.rmtree(path)

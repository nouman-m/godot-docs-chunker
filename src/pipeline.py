import os
import glob
from tqdm import tqdm

from .config import load_config
from .embeddings.bge_embeddings import BGEEmbeddings
from .storage.chromadb_store import ChromaDBStore
from .chunkers.class_chunker import chunk_class_file
from .chunkers.prose_chunker import chunk_prose_file


class Pipeline:
    def __init__(self, config_path=None):
        self.config = load_config(config_path)
        self.embeddings = None
        self._class_store = None
        self._prose_store = None

    def _init_embeddings(self):
        if self.embeddings is None:
            cfg = self.config['embedding']
            self.embeddings = BGEEmbeddings(
                model_name=cfg['model_name'],
                device=cfg.get('device', 'auto'),
                normalize=cfg.get('normalize', True),
            )

    def _get_store(self, collection_name):
        self._init_embeddings()
        return ChromaDBStore(
            path=self.config['paths']['chromadb'],
            collection_name=collection_name,
            embedding_fn=self.embeddings.embed_documents,
        )

    @property
    def class_store(self):
        if self._class_store is None:
            self._class_store = self._get_store(self.config['chromadb']['class_collection'])
        return self._class_store

    @property
    def prose_store(self):
        if self._prose_store is None:
            self._prose_store = self._get_store(self.config['chromadb']['prose_collection'])
        return self._prose_store

    def _find_class_files(self):
        path = self.config['paths']['class_docs']
        files = glob.glob(os.path.join(path, '*.rst.txt'))
        files += glob.glob(os.path.join(path, '*.rst'))
        return sorted(set(files))

    def _find_prose_files(self):
        path = self.config['paths']['prose_docs']
        files = []
        for ext in ('*.rst.txt', '*.rst'):
            files += glob.glob(os.path.join(path, '**', ext), recursive=True)
        return sorted(set(files))

    def process_classes(self):
        files = self._find_class_files()
        chunker_cfg = self.config['chunker']
        max_tokens = chunker_cfg.get('max_chunk_tokens', 512)
        overlap = chunker_cfg.get('overlap_tokens', 50)

        all_chunks = []
        print_i = 0
        for filepath in tqdm(files, desc="Chunking class docs"):
            print_i += 1
            try:
                chunks = chunk_class_file(filepath, max_tokens, overlap)
                all_chunks.extend(chunks)

                if print_i % 100 == 0:
                    print()
                    print("=============> Chunk start")
                    for chunk in chunks:
                        print(chunk.text)
                    print("Chunk end <=============")
                    print()
            except Exception as e:
                print(f"Error processing {filepath}: {e}")

        if all_chunks:
            print(f"Storing {len(all_chunks)} class chunks...")
            self.class_store.add_chunks(all_chunks)
        return len(all_chunks)

    def process_prose(self):
        files = self._find_prose_files()
        base_path = self.config['paths']['prose_docs']
        chunker_cfg = self.config['chunker']
        max_tokens = chunker_cfg.get('max_chunk_tokens', 512)
        overlap = chunker_cfg.get('overlap_tokens', 50)

        all_chunks = []
        for filepath in tqdm(files, desc="Chunking prose docs"):
            try:
                chunks = chunk_prose_file(filepath, base_path, max_tokens, overlap)
                all_chunks.extend(chunks)
            except Exception as e:
                print(f"Error processing {filepath}: {e}")

        if all_chunks:
            print(f"Storing {len(all_chunks)} prose chunks...")
            self.prose_store.add_chunks(all_chunks)
        return len(all_chunks)

    def run(self, classes_only=False, prose_only=False):
        # Clear existing data
        chromadb_path = self.config['paths']['chromadb']
        print(f"Clearing existing ChromaDB data at {chromadb_path}...")
        ChromaDBStore.delete_all_data(chromadb_path)

        self._init_embeddings()

        class_count = 0
        prose_count = 0

        if not prose_only:
            class_count = self.process_classes()
        if not classes_only:
            prose_count = self.process_prose()

        print(f"\nDone! Class chunks: {class_count}, Prose chunks: {prose_count}")
        return class_count, prose_count

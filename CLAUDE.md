# Godot Docs Chunker

A Python pipeline to chunk Godot Engine documentation (RST files) into semantically meaningful pieces for a RAG system, using ChromaDB as the vector store and BGE embeddings.

## Project Overview

- **Goal**: Parse ~1,066 class docs and ~494 prose docs into searchable chunks stored in ChromaDB
- **Input**: RST files (`.rst.txt`) in `data/raw/source_code/` and `data/raw/docs/`
- **Output**: Embedded chunks in ChromaDB at `data/chromadb/`
- **Embedding Model**: BAAI/bge-large-en-v1.5 via sentence-transformers
- **Language**: Python 3.9+

## Architecture

```
src/
├── config.py              # YAML config loader
├── pipeline.py            # Main orchestrator
├── cli.py                 # Click CLI (run, search, stats, reset)
├── parser/
│   ├── rst_parser.py      # RST section/member extraction
│   └── crossref_remover.py # Strip RST markup to plain text
├── chunkers/
│   ├── base.py            # BaseChunker ABC + Chunk dataclass
│   ├── class_chunker.py   # Member-level chunking for class docs
│   └── prose_chunker.py   # Heading-based chunking for tutorials
├── embeddings/
│   └── bge_embeddings.py  # BGE embedding wrapper
└── storage/
    └── chromadb_store.py  # ChromaDB read/write layer
```

## Key Design Decisions

- **Class doc parsing**: Use `.. rst-class:: classref-*` markers (not RST headings) to delimit sections — these are machine-generated and consistent
- **Chunk format**: Every chunk starts with a heading line (e.g., `Method: add_child`, `Description`, section title)
- **Chunk splitting**: Chunks exceeding BGE's 512 token limit are split with overlap. Split chunks get the file's heading hierarchy prepended as context so each piece knows where it came from
- **Code examples**: Kept inline with their parent member/section chunk, not split into separate chunks
- **Prose chunking**: H3 sub-sections stay merged into their parent H2 section (H2-level chunking only)
- **GDScript only**: Skip C# and C++ code blocks; only extract GDScript examples
- **Metadata**: Each chunk carries structured metadata (class_name/source_file, member_type, etc.)
- **Retrieval**: Chunks are for matching only — when a chunk matches, the **entire source file** (cleaned) is returned as context, not just the chunk. Deduplicates if multiple chunks from the same file match.
- **Fresh ingestion**: Pipeline clears all existing ChromaDB data before each ingestion run

## Commands

```bash
# Run full pipeline
python3 -m src.cli run

# Selective
python3 -m src.cli run --classes-only
python3 -m src.cli run --prose-only

# Search
python3 -m src.cli search "query" -n 5

# Stats / Reset
python3 -m src.cli stats
python3 -m src.cli reset
```

## Data Directory

- `data/raw/source_code/` — Class API docs (1,066 RST files, auto-generated from Godot XML)
- `data/raw/docs/` — Prose docs (494 files across about/, engine_details/, getting_started/, tutorials/)
- `data/chromadb/` — ChromaDB persistent storage (gitignored)

## Dependencies

chromadb, sentence-transformers, pyyaml, click, tqdm

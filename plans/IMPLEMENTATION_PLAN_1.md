# Godot Documentation Chunker - Implementation Plan

A pipeline to chunk Godot Engine documentation for use in a RAG (Retrieval-Augmented Generation) system, with ChromaDB as the vector store and BGE embeddings.

---

## Requirements

- **Vector Store**: ChromaDB
- **Embedding Model**: BAAI/bge-large-en-v1.5
- **Language**: Python 3.9+
- **Input Format**: RST files (`.rst.txt` and `.rst`)

---

## Project Structure

```
godot-docs-chunker/
├── src/
│   ├── __init__.py
│   ├── config.py              # Configuration management
│   ├── pipeline.py             # Main orchestrator
│   ├── cli.py                 # CLI interface
│   ├── parser/
│   │   ├── __init__.py
│   │   ├── rst_parser.py      # RST parsing utilities
│   │   └── crossref_remover.py # Clean RST cross-references
│   ├── chunkers/
│   │   ├── __init__.py
│   │   ├── base.py            # Base chunker interface
│   │   ├── prose_chunker.py   # Prose/tutorial chunking
│   │   └── class_chunker.py   # Class API documentation chunking
│   ├── embeddings/
│   │   ├── __init__.py
│   │   └── bge_embeddings.py  # BGE embedding integration
│   └── storage/
│       ├── __init__.py
│       └── chromadb_store.py  # ChromaDB storage layer
├── config.yaml                 # Configuration file
├── requirements.txt
└── plans/
    └── IMPLEMENTATION_PLAN.md
```

---

## Data Sources

### 1. Class Documentation (`data/raw/source_code/`)
- 1,066 files (mostly `.rst.txt`, two are `.rst`: `class_@gdscript.rst`, `class_@globalscope.rst`)
- Generated from Godot engine XML sources
- Format: Class name, inheritance, properties, methods, constructors, operators, signals, etc.
- Example: `class_node2d.rst.txt`

### 2. Prose Documentation (`data/raw/docs/`)
- Tutorial and guide RST files
- Organized in categories: `about/`, `getting_started/`, `tutorials/`, `engine_details/`
- Hundreds of files with hierarchical structure

---

## Chunking Strategy

### Class Documentation (Member-Level)

**Parsing approach:** Use `.. rst-class:: classref-*` markers to delimit sections. These are machine-generated and consistent across all class docs.

Key markers:
- `classref-introduction-group` — Description (chunk this), Tutorials (drop this)
- `classref-descriptions-group` — Property/Method/Constructor/Operator Descriptions (chunk from here, not summary tables)
- `classref-property` / `classref-method` — individual member start markers
- `classref-property-setget` — setter/getter lines (strip these from property chunks)
- `classref-item-separator` — separator between members
- `classref-section-separator` — separator between major sections

Each class generates multiple chunks:

| Chunk Type | Heading | Content |
|------------|---------|---------|
| Class Description | `Description` | Overview, inheritance info |
| Property | `Property: name` | Type, description (setter/getter lines stripped) |
| Method | `Method: name` | Signature, parameters, description (with inline GDScript examples) |
| Constructor | `Constructor: name` | Signature, parameters, description |
| Operator | `Operator: name` | Signature, description |
| Signal | `Signal: name` | Parameters, description |
| Enumeration | `Enumeration: name` | Values and descriptions |

**Heading is the first line of every chunk.**

**Code examples are kept inline** with their parent member chunk, not split into separate chunks.

**Tutorials section is dropped** — just cross-reference links, not useful as chunk content.

### Prose Documentation (Semantic by H2 Headings)

Split by H2 headings only. H3 sub-sections stay merged into their parent H2 section.

| Chunk Type | Heading Level | Content |
|------------|---------------|---------|
| Section | H2 | Section title + all content including H3 sub-sections and inline GDScript code blocks |

### Oversized Chunk Splitting

Chunks exceeding BGE's 512 token limit are split with overlap to avoid losing context at boundaries.

- **Token estimation**: Word-count approximation (~1.3 tokens per word) — no model dependency during chunking
- **Overlap**: Configurable (default 50 tokens worth of trailing text from previous chunk)
- **Heading context**: Each split sub-chunk is prepended with the file's heading hierarchy (e.g., `Node2D > Method: add_child (part 2/3)`)
- **Metadata**: Split chunks get `chunk_part` and `chunk_total` fields added to their metadata

### Retrieval Strategy

Chunks are used for **matching only** — when a chunk matches a query, the **entire source file** is returned as context (not just the chunk). This ensures the LLM gets full surrounding context.

- Each chunk's metadata contains `file_path` pointing to the source RST file
- At query time: search chunks → get matching file paths → read and return cleaned full file content
- The `crossref_remover` produces clean plain-text versions of files for retrieval
- Deduplicate: if multiple chunks from the same file match, return the file only once

---

## Implementation Steps

### Phase 1: Core Infrastructure

- [ ] **1.1** Create project structure and `__init__.py` files
- [ ] **1.2** Create `requirements.txt` with dependencies
  - chromadb
  - sentence-transformers
  - pyyaml
  - click
  - tqdm
- [ ] **1.3** Create `config.yaml` for configuration management
- [ ] **1.4** Implement `config.py` - load and parse YAML config

### Phase 2: RST Parsing

- [ ] **2.1** Implement `crossref_remover.py`
  - Remove `:ref:`Class<link>`` cross-references
  - Remove `:abbr:` abbreviations
  - Remove `|substitution|` patterns (e.g., `|void|`, `|const|`, `|virtual|`)
  - Remove directives (`.. note::`, `.. tip::`, etc.)
  - Remove RST formatting, keep plain text

- [ ] **2.2** Implement `rst_parser.py`
  - Parse class documents using `.. rst-class:: classref-*` markers
  - Extract class name, inheritance, members
  - Parse prose documents (headings, sections)
  - Extract member types: properties, methods, constructors, operators, signals, enums
  - Extract GDScript code blocks (skip C#, C++)

### Phase 3: Chunking

- [ ] **3.1** Implement `base.py` - BaseChunker abstract class
  - `chunk_file(path)` method
  - `chunk_content(content, source)` method
  - Chunk dataclass with text and metadata
  - Chunk splitting logic: split oversized chunks (>512 tokens) with overlap
  - Token estimation via word-count approximation (~1.3 tokens/word)
  - Prepend heading hierarchy as context to each split sub-chunk
  - Add `chunk_part` and `chunk_total` to metadata for split chunks

- [ ] **3.2** Implement `class_chunker.py`
  - Parse sections using `.. rst-class:: classref-*` markers
  - Member-level extraction
  - Prepend heading as first line of chunk
  - Include: description, properties, methods, constructors, operators, signals, enums
  - Drop Tutorials section (just cross-reference links)
  - Keep GDScript code examples inline with their parent member chunk
  - Strip setter/getter lines (`classref-property-setget`) from property chunks
  - Skip C# and C++ code blocks
  - Handle both `.rst.txt` and `.rst` file extensions
  - Store metadata: class_name, member_type, member_name, file_path

- [ ] **3.3** Implement `prose_chunker.py`
  - Semantic chunking by H2 headings only (H3 sub-sections stay merged into parent H2)
  - Prepend heading as first line of chunk
  - Keep GDScript code blocks inline with their parent section
  - Skip C# code blocks
  - Store metadata: source_file, category, heading, heading_level

### Phase 4: Embeddings & Storage

- [ ] **4.1** Implement `bge_embeddings.py`
  - Use sentence-transformers with BAAI/bge-large-en-v1.5
  - Auto-detect device (CPU/MPS/GPU)
  - `embed_documents(texts)` batch embedding
  - `embed_query(text)` single query embedding
  - Normalize embeddings

- [ ] **4.2** Implement `chromadb_store.py`
  - Two collections: `class_docs`, `prose_docs`
  - `add_chunks(chunks)` - batch insert
  - `query(query_text, n_results)` - semantic search that returns full file content:
    - Search chunks by embedding similarity
    - Extract `file_path` from matched chunk metadata
    - Deduplicate file paths (multiple chunks from same file → return file once)
    - Read and return cleaned full file content via `crossref_remover`
  - `reset()` - clear all collections and delete ChromaDB data
  - Handle metadata serialization for ChromaDB

### Phase 5: Pipeline & CLI

- [ ] **5.1** Implement `pipeline.py`
  - Load config, initialize embeddings and storage
  - **Clear all existing ChromaDB data before ingestion**
  - Process class docs: chunk → embed → store
  - Process prose docs: chunk → embed → store
  - Progress tracking with tqdm
  - Error handling per file

- [ ] **5.2** Implement `cli.py`
  - `run` - execute full pipeline
  - `run --classes-only` - class docs only
  - `run --prose-only` - prose docs only
  - `search <query>` - semantic search
  - `stats` - show collection stats
  - `reset` - clear collections

### Phase 6: Testing & Optimization

- [ ] **6.1** Test chunker on sample files
  - Node2D, Node, Vector2, Button classes
  - Prose docs: introduction, tutorials

- [ ] **6.2** Test full pipeline end-to-end
  - Process all 1,063 class files
  - Process prose documentation
  - Verify chunks in ChromaDB

- [ ] **6.3** Optimize performance
  - Adjust batch sizes
  - Parallel processing (optional)
  - Memory usage optimization

---

## Configuration Schema

```yaml
paths:
  prose_docs: "data/raw/docs"
  class_docs: "data/raw/source_code"
  chromadb: "data/chromadb"

embedding:
  model_name: "BAAI/bge-large-en-v1.5"
  device: "auto"  # auto, cpu, mps, cuda
  normalize: true

chunker:
  max_chunk_tokens: 512
  overlap_tokens: 50
  prose:
    heading_level: 2           # chunk at H2 only, H3 stays merged
    code_examples: "inline"    # keep code inline with parent section
  class:
    parsing_method: "classref_markers"  # use .. rst-class:: classref-* markers
    extract_members: true
    code_examples: "inline"    # keep code inline with parent member

chromadb:
  prose_collection: "prose_docs"
  class_collection: "class_docs"
```

---

## Metadata Schema

### Class Chunk
```json
{
  "class_name": "Node2D",
  "member_type": "method",
  "member_name": "add_child",
  "file_path": "class_node2d.rst.txt"
}
```

### Prose Chunk
```json
{
  "source_file": "tutorials/2d/introduction_to_2d.rst.txt",
  "category": "tutorials",
  "heading": "Introduction to 2D",
  "heading_level": 2
}
```

### Split Chunk (additional fields)
```json
{
  "class_name": "Node",
  "member_type": "description",
  "member_name": "Description",
  "file_path": "class_node.rst.txt",
  "chunk_part": 2,
  "chunk_total": 3
}
```

---

## Chunk Format Examples

### Class Chunk (with inline code example)
```
Method: add_child

Return type: void
Adds a child node to this node. The child node must be of type Node or a subclass.

func _ready():
    var button = Button.new()
    add_child(button)
```

### Prose Chunk (H2 with merged H3 sub-sections)
```
Introduction to 2D

Godot's 2D game development tools include a dedicated 2D rendering engine...

Coordinate system
Godot uses a Y-down coordinate system...
```

### Oversized Chunk (split with heading context)
```
Node2D > Method: add_child (part 2/3)

...continuation of description with overlap from previous chunk...
```

---

## CLI Usage

```bash
# Full pipeline
python3 -m src.cli run

# Selective processing
python3 -m src.cli run --classes-only
python3 -m src.cli run --prose-only

# Query
python3 -m src.cli search "How to add a child node" -n 5

# Stats
python3 -m src.cli stats

# Reset
python3 -m src.cli reset
```

---

## Python API

```python
from src.chunkers import ClassChunker
from src.storage import ChromaDBStore
from src.pipeline import Pipeline

# Chunk a single file
chunker = ClassChunker()
chunks = chunker.chunk_file("data/raw/source_code/class_node2d.rst.txt")

# Store and query
store = ChromaDBStore("data/chromadb", collection_name="class_docs")
store.add_chunks(chunks)
results = store.query("add child node", n_results=5)

# Full pipeline
pipeline = Pipeline()
pipeline.run()
```

---

## Estimated Output

| Source | Files | Estimated Chunks |
|--------|-------|------------------|
| Class Docs | 1,063 | ~30,000 |
| Prose Docs | ~500 | ~3,000-5,000 |
| **Total** | ~1,500 | ~35,000 |

---

## Dependencies

```
chromadb>=0.5.0
sentence-transformers>=3.0.0
pyyaml>=6.0
click>=8.1.0
tqdm>=4.66.0
```

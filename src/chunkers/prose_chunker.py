import os
from ..parser.rst_parser import parse_prose_sections
from ..parser.crossref_remover import clean_rst, remove_csharp_blocks
from .base import Chunk, split_oversized_chunks


def _get_category(filepath, base_path):
    """Extract category from file path relative to docs root."""
    rel = os.path.relpath(filepath, base_path)
    parts = rel.split(os.sep)
    return parts[0] if parts else 'unknown'


def chunk_prose_file(filepath, base_path=None, max_tokens=512, overlap_tokens=50):
    """Chunk a prose documentation RST file into H2-level sections."""
    with open(filepath) as f:
        raw_content = f.read()

    # Remove C# code blocks before parsing
    content = remove_csharp_blocks(raw_content)

    sections = parse_prose_sections(content)
    if not sections:
        return []

    chunks = []
    category = _get_category(filepath, base_path) if base_path else 'unknown'

    for section in sections:
        heading = section['heading']
        cleaned = clean_rst(section['content'])
        if not cleaned.strip():
            continue

        chunk_text = f"{heading}\n\n{cleaned}"

        chunks.append(Chunk(
            text=chunk_text,
            metadata={
                'source_file': filepath,
                'category': category,
                'heading': heading,
                'heading_level': section['heading_level'],
            }
        ))

    return split_oversized_chunks(chunks, max_tokens, overlap_tokens)

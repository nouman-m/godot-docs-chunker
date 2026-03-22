from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional


@dataclass
class Chunk:
    text: str
    metadata: Dict[str, Any]


TOKENS_PER_WORD = 1.3


def estimate_tokens(text):
    return int(len(text.split()) * TOKENS_PER_WORD)


def split_oversized_chunks(chunks, max_tokens=512, overlap_tokens=50):
    """Split chunks exceeding max_tokens with overlap and heading context."""
    result = []
    overlap_words = int(overlap_tokens / TOKENS_PER_WORD)
    max_words = int(max_tokens / TOKENS_PER_WORD)

    for chunk in chunks:
        if estimate_tokens(chunk.text) <= max_tokens:
            result.append(chunk)
            continue

        # Build heading context from first line
        lines = chunk.text.split('\n')
        heading_line = lines[0] if lines else ''
        # If the chunk comes from a class, build hierarchy
        class_name = chunk.metadata.get('class_name', '')
        if class_name and heading_line:
            heading_context = f"{class_name} > {heading_line}"
        elif heading_line:
            heading_context = heading_line
        else:
            heading_context = ''

        lines = chunk.text.split('\n')
        parts = []
        current_part = []
        current_tokens = 0
        overlap_lines = []

        for line in lines:
            line_tokens = estimate_tokens(line) if line.strip() else 0
            if current_tokens + line_tokens > max_tokens and current_part:
                parts.append('\n'.join(current_part))
                # Build overlap from the tail of the current part
                overlap_lines = []
                overlap_count = 0
                for ol in reversed(current_part):
                    ol_tokens = estimate_tokens(ol) if ol.strip() else 0
                    if overlap_count + ol_tokens > overlap_tokens:
                        break
                    overlap_lines.insert(0, ol)
                    overlap_count += ol_tokens
                current_part = list(overlap_lines)
                current_tokens = overlap_count
            current_part.append(line)
            current_tokens += line_tokens

        if current_part:
            parts.append('\n'.join(current_part))

        total_parts = len(parts)
        for i, part_text in enumerate(parts):
            if i > 0:
                # Prepend heading context for continuation chunks
                part_text = f"{heading_context} (part {i + 1}/{total_parts})\n\n{part_text}"

            meta = dict(chunk.metadata)
            if total_parts > 1:
                meta['chunk_part'] = i + 1
                meta['chunk_total'] = total_parts

            result.append(Chunk(text=part_text, metadata=meta))

    return result

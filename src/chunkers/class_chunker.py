import re
from ..parser.rst_parser import parse_class_name, parse_class_sections
from ..parser.crossref_remover import clean_rst, remove_csharp_blocks
from .base import Chunk, split_oversized_chunks


def _determine_member_type(marker_type, heading):
    """Map marker type and heading to a member_type string."""
    if marker_type == 'introduction-group':
        if heading and 'description' in heading.lower():
            return 'description'
        return None  # Skip tutorials, etc.
    if marker_type == 'property':
        return 'property'
    if marker_type == 'method':
        return 'method'
    if marker_type == 'constructor':
        return 'constructor'
    if marker_type == 'operator':
        return 'operator'
    if marker_type == 'signal':
        return 'signal'
    if marker_type in ('descriptions-group', 'enumeration-values'):
        if heading:
            h = heading.lower()
            if 'enum' in h or 'constant' in h:
                return 'enumeration'
            if 'signal' in h:
                return 'signal'
        return None
    return None


def _extract_member_name(content, marker_type):
    """Extract the member name from the first meaningful line of content."""
    for line in content.split('\n'):
        line = line.strip()
        if not line:
            continue
        # Lines like: Vector2 **position** = ``Vector2(0, 0)`` ...
        # or: void **add_child**\(\ node\: Node\ ) ...
        match = re.search(r'\*\*(\w+)\*\*', line)
        if match:
            return match.group(1)
        # Fallback: first word
        if line and not line.startswith('..') and not line.startswith('-'):
            return line.split()[0].strip('*')
    return 'unknown'


def chunk_class_file(filepath, max_tokens=512, overlap_tokens=50):
    """Chunk a class documentation RST file into member-level chunks."""
    with open(filepath) as f:
        raw_content = f.read()

    class_name = parse_class_name(raw_content)
    if not class_name:
        return []

    sections = parse_class_sections(raw_content)
    chunks = []

    for section in sections:
        marker_type = section['marker_type']
        heading = section['heading']
        content = section['content']

        member_type = _determine_member_type(marker_type, heading)
        if member_type is None:
            continue

        # Remove C# code blocks, then clean RST markup
        cleaned = clean_rst(remove_csharp_blocks(content))
        if not cleaned.strip():
            continue

        # Determine member name and chunk heading
        if member_type == 'description':
            member_name = 'Description'
            chunk_heading = 'Description'
        elif member_type in ('property', 'method', 'constructor', 'operator', 'signal'):
            member_name = _extract_member_name(content, marker_type)
            chunk_heading = f"{member_type.capitalize()}: {member_name}"
        elif member_type == 'enumeration':
            member_name = heading or 'Enumeration'
            chunk_heading = f"Enumeration: {member_name}"
        else:
            member_name = heading or 'unknown'
            chunk_heading = heading or member_type

        chunk_text = f"Class: {class_name}\n{chunk_heading}\n\n{cleaned}"

        chunks.append(Chunk(
            text=chunk_text,
            metadata={
                'class_name': class_name,
                'member_type': member_type,
                'member_name': member_name,
                'file_path': filepath,
            }
        ))

    return split_oversized_chunks(chunks, max_tokens, overlap_tokens)

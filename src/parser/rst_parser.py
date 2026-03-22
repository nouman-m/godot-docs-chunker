import re


def parse_class_name(content):
    """Extract class name from the RST title."""
    match = re.search(r'^([A-Za-z@_][A-Za-z0-9_]*)\s*\n={3,}', content, re.MULTILINE)
    return match.group(1) if match else None


def parse_class_sections(content):
    """Parse class doc into sections using classref markers.

    Returns list of dicts with keys: marker_type, heading, content
    """
    lines = content.split('\n')
    sections = []
    current_marker = None
    current_lines = []
    current_heading = None

    i = 0
    while i < len(lines):
        line = lines[i]
        marker_match = re.match(r'\.\.\s+rst-class::\s+classref-(\S+)', line)

        if marker_match:
            marker_type = marker_match.group(1)

            if marker_type == 'property-setget':
                # Skip setget lines, then resume collecting for the property.
                # Setget lines are "- void set_xxx(...)" / "- Type get_xxx(...)"
                i += 1
                while i < len(lines):
                    sline = lines[i].strip()
                    if sline.startswith('- ') or sline == '':
                        i += 1
                        continue
                    # Check if next line is another marker
                    if re.match(r'\.\.\s+rst-class::', lines[i]):
                        break
                    break
                # current_marker stays as 'property', continue collecting
                continue

            # Save previous section if it was a content-bearing marker
            if current_marker and current_marker != '_skip_setget' and current_lines:
                sections.append({
                    'marker_type': current_marker,
                    'heading': current_heading,
                    'content': '\n'.join(current_lines).strip(),
                })

            # Reset for markers we care about
            if marker_type in ('introduction-group', 'property', 'method',
                               'constructor', 'operator', 'signal',
                               'descriptions-group', 'enumeration-values'):
                current_marker = marker_type
                current_lines = []
                current_heading = None
            elif marker_type in ('item-separator', 'section-separator', 'reftable-group'):
                current_marker = None
                current_lines = []
                current_heading = None
            else:
                current_marker = marker_type
                current_lines = []
                current_heading = None
        elif current_marker:
            # Detect heading (line followed by --- or === underline)
            if (current_heading is None and i + 1 < len(lines) and
                    line.strip() and re.match(r'^[-=~]{3,}\s*$', lines[i + 1])):
                current_heading = line.strip()
                i += 2  # skip the underline
                continue
            current_lines.append(line)
        i += 1

    # Final section
    if current_marker and current_lines:
        sections.append({
            'marker_type': current_marker,
            'heading': current_heading,
            'content': '\n'.join(current_lines).strip(),
        })

    return sections


def parse_prose_sections(content):
    """Parse prose doc into H2-level sections.

    Returns list of dicts with keys: heading, content, heading_level
    """
    lines = content.split('\n')
    sections = []
    current_heading = None
    current_level = None
    current_lines = []

    # RST heading underline characters by convention (= is H1, - is H2, ~ is H3, etc.)
    # But RST determines level by order of appearance. We track the first two.
    heading_chars_seen = []

    i = 0
    while i < len(lines):
        line = lines[i]

        # Check if this line is a heading (next line is underline, or previous line is overline)
        if i + 1 < len(lines) and line.strip():
            next_line = lines[i + 1]
            underline_match = re.match(r'^([=\-~^`"\'])\1{2,}\s*$', next_line)
            if underline_match and len(next_line.strip()) >= len(line.strip()):
                char = underline_match.group(1)
                if char not in heading_chars_seen:
                    heading_chars_seen.append(char)
                level = heading_chars_seen.index(char) + 1

                if level <= 2:
                    # Save previous section
                    if current_heading is not None:
                        sections.append({
                            'heading': current_heading,
                            'heading_level': current_level,
                            'content': '\n'.join(current_lines).strip(),
                        })

                    if level == 1 and not sections and current_heading is None:
                        # Title - start collecting but don't make a separate section yet
                        current_heading = line.strip()
                        current_level = 1
                        current_lines = []
                        i += 2
                        continue
                    else:
                        current_heading = line.strip()
                        current_level = level
                        current_lines = []
                        i += 2
                        continue

        if current_heading is not None:
            current_lines.append(line)
        i += 1

    # Final section
    if current_heading is not None:
        sections.append({
            'heading': current_heading,
            'heading_level': current_level,
            'content': '\n'.join(current_lines).strip(),
        })

    return sections

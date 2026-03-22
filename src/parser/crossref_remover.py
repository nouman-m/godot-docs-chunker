import re


def clean_rst(text):
    """Remove RST markup and cross-references, returning plain text."""
    # Remove :ref:`Text<link>` -> Text
    text = re.sub(r':ref:`([^<`]+)<[^>]+>`', r'\1', text)
    # Remove :ref:`link` (no display text)
    text = re.sub(r':ref:`([^`]+)`', r'\1', text)
    # Remove :doc:`Text <path>` -> Text
    text = re.sub(r':doc:`([^<`]+)<[^>]+>`', r'\1', text)
    # Remove :doc:`path` -> path
    text = re.sub(r':doc:`([^`]+)`', r'\1', text)
    # Remove :abbr:`text (explanation)` -> text
    text = re.sub(r':abbr:`([^(]+)\([^)]*\)`', r'\1', text)
    # Remove other RST roles :role:`text` -> text
    text = re.sub(r':[a-z_]+:`([^`]*)`', r'\1', text)
    # Remove |substitution| patterns -> resolve known ones
    subs = {
        '|void|': 'void', '|const|': 'const', '|virtual|': 'virtual',
        '|required|': 'required', '|static|': 'static', '|vararg|': 'vararg',
        '|constructor|': 'constructor', '|operator|': 'operator',
        '|bitfield|': 'BitField',
    }
    for pattern, replacement in subs.items():
        text = text.replace(pattern, replacement)
    # Remove remaining |substitution| patterns
    text = re.sub(r'\|([a-zA-Z_]+)\|', r'\1', text)
    # Remove RST directives (.. directive::) but keep content
    text = re.sub(r'\.\.\s+(?:note|tip|warning|seealso|important|caution|danger|attention|hint|admonition)::\s*', '', text)
    # Remove .. rst-class:: lines
    text = re.sub(r'\.\.\s+rst-class::.*\n', '', text)
    # Remove substitution definitions: both ".. |void| replace:: ..." and ".. void replace:: ..."
    text = re.sub(r'^\.\.\s+\|?[a-zA-Z_]+\|?\s+replace::.*$', '', text, flags=re.MULTILINE)
    # Remove .. _label: anchor lines (including ones with dots like _class_Node2D.property)
    text = re.sub(r'^\.\.\s+_\S+:.*$', '', text, flags=re.MULTILINE)
    # Remove .. image/figure directives
    text = re.sub(r'\.\.\s+(?:image|figure)::\s+\S+\n(?:\s+:.*\n)*', '', text)
    # Remove .. tabs:: directive
    text = re.sub(r'\.\.\s+tabs::\s*\n', '', text)
    # Remove .. code-tab:: / .. code-block:: directive lines (keep indented content)
    text = re.sub(r'\s*\.\.\s+code-(?:tab|block)::\s*.*\n', '\n', text)
    # Remove .. table:: and related RST table markup
    text = re.sub(r'\.\.\s+table::.*\n(?:\s+:.*\n)*', '', text)
    # Remove .. meta:: and similar directives
    text = re.sub(r'^\.\.\s+meta::.*$', '', text, flags=re.MULTILINE)
    # Remove RST table grid lines
    text = re.sub(r'^\s*\+[-=+]+\+\s*$', '', text, flags=re.MULTILINE)
    # Remove RST table row separators with content (| col | col |)
    text = re.sub(r'^\s*\|.*\|\s*$', '', text, flags=re.MULTILINE)
    # Remove heading underlines (===, ---, ~~~, ^^^)
    text = re.sub(r'^[=\-~^`"\']{3,}\s*$', '', text, flags=re.MULTILINE)
    # Remove 🔗 link anchors
    text = re.sub(r'\s*🔗\S*', '', text)
    # Remove double-backtick inline literals: ``value`` -> value
    text = re.sub(r'``([^`]*)``', r'\1', text)
    # Remove backslash escapes
    text = text.replace('\\ ', ' ')
    text = text.replace('\\', '')
    # Remove :widths: and similar field list items
    text = re.sub(r'^\s+:[a-z]+:.*$', '', text, flags=re.MULTILINE)
    # Remove link syntax `text <url>`__ -> text
    text = re.sub(r'`([^<`]+)<[^>]+>`__', r'\1', text)
    # Remove inline markup ** bold **
    text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
    # Remove remaining RST comments (.. anything that's not a known directive)
    text = re.sub(r'^\.\.\s+\S+.*$', '', text, flags=re.MULTILINE)
    # Clean up excessive blank lines
    text = re.sub(r'\n{3,}', '\n\n', text)
    # Remove leading/trailing whitespace on lines
    lines = [line.rstrip() for line in text.split('\n')]
    text = '\n'.join(lines)
    return text.strip()


def remove_csharp_blocks(text):
    """Remove C# code-tab/code-block sections while keeping GDScript."""
    lines = text.split('\n')
    result = []
    skip = False
    i = 0

    while i < len(lines):
        line = lines[i]
        if re.match(r'\s*\.\.\s+code-(?:tab|block)::\s*(?:csharp|c#)', line, re.IGNORECASE):
            skip = True
            i += 1
            continue
        if re.match(r'\s*\.\.\s+code-(?:tab|block)::\s*(?:gdscript|GDScript)', line, re.IGNORECASE):
            skip = False
            result.append(line)
            i += 1
            continue
        if skip:
            if line.strip() == '' or line.startswith('    ') or line.startswith('\t'):
                i += 1
                continue
            skip = False
        result.append(line)
        i += 1

    return '\n'.join(result)


def clean_file(filepath):
    """Read and clean an RST file, returning plain text."""
    with open(filepath) as f:
        content = f.read()
    # Remove C# code blocks
    content = remove_csharp_blocks(content)
    # Remove substitution definitions at end of file (both formats)
    content = re.sub(r'^\.\.\s+\|?[a-zA-Z_]+\|?\s+replace::.*$', '', content, flags=re.MULTILINE)
    # Remove header comments
    content = re.sub(r'^:github_url:.*$', '', content, flags=re.MULTILINE)
    content = re.sub(r'^\.\.\s+DO NOT EDIT.*$', '', content, flags=re.MULTILINE)
    content = re.sub(r'^\.\.\s+Generated automatically.*$', '', content, flags=re.MULTILINE)
    content = re.sub(r'^\.\.\s+Generator:.*$', '', content, flags=re.MULTILINE)
    content = re.sub(r'^\.\.\s+XML source:.*$', '', content, flags=re.MULTILINE)
    return clean_rst(content)

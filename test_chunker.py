"""Manual testing script — chunks 10 class files and writes results to results.txt."""

from src.chunkers.class_chunker import chunk_class_file
from src.chunkers.base import estimate_tokens

DATA = "data/raw/source_code"

FILES = [
    f"{DATA}/class_node.rst.txt",
    f"{DATA}/class_node2d.rst.txt",
    f"{DATA}/class_animationplayer.rst.txt",
    f"{DATA}/class_button.rst.txt",
    f"{DATA}/class_aabb.rst.txt",
    f"{DATA}/class_camera3d.rst.txt",
    f"{DATA}/class_rigidbody2d.rst.txt",
    f"{DATA}/class_tilemap.rst.txt",
    f"{DATA}/class_control.rst.txt",
    f"{DATA}/class_@gdscript.rst",
]

with open("results.txt", "w") as out:
    total_chunks = 0
    for filepath in FILES:
        chunks = chunk_class_file(filepath)
        total_chunks += len(chunks)
        tokens = [estimate_tokens(c.text) for c in chunks]
        out.write(f"{'='*70}\n")
        out.write(f"{filepath} ({len(chunks)} chunks, min={min(tokens)}t, max={max(tokens)}t)\n")
        out.write(f"{'='*70}\n\n")

        for c in chunks:
            t = estimate_tokens(c.text)
            mt = c.metadata['member_type']
            mn = c.metadata['member_name']
            out.write(f"--- [{t}t] {mt}: {mn} ---\n")
            out.write(c.text)
            out.write("\n\n")

    out.write(f"{'='*70}\n")
    out.write(f"TOTAL: {total_chunks} chunks across {len(FILES)} files\n")

print(f"Done. {total_chunks} chunks written to results.txt")

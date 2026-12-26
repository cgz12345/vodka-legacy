"""Assemble the standalone fixture with the exact production shared decoder."""
import argparse
from pathlib import Path
import re


def item(source, name):
    start = re.search(rf"(?m)^(?:pub\(crate\) )?fn {name}\(", source)
    if start is None:
        raise ValueError(f"missing production function: {name}")
    begin = source.index("{", start.start())
    depth = 0
    for i in range(begin, len(source)):
        c = source[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return source[start.start():i+1]
    raise ValueError(f"unclosed production function: {name}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path)
    p.add_argument("fixture", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    rt = (a.candidate / "crates/larp-gpu/src/rt.rs").read_text()
    functions = [item(rt, name) for name in (
        "component", "vertex_bytes", "private_vertex_width", "position", "half"
    )]
    a.output.write_text("mod rt {\n" + "\n".join(functions) + "\n}\n"
                        + a.fixture.read_text(), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()

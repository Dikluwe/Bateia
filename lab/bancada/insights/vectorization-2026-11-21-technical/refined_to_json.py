"""Read refined primitives with original canvas coordinates for the gate."""
import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np


def read_lines(path):
    array = np.load(path, allow_pickle=False)
    if array.size == 0:
        return
    for row in np.atleast_2d(array):
        yield {"coordinates": row[:4].tolist(), "width": float(row[4]), "kind": "lines"}


def read_curves(path):
    from svgpathtools import Line, QuadraticBezier, parse_path

    tree = ET.parse(path)
    for node in tree.getroot().iter("{http://www.w3.org/2000/svg}path"):
        width = float(node.get("stroke-width", "1").removesuffix("px"))
        for segment in parse_path(node.get("d")):
            if not isinstance(segment, (Line, QuadraticBezier)):
                raise ValueError(f"unexpected segment: {segment!r}")
            yield {"coordinates": [value for p in segment.bpoints() for value in (p.real, p.imag)],
                   "width": width, "kind": "curves" if isinstance(segment, QuadraticBezier) else "lines"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--offset", type=int, nargs=2, default=(0, 0))
    args = parser.parse_args()

    use_array = args.source.suffix == ".npy"
    proposals = read_lines(args.source) if use_array else read_curves(args.source)
    results = []
    for p in proposals:
        p["coordinates"] = [v + args.offset[i % 2] for i, v in enumerate(p["coordinates"])]
        p["input"] = args.output.stem
        results.append(p)
    args.output.write_text(json.dumps(results, indent=2) + "\n")
    print(len(results), args.output)


if __name__ == "__main__":
    main()

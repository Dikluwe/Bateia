"""Offline segmentation experiment; productive admission and baseline stay in Go."""
import argparse
import bisect
import json
from pathlib import Path
import subprocess
import unicodedata

from semantic_text_splitter import CodeSplitter, MarkdownSplitter, TextSplitter
import tree_sitter_go
import tree_sitter_python
import tree_sitter_rust

KINDS = frozenset(("file", "symbol", "documentation", "test", "test_implementation", "example"))


def observation_lines(text):
    return text.removesuffix("\n").split("\n") if text else []


def _size(text):
    return max(len(text.encode("utf-8")), 128 * len(observation_lines(text)))


def _readable(item):
    if item.get("kind") not in KINDS or not isinstance(item.get("content"), str):
        return False
    text = item["content"]
    try:
        text.encode("utf-8", errors="strict")
    except UnicodeEncodeError:
        return False
    return not any(unicodedata.category(c) == "Cc" and c not in "\n\r\t" for c in text)


def _splitter(path):
    extension = Path(path).suffix.lower()
    grammar = {".go": tree_sitter_go, ".py": tree_sitter_python, ".rs": tree_sitter_rust}.get(extension)
    if grammar is not None:
        return CodeSplitter.from_callback(grammar.language(), _size, 2048, overlap=0, trim=False), "code"
    if extension == ".md":
        return MarkdownSplitter.from_callback(_size, 2048, overlap=0, trim=False), "markdown"
    return TextSplitter.from_callback(_size, 2048, overlap=0, trim=False), "text"


def _bounded_chunks(splitter, text, diagnostics):
    """Enforce callback capacity when a semantic splitter keeps an oversized unit."""
    for offset, chunk in splitter.chunk_indices(text):
        if (not isinstance(offset, int) or offset < 0 or not isinstance(chunk, str)
                or offset + len(chunk) > len(text) or text[offset:offset + len(chunk)] != chunk):
            raise ValueError("splitter returned an inconsistent character offset/content")
        if _size(chunk) <= 2048:
            yield offset, chunk
            continue
        diagnostics["semantic_oversize_fallbacks"] += 1
        fallback = TextSplitter.from_callback(_size, 2048, overlap=0, trim=False)
        for relative_offset, part in fallback.chunk_indices(chunk):
            if (not isinstance(relative_offset, int) or relative_offset < 0 or not isinstance(part, str)
                    or relative_offset + len(part) > len(chunk)
                    or chunk[relative_offset:relative_offset + len(part)] != part):
                raise ValueError("fallback returned an inconsistent character offset/content")
            if _size(part) > 2048:
                diagnostics["unrepresentable_chunks"] += 1
                continue
            yield offset + relative_offset, part


def split_candidates(request: dict) -> dict:
    """Return literal whole-line spans; no ranking or request mutation occurs here."""
    diagnostics = {"ignored_items": 0, "prefix_limited_files": 0, "chunks_without_complete_lines": 0,
                   "blank_chunks": 0, "long_lines": 0, "text_fallback_files": 0,
                   "chunks": 0, "semantic_oversize_fallbacks": 0, "unrepresentable_chunks": 0, "limitations": ["Only the first 1024 physical lines are considered.",
                   "Lines over 2048 UTF-8 bytes cannot be represented by a whole-line span.",
                   "Files without Go, Python, Rust or Markdown support use TextSplitter.",
                   "Oversized semantic units are subdivided by the real TextSplitter with the same capacity.",
                   "Fallback units still exceeding capacity are omitted and counted as unrepresentable_chunks."]}
    spans = set()
    for bundle in request.get("bundles", []) or []:
        ref = bundle["repository"]
        for item in bundle.get("items", []) or []:
            if not _readable(item):
                diagnostics["ignored_items"] += 1
                continue
            original = item["content"]
            lines = observation_lines(original)
            if len(lines) > 1024:
                diagnostics["prefix_limited_files"] += 1
            lines = lines[:1024]
            # Character offsets come directly from original bytes decoded as UTF-8;
            # keep CRs and the final LF when it belongs to the admitted prefix.
            starts, ends, position = [], [], 0
            for line in lines:
                starts.append(position)
                ends.append(position + len(line))
                position += len(line) + 1
            prefix_end = min(position, len(original))
            text = original[:prefix_end]
            diagnostics["long_lines"] += sum(len(line.encode("utf-8")) > 2048 for line in lines)
            splitter, kind = _splitter(item["path"])
            if kind == "text":
                diagnostics["text_fallback_files"] += 1
            for offset, chunk in _bounded_chunks(splitter, text, diagnostics):
                diagnostics["chunks"] += 1
                if (not isinstance(offset, int) or offset < 0 or not isinstance(chunk, str)
                        or offset + len(chunk) > len(text) or text[offset:offset + len(chunk)] != chunk):
                    raise ValueError("splitter returned an inconsistent character offset/content")
                limit = offset + len(chunk)
                left = bisect.bisect_left(starts, offset)
                right = bisect.bisect_right(ends, limit)
                if left >= right:
                    diagnostics["chunks_without_complete_lines"] += 1
                    continue
                while left < right and not lines[left].strip():
                    left += 1
                while right > left and not lines[right - 1].strip():
                    right -= 1
                if left == right:
                    diagnostics["blank_chunks"] += 1
                    continue
                excerpt = "\n".join(lines[left:right])
                if right - left > 16 or len(excerpt.encode("utf-8")) > 2048:
                    raise ValueError("splitter exceeded the common whole-line capacity")
                spans.add((ref["owner"] + "/" + ref["repo"], ref["commit"], item["path"], left + 1, right))
    return {"spans": [dict(zip(("repository", "commit", "path", "start_line", "end_line"), span))
                      for span in sorted(spans)], "diagnostics": diagnostics}


def _bridge(bridge_path, mode, request, spans):
    payload = json.dumps({"mode": mode, "request": request, "spans": spans}, ensure_ascii=False)
    completed = subprocess.run([str(bridge_path)], input=payload.encode("utf-8"), stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, check=True)
    return json.loads(completed.stdout.decode("utf-8"))


def run_pilot(request, bridge_path):
    baseline = _bridge(bridge_path, "baseline", request, [])
    generated = split_candidates(request)
    candidate = _bridge(bridge_path, "candidate", request, generated["spans"])
    return {"baseline": baseline, "candidate": candidate, "diagnostics": generated["diagnostics"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bridge", required=True)
    parser.add_argument("--request", required=True, help="Path to request JSON")
    parser.add_argument("--output", help="Path for successful result JSON (default stdout)")
    args = parser.parse_args()
    request_path = Path(args.request)
    if args.output:
        output_path = Path(args.output)
        if (output_path.resolve() == request_path.resolve()
                or (output_path.exists() and output_path.samefile(request_path))):
            raise ValueError("output must not overwrite the input request")
    with request_path.open("r", encoding="utf-8", newline="") as stream:
        request = json.load(stream)
    result = run_pilot(request, args.bridge)
    encoded = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        Path(args.output).write_text(encoded, encoding="utf-8")
    else:
        print(encoded, end="")


if __name__ == "__main__":
    main()

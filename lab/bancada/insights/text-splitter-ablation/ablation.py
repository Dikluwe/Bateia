"""Offline factorial segmentation adapter; admission remains with the real Go baseline."""
import importlib.util
import json
from pathlib import Path
import subprocess

_PILOT_PATH = Path(__file__).resolve().parent.parent / "text-splitter-pilot" / "pilot.py"
_spec = importlib.util.spec_from_file_location("bateia_text_splitter_pilot", _PILOT_PATH)
pilot = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pilot)

_FIELDS = ("repository", "commit", "path", "start_line", "end_line")


def _options(segmentation, overlap, discard, ranking=None):
    if segmentation not in ("windows", "splitter"):
        raise ValueError("unknown segmentation")
    if type(overlap) is not int or overlap not in (0, 8):
        raise ValueError("overlap must be 0 or 8")
    if discard not in ("omit", "rescue"):
        raise ValueError("unknown discard policy")
    if ranking is not None and ranking not in ("diversity", "lexical"):
        raise ValueError("unknown ranking")


def _trim(lines, left, right):
    """Zero-based half-open bounds, matching the productive window pruning."""
    while left < right and not lines[left].strip():
        left += 1
    while right > left and (not lines[right - 1].strip()
                            or len("\n".join(lines[left:right]).encode("utf-8")) > 2048):
        right -= 1
    return (left + 1, right) if left < right else None


def _covered(spans, identity):
    return {line for span in spans if span[:3] == identity
            for line in range(span[3], span[4] + 1)}


def generate(request, segmentation="windows", overlap=0, discard="omit"):
    """Generate whole-line spans without looking at evaluation targets or mutating input."""
    _options(segmentation, overlap, discard)
    diagnostics = {"segmentation": segmentation, "overlap": overlap, "discard": discard,
                   "missing_nonblank_before": 0, "missing_nonblank_after": 0,
                   "rescued_nonblank_lines": 0, "span_count": 0, "files": []}
    spans = set()
    if segmentation == "splitter":
        generated = pilot.split_candidates(request)
        spans.update(tuple(s[field] for field in _FIELDS) for s in generated["spans"])
        diagnostics["splitter"] = generated["diagnostics"]
    items = []
    for bundle in request.get("bundles", []) or []:
        ref = bundle["repository"]
        for item in bundle.get("items", []) or []:
            if not pilot._readable(item):
                continue
            identity = (ref["owner"] + "/" + ref["repo"], ref["commit"], item["path"])
            lines = pilot.observation_lines(item["content"])[:1024]
            items.append((identity, lines))
            if segmentation == "windows":
                for start in range(0, len(lines), 16 - overlap):
                    bounds = _trim(lines, start, min(start + 16, len(lines)))
                    if bounds:
                        spans.add(identity + bounds)
            elif overlap == 8:
                # Snapshot original boundaries: supplemental spans never spawn more boundaries.
                ends = sorted({s[4] for s in spans if s[:3] == identity and s[4] < len(lines)})
                for end in ends:
                    bounds = _trim(lines, max(0, end - 8), min(len(lines), end + 8))
                    if bounds:
                        spans.add(identity + bounds)
    for identity, lines in sorted(items):
        initial_count = sum(s[:3] == identity for s in spans)
        covered = _covered(spans, identity)
        nonblank = {i + 1 for i, line in enumerate(lines) if line.strip()}
        missing_before = len(nonblank - covered)
        if discard == "rescue":
            missing = set(range(1, len(lines) + 1)) - covered
            position = 1
            while position <= len(lines):
                if position not in missing:
                    position += 1
                    continue
                run_end = position
                while run_end + 1 in missing:
                    run_end += 1
                while position <= run_end:
                    # An oversized physical line remains absent, without blocking later lines.
                    if len(lines[position - 1].encode("utf-8")) > 2048:
                        position += 1
                        continue
                    end = position
                    while (end < run_end and end - position + 1 < 16
                           and len("\n".join(lines[position - 1:end + 1]).encode("utf-8")) <= 2048):
                        end += 1
                    bounds = _trim(lines, position - 1, end)
                    if bounds:
                        spans.add(identity + bounds)
                    position = end + 1
        missing_after = len(nonblank - _covered(spans, identity))
        record = dict(zip(_FIELDS[:3], identity))
        record.update(missing_nonblank_before=missing_before, missing_nonblank_after=missing_after,
                      rescued_nonblank_lines=missing_before - missing_after,
                      span_count_before=initial_count,
                      span_count=sum(s[:3] == identity for s in spans))
        diagnostics["files"].append(record)
        for field in ("missing_nonblank_before", "missing_nonblank_after", "rescued_nonblank_lines"):
            diagnostics[field] += record[field]
    diagnostics["span_count"] = len(spans)
    return {"spans": [dict(zip(_FIELDS, span)) for span in sorted(spans)],
            "diagnostics": diagnostics}


def _bridge(bridge_path, mode, request, spans, ranking):
    payload = json.dumps({"mode": mode, "request": request, "spans": spans,
                          "ranking": ranking}, ensure_ascii=False)
    completed = subprocess.run([str(bridge_path)], input=payload.encode("utf-8"),
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    return json.loads(completed.stdout.decode("utf-8"))


def run_arm(request, bridge_path, segmentation, overlap, discard, ranking):
    _options(segmentation, overlap, discard, ranking)
    if ranking not in ("diversity", "lexical"):
        raise ValueError("unknown ranking")
    _bridge(bridge_path, "baseline", request, [], ranking)
    generated = generate(request, segmentation, overlap, discard)
    result = _bridge(bridge_path, "candidate", request, generated["spans"], ranking)
    result["diagnostics"] = generated["diagnostics"]
    return result

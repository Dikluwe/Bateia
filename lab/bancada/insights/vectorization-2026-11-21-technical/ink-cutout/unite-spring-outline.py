"""Unite the spring's fitted curves into a single editable SVG outline."""
import copy
import json
import os
import runpy
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import cKDTree

from features import ET, HERE, SIZE, measure, np, render_gray, tag

pairs = runpy.run_path(str(HERE / "reconstruct-spring-edge-pairs.py"))
FOLDER = pairs["FOLDER"]
PAGE = pairs["PAGE"]
window = pairs["window"]
runs_path = pairs["runs_path"]
CROP = (495, 355, 233, 107)


def save_svg(root, path):
    ET.ElementTree(root).write(path, encoding="unicode")


def union_outline(strokes):
    with TemporaryDirectory(prefix="bateia-mola-") as directory:
        folder = Path(directory)
        doc = ET.Element(tag("svg"), {"viewBox": f"0 0 {SIZE[0]} {SIZE[1]}",
                                      "width": str(SIZE[0]), "height": str(SIZE[1])})
        for stroke in strokes:
            axis = copy.deepcopy(stroke)
            axis.attrib.pop("clip-path", None)
            axis.set("stroke-width", f"{float(axis.get('stroke-width')) * 1.13:.6f}")
            doc.append(axis)
        input_file, output_file = folder / "curvas.svg", folder / "uniao.svg"
        save_svg(doc, input_file)
        profile = folder / "perfil"
        profile.mkdir()
        result = subprocess.run(
            ["inkscape", str(input_file), "--batch-process",
             "--actions=select-all;object-stroke-to-path;path-union;"
             f"export-filename:{output_file};export-do"],
            env=os.environ | {"INKSCAPE_PROFILE_DIR": str(profile)},
            capture_output=True, text=True,
        )
        if result.returncode != 0 or not output_file.exists():
            raise RuntimeError(result.stderr)
        outline, = ET.parse(output_file).getroot().findall(tag("path"))
        return outline.get("d")


def footprint(reference):
    routes = [route for face in pairs["FRONTS"] for route in face] + list(pairs["RETURNS"])
    indices = {abs(edge) for route in routes for edge in route}
    edges = json.loads((HERE / "spring-edge-pairs.json").read_text())
    hatches = json.loads((HERE / "spring-triangle-axis-roles.json").read_text())["triangulo"]
    rows, cols = np.indices(SIZE[::-1])
    grid = np.stack((cols+.5, rows+.5), axis=-1)

    def distances(paths):
        return cKDTree(np.concatenate(paths)).query(grid, distance_upper_bound=8)[0]

    near_spring = distances([edges[i] for i in sorted(indices)]) < 3.7
    hatch_guard = distances(hatches) <= 2.9
    core = (rows >= 364) & (rows < 459) & (cols >= 499) & (cols < 654)
    _, fit = pairs["element_map"]["callout_2"](reference)
    (x1, y1), (x2, y2) = fit["endpoints"]
    x = cols + .5
    axis_y = y1 + (y2-y1)/(x2-x1)*(x-x1)
    from_axis = abs(rows+.5-axis_y)
    first_contact_left, first_contact_right = pairs["LEADER_CONTACTS"][0]
    spring_contact = (cols >= first_contact_left) & (cols < first_contact_right) & (from_axis < 2.4)
    spring_window = core & near_spring & ~hatch_guard & ~spring_contact

    leader_reach = np.maximum(0, np.maximum(x1-x, x-x2))
    leader_window = np.hypot(leader_reach, from_axis) < 3
    for left, right in pairs["LEADER_CONTACTS"]:
        leader_window[:, left:right] = False
    shared_window = spring_window & leader_window
    spring_window[shared_window & (from_axis <= 1.6)] = False
    leader_window[shared_window & spring_window] = False
    assert not (spring_window & leader_window).any()
    return spring_window, leader_window, hatch_guard


def compose(reference, earlier):
    spring = earlier.find(f"./{tag('g')}[@id='mola-bordas-editaveis']")
    outline = union_outline(spring.iter(tag("path")))
    spring_window, leader_window, hatch_guard = footprint(reference)
    root = copy.deepcopy(reference)
    native = root.find(tag("g"))
    root.remove(native)
    defs = ET.SubElement(root, tag("defs"))

    def clip(identifier, mask):
        zone = ET.SubElement(defs, tag("clipPath"), {"id": identifier})
        ET.SubElement(zone, tag("path"), {"d": runs_path(mask)})
        return f"url(#{identifier})"

    kept = clip("recorte-referencia", ~(spring_window | leader_window))
    ET.SubElement(root, tag("g"), {"id": "referencia-preservada", "clip-path": kept}).append(native)
    ET.SubElement(root, tag("path"), {
        "id": "mola", "aria-label": "Mola", "fill": "#000000", "d": outline,
        "clip-path": clip("recorte-mola", spring_window),
    })
    leader = earlier.find(f"./{tag('g')}[@id='linha-de-chamada-2']/{tag('line')}")
    leader = copy.deepcopy(leader)
    leader.set("clip-path", clip("recorte-chamada-2", leader_window))
    root.append(leader)
    return root, hatch_guard


def verify(reference, result, guarded):
    checks = {}
    for scale in (1, 4):
        before, after = [render_gray(scene, PAGE, scale) for scene in (reference, result)]
        comparison = measure(before < 128, after < 128, scale)
        hatches = guarded.repeat(scale, 0).repeat(scale, 1)
        assert np.array_equal(window(before, pairs["BASE"], scale),
                              window(after, pairs["BASE"], scale))
        assert np.array_equal(before[hatches] < 128, after[hatches] < 128)
        delta = abs(before[hatches].astype(int) - after[hatches])
        assert delta.max() <= 1
        assert comparison["holes"]["one_to_one"] and comparison["ink"]["one_to_one"], comparison
        checks[str(scale)] = {"potrace": comparison, "base_hatches_identical": True,
                              "triangle_hatches_max_gray_delta": int(delta.max())}
    return checks


def preview(earlier, result):
    sheet = Image.new("RGB", (1344, 351), "#f2f5f8")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("DejaVuSans-Bold.ttf", 19)
    for index, (label, root) in enumerate((("Antes", earlier), ("Mola unificada", result))):
        x = 15 + 666 * index
        draw.text((x, 10), label, font=font, fill="#17334b")
        sheet.paste(pairs["element_map"]["color_crop"](root, CROP, 646), (x, 39))
    sheet.save(FOLDER / "spring-unified-outline-preview.png", optimize=True)


def run():
    reference = ET.parse(HERE.parent / "results/p129-b007/potrace-grid4.svg").getroot()
    earlier = ET.parse(FOLDER / "hybrid-spring-edge-pairs.svg").getroot()
    result, guarded = compose(reference, earlier)
    checks = verify(reference, result, guarded)
    save_svg(result, FOLDER / "hybrid-spring-unified-outline.svg")
    preview(earlier, result)
    (FOLDER / "spring-unified-outline-metrics.json").write_text(
        json.dumps({"spring_svg_objects": 1, "callout_2_separate": True, "scales": checks},
                   indent=2) + "\n"
    )


if __name__ == "__main__":
    run()

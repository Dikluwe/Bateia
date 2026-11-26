"""Fit uninterrupted editable axes through the visible spring/hatch intersections."""
import copy
from io import BytesIO
import json
import runpy
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt

from features import ET, HERE, measure, render_gray, tag

ownership_lab = runpy.run_path(str(HERE / "pen-spring-triangle-ownership.py"))
separation = ownership_lab["separated"]
spline = separation["coil"]["spline"]
PAGE = ownership_lab["PAGE"]
window, runs_path, isolated = (ownership_lab[name] for name in ("window", "runs_path", "isolated"))
FOLDER = HERE / "results/p129-b007"
TRIANGLE = "triangulo-hachurado"
CONTACTS = "encontros-mola-triangulo"
MAIN = "eixo-mola-volta-central-e-inferior"
PREVIEW_BOX = (494, 355, 166, 110)
SPRING_BOX = (500, 364, 153, 95)


def clipped_path(root, clip_id):
    return root.find(f"./{tag('defs')}/{tag('clipPath')}[@id='{clip_id}']/{tag('path')}")


def spring(root):
    return root.find(f"./{tag('g')}[@id='mola']")


def axis_points(data, route):
    edges = [
        np.asarray(data["endpoint_extension"].get(str(abs(edge)), [])
                   + data["edges"][str(abs(edge))])[::(-1 if edge < 0 else 1)]
        for edge in route
    ]
    points = np.concatenate(edges)
    return points[np.r_[True, np.any(np.diff(points, axis=0), axis=1)]]


def reconstruct(source, reference):
    result = copy.deepcopy(source)
    spring_group = spring(result)
    axes, fragments = list(spring_group)
    spring_group.remove(fragments)
    spring_group.set("aria-label", "Mola reconstruída com traços de largura editável")
    region = np.zeros((PAGE[3], PAGE[2]), dtype=bool)
    window(region, SPRING_BOX)[:] = True
    window(region, separation["CONTACT"])[:] = False
    clipped_path(result, "mola-reconstruida").set("d", runs_path(region))

    distance = distance_transform_edt(render_gray(reference, PAGE, 2) < 128) / 2
    data = json.loads((HERE / "spring-crossing-routes.json").read_text())
    replaced = set(data["routes"]) | {"volta-central-direita", "diagonal-central-inferior"}
    for axis in list(axes):
        if axis.get("id").removeprefix("eixo-mola-") in replaced:
            axes.remove(axis)
    for name, route in data["routes"].items():
        smoothing = .22 if f"eixo-mola-{name}" == MAIN else .10
        axis = spline(name, axis_points(data, route), distance, smoothing=smoothing)
        axis.set("stroke-width", f"{float(axis.get('stroke-width')) * 1.11:.3f}")
        axes.append(axis)

    domain = ownership_lab["triangle_mask"]()
    contacts = ownership_lab["ownership"](domain, HERE / "spring-triangle-axis-roles.json")[CONTACTS]
    # This cell contains a 1/4 px island once the shared boundary is replaced by a curve.
    contacts[452, 537] = False
    clipped_path(result, f"recorte-{CONTACTS}").set("d", runs_path(contacts))
    defs = result.find(tag("defs"))
    defs.remove(defs.find(f"./{tag('clipPath')}[@id='recorte-mola']"))
    return result


def verify(reference, previous, result):
    metrics = {}
    for scale in (1, 4):
        ref, old, new = (render_gray(root, PAGE, scale) for root in (reference, previous, result))
        changes = measure(ref < 128, new < 128, scale)
        assert changes["ink"]["one_to_one"] and changes["holes"]["one_to_one"], changes
        assert np.array_equal(window(ref, separation["BASE"], scale),
                              window(new, separation["BASE"], scale))
        assert np.array_equal(render_gray(isolated(previous, TRIANGLE), PAGE, scale),
                              render_gray(isolated(result, TRIANGLE), PAGE, scale))
        mask = np.zeros_like(new, dtype=bool)
        window(mask, SPRING_BOX, scale)[:] = True
        assert np.array_equal(old[~mask], new[~mask])
        local = measure(window(old, PREVIEW_BOX, scale) < 128,
                        window(new, PREVIEW_BOX, scale) < 128, scale)
        metrics[str(scale)] = {"potrace_4x": changes, "previous_crop": local,
                               "hatch_layer_unchanged": True, "hatch_base_unchanged": True}

    only_spring = isolated(result, "mola")
    main = only_spring.find(f".//{tag('path')}[@id='{MAIN}']")
    assert main.get("d").count("M") == 1
    axes, = list(spring(only_spring))
    untouched = render_gray(only_spring, PAGE, 1)
    width = float(main.get("stroke-width"))
    main.set("stroke-width", str(width + .75))
    wider = render_gray(only_spring, PAGE, 1)
    domains = ((546, 416, 64, 18), (540, 433, 70, 24))
    probes = [int(np.count_nonzero(window(untouched != wider, region))) for region in domains]
    assert all(probes)
    return {"scales": metrics, "editable_width_strokes": len(axes),
            "main_move_commands": 1, "main_width_change_pixels_across_both_crossings": probes}


def preview(previous, result):
    main_scene = isolated(result, "mola")
    axes, = list(spring(main_scene))
    for axis in list(axes):
        if axis.get("id") != MAIN:
            axis.set("stroke", "#b5bbc3")
        else:
            axis.set("stroke", "#226993")
    views = [
        ("Mola isolada antes", isolated(previous, "mola")),
        ("Mola reconstruída", isolated(result, "mola")),
        ("Curva principal em azul", main_scene),
        ("Composição com as hachuras", result),
    ]
    sheet = Image.new("RGB", (1040, 740), "#f2f5f8")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("DejaVuSans.ttf", 19)
    for index, (title, scene) in enumerate(views):
        left, top = 16 + 518 * (index % 2), 10 + 370 * (index // 2)
        draw.text((left, top), title, fill="#17334b", font=font)
        args = ["rsvg-convert", "-b", "white", "-w", str(PAGE[2] * 4), "-h", str(PAGE[3] * 4)]
        png = subprocess.run(args, input=ET.tostring(scene), check=True, capture_output=True).stdout
        x, y, w, h = (value * 4 for value in PREVIEW_BOX)
        panel = Image.open(BytesIO(png)).convert("RGB").crop((x, y, x+w, y+h))
        sheet.paste(panel.resize((490, 325), Image.Resampling.LANCZOS), (left, top + 30))
    sheet.save(FOLDER / "spring-through-crossings-preview.png", optimize=True)


if __name__ == "__main__":
    previous = ET.parse(FOLDER / "hybrid-spring-triangle-corrected.svg").getroot()
    reference = ET.parse(HERE.parent / "results/p129-b007/potrace-grid4.svg").getroot()
    result = reconstruct(previous, reference)
    metrics = verify(reference, previous, result)
    preview(previous, result)
    ET.ElementTree(result).write(FOLDER / "hybrid-spring-through-crossings.svg", encoding="unicode")
    (FOLDER / "spring-through-crossings-metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")

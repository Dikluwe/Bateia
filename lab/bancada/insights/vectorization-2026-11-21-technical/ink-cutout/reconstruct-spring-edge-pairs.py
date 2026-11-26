"""Reconstruct edge pairs identified in the p129-b007 element map."""
import copy
import json
import runpy

from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_dilation, distance_transform_edt
from scipy.spatial import cKDTree

from features import ET, HERE, SIZE, measure, np, render_gray, tag
from bench import topology_match

FOLDER = HERE / "results/p129-b007"
PAGE = (0, 0, *SIZE)
CROP = (490, 351, 237, 114)
BASE = (489, 459, 184, 29)
FRONTS = (
    ((0, 3), (1, 4, 5, 10)),
    ((-7, 8, 12, 17, 18, 21, 22), (15, 19, 23, 26, 35)),
    ((31, 37, 40, 42, 44, 45, 46, 47, 53), (30, 48, 49, 51, 55, 59, 61, 67)),
    ((66, 69, 70, 72), (65,)),
)
RETURNS = ((2,), (6,), (11,), (16,), (20,), (25, 28), (36,), (41,), (52,))
# Keep these contacts with the reference art. The coordinates mark the spring
# edge and each intersection of the leader with the hatching or casing walls.
LEADER_CONTACTS = ((644, 651), (668, 676), (682, 692))
PALETTE = ("#2866ae", "#008570", "#bf2868", "#7752a1")

spline_lab = runpy.run_path(str(HERE / "pen-spring-continuous.py"))
element_map = runpy.run_path(str(HERE / "map-spring-elements.py"))
window = spline_lab["window"]
runs_path = spline_lab["runs_path"]


def join_supports(edges, route):
    points = np.concatenate([edges[abs(i)][::(-1 if i < 0 else 1)] for i in route])
    return points[np.r_[True, np.any(np.diff(points, axis=0), axis=1)]]


def boundaries(reference):
    edges = [np.asarray(points) for points in json.loads((HERE / "spring-edge-pairs.json").read_text())]
    rows, columns = np.indices(SIZE[::-1])
    grid = np.stack((columns+.5, rows+.5), axis=-1)

    def distance(points):
        return cKDTree(points).query(grid, distance_upper_bound=8.)[0]

    radius_map = distance_transform_edt(render_gray(reference, PAGE, 2) < 128) / 2
    front_tracks = [route for face in FRONTS for route in face]
    supports = [join_supports(edges, route) for route in front_tracks]
    declared = {abs(i) for route in front_tracks for i in route}
    foreign = distance(np.concatenate([edge for i, edge in enumerate(edges) if i not in declared]))
    distances = np.stack([distance(p) for p in supports])
    order = np.argsort(distances, axis=0)[:2]
    nearest, second = np.take_along_axis(distances, order, axis=0)
    core = (rows >= 364) & (rows < 459) & (columns >= 499) & (columns < 654)
    core &= ~((columns >= 642) & (columns <= 652) & (rows >= 373) & (rows <= 381))
    permitted = core & (nearest < 3.5) & (nearest + .6 < second) & (foreign > 2.6)

    def curve(identifier, points):
        axis = spline_lab["spline"](identifier, points, radius_map)
        axis.set("id", identifier)
        return axis

    front = []
    for index, support in enumerate(supports):
        group = f"face-dianteira-{index//2+1}"
        side = ("superior", "inferior")[index % 2]
        identifier = f"{group}-borda-{side}"
        front.append((group, curve(identifier, support), permitted & (order[0] == index)))

    leader, fit = element_map["callout_2"](reference)
    (x1, y1), (x2, y2) = fit["endpoints"]
    x = columns + .5
    center_y = y1 + (y2-y1) / (x2-x1) * (x-x1)
    horizontal = np.maximum(0, np.maximum(x1-x, x-x2))
    leader_zone = np.hypot(horizontal, rows+.5-center_y) < 3
    for left, right in LEADER_CONTACTS:
        leader_zone[:, left:right] = False
    leader.set("stroke", "#000000")
    overlays = front + [("linha-de-chamada-2", leader, leader_zone)]
    claimed = np.logical_or.reduce([mask for _, _, mask in overlays])

    rear = []
    for index, route in enumerate(RETURNS, 1):
        support = join_supports(edges, route)
        other = [edge for i, edge in enumerate(edges) if i not in route]
        near = distance(support)
        away = distance(np.concatenate(other))
        mask = core & ~claimed & (near < 3.5) & (away > 3.0) & (near + .6 < away)
        rear.append(("retornos-visiveis", curve(f"retorno-{index}", support), mask))
    hatches = json.loads((HERE / "spring-triangle-axis-roles.json").read_text())["triangulo"]
    hatch_guards = distance(np.concatenate(hatches)) <= 2.4
    for _, _, mask in overlays + rear:
        mask[hatch_guards] = False
    return overlays, rear, hatch_guards


def assemble(reference, overlays):
    svg = copy.deepcopy(reference)
    native = svg.find(tag("g"))
    svg.remove(native)
    defs = ET.SubElement(svg, tag("defs"))

    def clip(identifier, mask):
        element = ET.SubElement(defs, tag("clipPath"), {"id": identifier})
        ET.SubElement(element, tag("path"), {"d": runs_path(mask)})
        return f"url(#{identifier})"

    edited = np.logical_or.reduce([mask for _, _, mask in overlays])
    base = ET.SubElement(svg, tag("g"), {"id": "potrace-preservado",
                                        "clip-path": clip("janela-referencia", ~edited)})
    base.append(native)
    spring = ET.SubElement(svg, tag("g"), {"id": "mola-bordas-editaveis"})
    callout = ET.SubElement(svg, tag("g"), {"id": "linha-de-chamada-2"})
    groups = {"linha-de-chamada-2": callout}
    for group_id, source, mask in overlays:
        if group_id not in groups:
            groups[group_id] = ET.SubElement(spring, tag("g"), {"id": group_id})
        axis = copy.deepcopy(source)
        axis.set("clip-path", clip(axis.get("id") + "-janela", mask))
        groups[group_id].append(axis)
    return svg


def same_topology(reference_crops, candidate):
    for scale, ref in reference_crops.items():
        observed = window(render_gray(candidate, PAGE, scale), CROP, scale) < 128
        if not all(topology_match(ref, observed, holes)["one_to_one"] for holes in (False, True)):
            return False
    return True


def evaluate(reference_images, result, overlays, hatch_guard):
    checks = {}
    edited = np.logical_or.reduce([mask for _, _, mask in overlays])
    for scale, ref in reference_images.items():
        observed = render_gray(result, PAGE, scale)
        counts = measure(ref < 128, observed < 128, scale)
        local = measure(window(ref, CROP, scale) < 128, window(observed, CROP, scale) < 128, scale)
        assert counts["ink"]["one_to_one"] and counts["holes"]["one_to_one"]
        assert np.array_equal(window(ref, BASE, scale), window(observed, BASE, scale))
        hatch = hatch_guard.repeat(scale, 0).repeat(scale, 1)
        gray_shift = abs(ref[hatch].astype(int) - observed[hatch])
        assert gray_shift.max() <= 1
        assert np.array_equal(ref[hatch] < 128, observed[hatch] < 128)
        outside = ~edited.repeat(scale, 0).repeat(scale, 1)
        assert np.array_equal(ref[outside] < 128, observed[outside] < 128)
        checks[str(scale)] = {"full_drawing": counts, "local": local,
                              "base_hatches_identical": True,
                              "protected_hatches_max_gray_shift": int(gray_shift.max())}
    before = render_gray(result, PAGE, 1)
    width_test = {}
    for _, axis, region in overlays:
        identifier = axis.get("id")
        fitted = result.find(f".//*[@id='{identifier}']")
        width = fitted.get("stroke-width")
        fitted.set("stroke-width", str(float(width) + 1))
        wider = render_gray(result, PAGE, 1)
        changed = wider != before
        outside_shift = abs(wider[~region].astype(int) - before[~region])
        assert changed[region].any(), identifier
        assert np.array_equal(wider[~region] < 128, before[~region] < 128), identifier
        assert not changed[~binary_dilation(region)].any(), identifier
        assert np.array_equal(wider[hatch_guard], before[hatch_guard]), identifier
        fitted.set("stroke-width", width)
        width_test[identifier] = {"pixels_changed": int(changed.sum()),
                                  "max_gray_shift_outside_clip": int(outside_shift.max())}
    return checks, width_test


def preview(reference, result):
    colored = copy.deepcopy(result)
    trace = colored.find(f"./{tag('g')}[@id='mola-bordas-editaveis']")
    for group in trace:
        for index, axis in enumerate(group):
            axis.set("stroke", PALETTE[3] if group.get("id") == "retornos-visiveis" else PALETTE[index])
    colored.find(f".//*[@id='eixo-chamada-2']").set("stroke", PALETTE[2])
    sheet = Image.new("RGB", (1128, 599), "#f2f5f8")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.truetype("DejaVuSans-Bold.ttf", 17)
    font = ImageFont.truetype("DejaVuSans.ttf", 16)
    for index, (label, scene) in enumerate((
        ("Potrace 4×", reference), ("Reconstrução", result),
        ("Trechos substituídos por traços editáveis", colored),
    )):
        left, top = 15 + index % 2 * 556, 12 + index // 2 * 290
        draw.text((left, top), label, font=title, fill="#17334b")
        sheet.paste(element_map["color_crop"](scene, CROP, 540), (left, top+25))
    for index, name in enumerate(("Bordas superiores", "Bordas inferiores",
                                  "Linha de chamada do 2", "Retornos visíveis")):
        top = 351 + index * 40
        draw.line((580, top+9, 610, top+9), fill=PALETTE[index], width=5)
        draw.text((622, top), name, font=font, fill="#17334b")
    sheet.save(FOLDER / "spring-edge-pairs-preview.png", optimize=True)


def run():
    reference = ET.parse(HERE.parent / "results/p129-b007/potrace-grid4.svg").getroot()
    original = {scale: render_gray(reference, PAGE, scale) for scale in (1, 4)}
    crops = {scale: window(image, CROP, scale) < 128 for scale, image in original.items()}
    accepted, proposals, hatch_guard = boundaries(reference)
    assert same_topology(crops, assemble(reference, accepted))
    preserved_returns = []
    for name, axis, mask in proposals:
        candidate = assemble(reference, accepted + [(name, axis, mask)])
        if mask.any() and same_topology(crops, candidate):
            accepted.append((name, axis, mask))
        else:
            preserved_returns.append(axis.get("id"))

    result = assemble(reference, accepted)
    checks, edits = evaluate(original, result, accepted, hatch_guard)
    ET.ElementTree(result).write(FOLDER / "hybrid-spring-edge-pairs.svg", encoding="unicode")
    preview(reference, result)
    report = {"scales": checks, "width_probe": edits,
              "returns_preserved_in_potrace": preserved_returns,
              "leader_contacts_preserved_x": LEADER_CONTACTS}
    (FOLDER / "spring-edge-pairs-metrics.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    run()

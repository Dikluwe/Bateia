"""Record visible faces before fitting any new contours at spring crossings."""
import copy
from io import BytesIO
import json
import re
import subprocess

from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import label

from features import ET, HERE, SIZE, np, render_gray, tag

FOLDER = HERE / "results/p129-b007"
REFERENCE = HERE.parent / "results/p129-b007"
PAGE = (0, 0, *SIZE)
BOX = (495, 355, 163, 108)
CALLOUT_2_COLOR = "#bf2868"
CALLOUT_2_INTERVALS = ((630, 643), (651, 669), (676, 682), (691, 708))
LANDMARKS = (
    ("mola-frente", "Faces dianteiras da mola", "#8cbefa",
     ((534, 370.75), (587.75, 391.5), (526, 445.25), (639.25, 452.75))),
    ("mola-retornos", "Retornos visíveis da mola", "#68d2af",
     ((605.5, 367.75), (535.25, 383.5), (617.25, 406.5), (532.5, 420))),
    ("peca-3-hachuras", "Peça 3 · vãos entre hachuras", "#ffad83",
     ((572.5, 406.5), (577.25, 411.75), (582.5, 416.25), (590, 418.25),
      (600, 439), (587.25, 440), (577.25, 440.5), (601, 447),
      (560.25, 452), (547.25, 453), (610, 448.5), (539.75, 451))),
    ("espaco-livre", "Espaços livres", "#dfd9ee",
     ((574.25, 377), (554.5, 414.25), (597.25, 413.5))),
    ("encontro-inferior", "Encontro inferior · leitura em aberto", "#ffde71",
     ((618.5, 444),)),
)


def subpaths(data):
    """Make each Potrace subpath independent, including relative moves after close."""
    x = y = 0
    for move, dx, dy, rest in re.findall(r"([Mm])\s*(-?\d+)\s+(-?\d+)([^Mm]*)", data):
        x, y = (int(dx), int(dy)) if move == "M" else (x + int(dx), y + int(dy))
        if not rest.strip().lower().endswith("z"):
            raise ValueError("Expected a closed Potrace subpath")
        yield x, y, f"M{x} {y} {rest.strip()}"


def viewport(box):
    return ET.Element(tag("svg"), {"viewBox": " ".join(map(str, box))})


def index_faces(reference):
    source = reference.find(tag("g"))
    transform = source.get("transform")
    seeds = tuple(seed for _, _, _, coords in LANDMARKS for seed in coords)
    scale = 4
    origin_x, origin_y, _, _ = BOX
    addresses = {seed: (int((seed[1] - origin_y) * scale),
                        int((seed[0] - origin_x) * scale)) for seed in seeds}
    zoom = viewport(BOX)
    zoom.append(copy.deepcopy(source))
    labels, _ = label(render_gray(zoom, BOX, scale) >= 128)
    markers = [int(labels[address]) for address in addresses.values()]
    assert all(markers) and len(set(markers)) == len(markers)
    # The ink around all the marked regions belongs to one compound Potrace path.
    matches = {}
    for path in source:
        for number, (raw_x, raw_y, contour) in enumerate(subpaths(path.get("d"))):
            if not number:
                continue
            x, y = raw_x * .025, SIZE[1] - raw_y * .025
            if not (origin_x - 5 <= x <= origin_x + BOX[2] + 5
                    and origin_y - 10 <= y <= origin_y + BOX[3] + 6):
                continue
            probe = viewport(BOX)
            geometry = ET.SubElement(probe, tag("g"), {"transform": transform})
            ET.SubElement(geometry, tag("path"), {"d": contour})
            inside = render_gray(probe, BOX, scale) < 128
            hits = [seed for seed, address in addresses.items() if inside[address]]
            for seed in hits:
                assert len(hits) == 1 and seed not in matches
                component = labels == labels[addresses[seed]]
                assert np.count_nonzero(inside & component) / inside.sum() > .95
                matches[seed] = contour
    assert matches.keys() == addresses.keys(), set(addresses) - matches.keys()
    return matches


def callout_2(reference):
    """Fit the leader from exposed runs on both sides of the overlaps."""
    scale = 4
    gray = render_gray(reference, PAGE, scale)
    centers = []
    for left, right in CALLOUT_2_INTERVALS:
        for column in range(left * scale, right * scale):
            x = (column + .5) / scale
            approximate_y = 381.2 - .196 * (x - 628)
            rows = np.arange(round((approximate_y - 3) * scale),
                             round((approximate_y + 3) * scale))
            ink = (255 - gray[rows, column]) / 255
            assert ink.sum() > 0
            centers.append((x, np.average((rows + .5) / scale, weights=ink), ink.sum() / scale))
    x, y, ink_widths = np.asarray(centers).T
    slope, intercept = np.polyfit(x, y, 1)
    width = np.median(ink_widths) / np.hypot(1, slope)
    x1, x2 = 628., 708.
    y1, y2 = slope * np.array([x1, x2]) + intercept
    residual = y - (slope*x + intercept)
    assert np.max(np.abs(residual)) < 1.25
    axis_x = np.linspace(x1, x2, 321)
    axis_y = slope*axis_x + intercept
    on_ink = gray[(axis_y*scale).astype(int), (axis_x*scale).astype(int)] < 128
    assert on_ink.mean() > .95
    segment = ET.Element(tag("line"), {
        "id": "eixo-chamada-2", "x1": f"{x1:.3f}", "y1": f"{y1:.3f}",
        "x2": f"{x2:.3f}", "y2": f"{y2:.3f}", "stroke": CALLOUT_2_COLOR,
        "stroke-width": f"{width:.3f}", "stroke-linecap": "round",
    })
    return segment, {
        "fit_intervals_x": CALLOUT_2_INTERVALS, "endpoints": [[x1, y1], [x2, y2]],
        "width_px": width, "max_exposed_center_residual_px": float(np.max(np.abs(residual))),
        "axis_samples_on_reference_ink_at_4x": int(on_ink.sum()),
        "axis_samples_total_at_4x": int(on_ink.size),
    }


def build_overlay(reference, faces, leader):
    svg = copy.deepcopy(reference)
    note = ET.SubElement(svg, tag("desc"))
    note.text = ("Mapa manual das faces visíveis em p129-b007. "
                 "Oculte o grupo mapa-de-elementos para ver o Potrace de referência.")
    overlay = ET.SubElement(svg, tag("g"), {"id": "mapa-de-elementos"})
    transform = reference.find(tag("g")).get("transform")
    for group_id, name, color, coords in LANDMARKS:
        group = ET.SubElement(overlay, tag("g"), {"id": group_id, "aria-label": name,
                               "transform": transform, "fill": color})
        for index, seed in enumerate(coords, start=1):
            ET.SubElement(group, tag("path"), {"id": f"{group_id}-{index}", "d": faces[seed]})
    callout = ET.SubElement(overlay, tag("g"), {
        "id": "linha-de-chamada-2", "aria-label": "Linha de chamada do número 2",
    })
    callout.append(leader)
    return svg


def color_crop(scene, box, pixels):
    x, y, w, h = box
    region = copy.deepcopy(scene)
    region.attrib.update(viewBox=f"{x} {y} {w} {h}")
    region.attrib.pop("width", None)
    region.attrib.pop("height", None)
    args = ["rsvg-convert", "-b", "white", "-w", str(pixels),
            "-h", str(round(pixels * h / w))]
    blob = subprocess.run(args, input=ET.tostring(region), capture_output=True, check=True).stdout
    return Image.open(BytesIO(blob)).convert("RGB")


def preview(svg):
    raster = Image.open(REFERENCE / "source.png").convert("RGB")
    context = (463, 223, 272, 285)
    x, y, w, h = context
    original = raster.crop((x, y, x+w, y+h)).resize((390, 409), Image.Resampling.LANCZOS)
    detail = (495, 355, 236, 108)
    marked = color_crop(svg, detail, 895)
    sheet = Image.new("RGB", (1338, 533), "#f2f5f8")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.truetype("DejaVuSans-Bold.ttf", 20)
    body = ImageFont.truetype("DejaVuSans.ttf", 16)
    draw.text((16, 10), "Raster com as chamadas 1, 2 e 3", fill="#17334b", font=title)
    draw.text((426, 10), "Faces visíveis e linha de chamada do 2", fill="#17334b", font=title)
    sheet.paste(original, (16, 42))
    sheet.paste(marked, (426, 42))
    legend = [(name, color) for _, name, color, _ in LANDMARKS]
    legend.append(("Linha de chamada do 2", CALLOUT_2_COLOR))
    for idx, (name, color) in enumerate(legend):
        row, col = divmod(idx, 2)
        left, top = 426 + col * 347, 462 + row * 22
        draw.rectangle((left, top+3, left+12, top+15), fill=color, outline="#4e5461")
        draw.text((left+20, top), name, fill="#17334b", font=body)
    sheet.save(FOLDER / "spring-element-map.png", optimize=True)


def run():
    reference = ET.parse(REFERENCE / "potrace-grid4.svg").getroot()
    faces = index_faces(reference)
    leader, leader_metrics = callout_2(reference)
    svg = build_overlay(reference, faces, leader)
    clean = copy.deepcopy(svg)
    clean.find(f"./{tag('g')}[@id='mapa-de-elementos']").set("display", "none")
    for scale in (1, 4):
        assert np.array_equal(render_gray(reference, PAGE, scale), render_gray(clean, PAGE, scale))
    ET.ElementTree(svg).write(FOLDER / "spring-element-map.svg", encoding="unicode")
    preview(svg)
    report = {
        "classification": "manual; Potrace subpaths matched to marked interior points",
        "rendering_with_overlay_hidden_equal_to_potrace": [1, 4],
        "groups": {group_id: list(coords) for group_id, _, _, coords in LANDMARKS},
        "callout_2": leader_metrics,
    }
    (FOLDER / "spring-element-map.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    run()

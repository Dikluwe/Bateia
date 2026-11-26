"""Render overview and focus with the actual 4× mask differences highlighted."""

import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from bench import CASES, HERE, render

PANELS = [
    ("Potrace • referência", "potrace-grid4"),
    ("VTracer • Pixel", "vtracer-pixel"),
    ("Open • Logo 1×", "open-logo"),
    ("Open • Logo 4×", "open-grid4-logo"),
]
FOCUS = {
    "p129-b007": ("Mola e contornos adjacentes", (494, 350, 661, 457)),
    "0020": ("Miolo das hachuras", (531, 188, 718, 310)),
}


def draw_case(case):
    reference_dir = HERE.parent / "results" / case
    folder = HERE / "results" / case
    width, height = Image.open(reference_dir / "source.png").size
    title, focus = FOCUS[case]
    focus4 = tuple(v*4 for v in focus)
    pad, gap, tw = 20, 12, 290
    th = round(tw*height/width)
    fh = round(tw*(focus[3]-focus[1])/(focus[2]-focus[0]))
    total_width = 2*pad+4*tw+3*gap
    total_height = 150+th+fh
    sheet = Image.new("RGB", (total_width,total_height), "#f2f5f8")
    draw = ImageDraw.Draw(sheet)
    heading = ImageFont.truetype("DejaVuSans-Bold.ttf", 20)
    label = ImageFont.truetype("DejaVuSans.ttf", 15)
    draw.text((pad, 16), f"Recorte {case}", font=heading, fill="#1e3550")
    draw.text((pad, 87+th), f"{title} · diferenças na máscara a 4× em destaque",
              font=label, fill="#1e3550")
    draw.text((pad, total_height-27), "Vermelho: tinta acrescentada     Azul: tinta removida",
              font=label, fill="#1e3550")

    ref_crop = None
    for i, (name, profile) in enumerate(PANELS):
        svg = (reference_dir if not i else folder) / f"{profile}.svg"
        art = render(svg, (width, height), 4)
        scaled = art.resize((tw, th), Image.Resampling.LANCZOS)
        x = pad+i*(tw+gap)
        draw.text((x, 53), name, font=label, fill="#1e3550")
        sheet.paste(scaled, (x, 75))
        crop = art.crop(focus4)
        mask = np.asarray(crop) < 128
        if ref_crop is None:
            ref_crop = mask
        shown = np.array(crop.convert("RGB"))
        shown[mask & ~ref_crop] = (222,35,47)
        shown[~mask & ref_crop] = (0,124,187)
        zoom = Image.fromarray(shown).resize((tw,fh), Image.Resampling.BOX)
        sheet.paste(zoom, (x, 113+th))
    sheet.save(folder/"comparison.png", optimize=True)



def draw_editables():
    case = "p129-b007"
    folder = HERE / "results" / case
    settings = json.loads((folder / "isolated.json").read_text())
    marks = settings["open_grid4_logo_native_replacements"]["approved"]
    base = render(folder / "hybrid-open-grid4-native.svg", (780,576), 1).convert("RGB")
    pad = 21
    head = 73
    sheet = Image.new("RGB", (base.width+2*pad, base.height+head+pad), "#f2f5f8")
    sheet.paste(base, (pad, head))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("DejaVuSans-Bold.ttf", 20)
    small = ImageFont.truetype("DejaVuSans.ttf", 15)
    draw.text((pad, 15), f"p129-b007 · {len(marks)} retângulos editáveis", font=font, fill="#1e3550")
    draw.text((pad, 45), "As caixas azuis são marcas de inspeção e ficam fora do SVG entregue.",
              font=small, fill="#1e3550")
    for rect in marks:
        x, y, w, h = [float(rect[k])*.25 for k in ("x", "y", "width", "height")]
        draw.rectangle((pad+x-1,head+y-1,pad+x+w,head+y+h), outline="#00659b")
    sheet.save(folder / "editables.png", optimize=True)

if __name__ == "__main__":
    for case in CASES:
        draw_case(case)
    draw_editables()

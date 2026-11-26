"""Make a fixed comparison sheet from the published SVGs and frozen raster."""
import argparse
import io
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont


def draw_preview(folder, refined=False):
    raster = Image.open(folder / "source.png").convert("RGB")
    width, height = raster.size
    suffix = "-refined" if refined else ""
    metrics = json.loads((folder / f"metrics{suffix}.json").read_text())
    title_font = ImageFont.truetype("DejaVuSans-Bold.ttf", 19)
    label_font = ImageFont.truetype("DejaVuSans.ttf", 16)
    thumb_width = min(570, width)
    thumb_height = round(thumb_width * height / width)
    gap, padding, header = 22, 24, 58
    sheet = Image.new("RGB", (padding * 2 + 2 * thumb_width + gap,
                             header + 2 * (thumb_height + 42) + padding), "#f0f4f7")
    draw = ImageDraw.Draw(sheet)
    draw.text((padding, 19), f"Recorte {folder.name}", font=title_font, fill="#172e43")
    deep_label = "Deep Vectorization • rodada curta em CPU" if refined else "Deep Vectorization • propostas brutas"
    panels = (("Raster original", None), ("Potrace em grade 4×", "potrace-grid4.svg"),
              (deep_label, f"deep-proposals{suffix}.svg"),
              ("Híbrido • alterações de geometria destacadas", f"hybrid{suffix}.svg"))
    for index, (name, filename) in enumerate(panels):
        if filename is None:
            art = raster
        else:
            result = subprocess.run(["rsvg-convert", "-b", "white", "-w", str(width),
                                     "-h", str(height), str(folder / filename)],
                                    capture_output=True, check=True)
            art = Image.open(io.BytesIO(result.stdout)).convert("RGB")
        x = padding + (index % 2) * (thumb_width + gap)
        y = header + (index // 2) * (thumb_height + 42)
        if filename == f"hybrid{suffix}.svg":
            count = sum(metrics["applied"].values())
            name = (f"Híbrido • {count} substituições"
                    if count else "Híbrido • contornos mantidos")
        draw.text((x, y), name, font=label_font, fill="#172e43")
        sheet.paste(art.resize((thumb_width, thumb_height), Image.Resampling.LANCZOS),
                    (x, y+28))
        if filename == f"hybrid{suffix}.svg" and metrics["applied"]:
            for mark in metrics["selected_locally"]:
                left, top, w, h = mark["view"]
                sx, sy = thumb_width / width, thumb_height / height
                draw.rectangle((x + left*sx, y+28 + top*sy,
                                x + (left+w)*sx, y+28 + (top+h)*sy),
                               outline="#007b9e", width=2)
    sheet.save(folder / f"comparison{suffix}.png", optimize=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--refined", action="store_true")
    args = parser.parse_args()
    suffix = "-refined" if args.refined else ""
    for case in sorted(args.directory.glob("*/")):
        if (case / f"metrics{suffix}.json").is_file():
            draw_preview(case, args.refined)

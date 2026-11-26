"""Generate original multicolor logo probes at two sampling resolutions."""
import io
from pathlib import Path
import subprocess

from PIL import Image

ROOT = Path(__file__).resolve().parent
DESIGNS = {
    "compass": (
        '<rect x="5" y="5" width="90" height="90" rx="24" fill="#123554"/>'
        '<circle cx="50" cy="50" r="34" fill="#eaf3ef"/>'
        '<path d="M68 25 56 56 25 70 44 43Z" fill="#ef643d"/>'
        '<path d="m68 25-12 31-12-13Z" fill="#31a49d"/>'
        '<circle cx="50" cy="50" r="4" fill="#123554"/>'
    ),
    "ribbon": (
        '<rect width="100" height="100" fill="#fff8ee"/>'
        '<path d="M13 17h54l20 20-32 46H22l27-45H13Z" fill="#743ca6"/>'
        '<path d="m49 38 18-21 20 20-23 33Z" fill="#ed8c38"/>'
        '<path d="m13 17 19 21H13z" fill="#cf3f71"/>'
        '<path d="M10 89h79" stroke="#342a47" stroke-width="2" stroke-linecap="round"/>'
    ),
    "droplets": (
        '<defs><linearGradient id="g"><stop stop-color="#5027af"/>'
        '<stop offset="1" stop-color="#37bfff"/></linearGradient></defs>'
        '<path d="M48 9C32 33 17 45 17 62a31 31 0 0 0 62 0C79 45 65 32 48 9Z" fill="url(#g)"/>'
        '<circle cx="66" cy="56" r="21" fill="#facb39" fill-opacity=".65"/>'
        '<circle cx="35" cy="71" r="9" fill="#fff" fill-opacity=".7"/>'
    ),
    "transit": (
        '<rect width="100" height="100" rx="12" fill="#f3f2e9"/>'
        '<path d="M14 83V46Q14 31 29 31h56" fill="none" stroke="#00656a" stroke-width="10"/>'
        '<path d="M35 86V53q0-12 12-12h22q15 0 15-15V13" fill="none" stroke="#cf772a" stroke-width="8"/>'
        '<path d="M23 79h38q15 0 15-15V49" fill="none" stroke="#273973" stroke-width="5"/>'
        '<circle cx="61" cy="41" r="6" fill="#fff" stroke="#273973" stroke-width="2"/>'
    ),
}

for name, body in DESIGNS.items():
    master = ROOT / "masters" / f"{name}.svg"
    master.parent.mkdir(exist_ok=True)
    master.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100">{body}</svg>\n')
    for size, method in [(128, "direct"), (512, "lanczos")]:
        rendered = size if method == "direct" else size * 2
        png = subprocess.check_output(["rsvg-convert", "-w", str(rendered), "-h", str(rendered), master])
        image = Image.open(io.BytesIO(png)).convert("RGBA")
        if rendered != size:
            image = image.resize((size, size), Image.Resampling.LANCZOS)
        target = ROOT / "inputs" / f"{name}-{size}-{method}.png"
        target.parent.mkdir(exist_ok=True)
        image.save(target)

# Exercise the fallback when Inkvec pads artwork touching a transparent canvas edge.
edge = ROOT / "masters" / "edge-stroke.svg"
edge.write_text(
    '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128">'
    '<path d="M0 21H80Q110 21 110 51v49" stroke="#183b5e" stroke-width="10" fill="none"/>'
    '<circle cx="30" cy="74" r="17" fill="#f39035"/></svg>\n'
)
target = ROOT / "inputs" / "edge-stroke-128-direct.png"
target.write_bytes(subprocess.check_output(["rsvg-convert", edge]))

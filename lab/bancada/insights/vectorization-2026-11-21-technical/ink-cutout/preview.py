"""Create an inspection image of the same technical features across the engines."""
import json
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from run import CASES, HERE
from bench import render
from features import render_gray, tag

PANELS = [
    ("Potrace • referência 4×", "potrace-grid4"),
    ("Inkvec • original", "inkvec-original"),
    ("Trazor Cutout • original", "trazor-cutout-original"),
]
FOCUS = {
    "p129-b007": [("Mola", (494, 350, 661, 457)),
                  ("Primeira chamada da esquerda", (233, 128, 361, 177))],
    "0020": [("Hachuras", (531, 188, 718, 310))],
}


def preview(case):
    old = HERE.parent / "results" / case
    folder = HERE / "results" / case
    width,height = Image.open(old/"source.png").size
    pad,gap,panel = 22,12,335
    overview = round(panel*height/width)
    y = 61+overview+25
    rows = []
    for title,(x0,y0,x1,y1) in FOCUS[case]:
        row_height = round(panel*(y1-y0)/(x1-x0))
        rows.append((title, [4*v for v in (x0,y0,x1,y1)], y, row_height))
        y += row_height+50
    canvas = Image.new("RGB", (2*pad+3*panel+2*gap, y+5), "#f2f5f8")
    draw = ImageDraw.Draw(canvas)
    heading = ImageFont.truetype("DejaVuSans-Bold.ttf", 19)
    label = ImageFont.truetype("DejaVuSans.ttf", 14)
    draw.text((pad, 12), case, font=heading, fill="#17334b")
    for title,_,top,_ in rows:
        draw.text((pad,top-3), f"{title} · diferenças em 4×", font=label, fill="#17334b")
    draw.text((pad,y-16), "Vermelho indica tinta acrescentada. Azul indica tinta removida.",
              font=label, fill="#17334b")
    expected = []
    for i,(label_text,stem) in enumerate(PANELS):
        x = pad+i*(panel+gap)
        draw.text((x,40), label_text, font=label, fill="#17334b")
        art = render((old if i == 0 else folder)/f"{stem}.svg", (width,height), 4)
        canvas.paste(art.resize((panel,overview), Image.Resampling.LANCZOS), (x,61))
        for j,(_,area,top,row_height) in enumerate(rows):
            crop = art.crop(area)
            mask = np.asarray(crop) < 128
            color = np.array(crop.convert("RGB"))
            if i == 0:
                expected.append(mask)
            color[mask & ~expected[j]] = [222,35,47]
            color[~mask & expected[j]] = [0,122,190]
            canvas.paste(Image.fromarray(color).resize((panel,row_height),Image.Resampling.BOX),
                         (x,top+20))
    canvas.save(folder/"comparison.png", optimize=True)



def callout_preview():
    folder = HERE / "results/p129-b007"
    metrics = json.loads((folder/"features.json").read_text())["guarded_callout"]
    if not metrics["accepted"]:
        return
    panel, gap, pad = 298, 13, 20
    view = (253, 125, 97, 55)
    width = 2*pad+3*panel+2*gap
    height = 64+round(panel*view[3]/view[2])+32
    image = Image.new("RGB", (width,height), "#f2f5f8")
    draw = ImageDraw.Draw(image)
    bold = ImageFont.truetype("DejaVuSans-Bold.ttf", 19)
    label = ImageFont.truetype("DejaVuSans.ttf", 14)
    draw.text((pad, 12), "p129-b007 · primeira linha de chamada à esquerda", font=bold, fill="#17334b")
    master = ET.parse(HERE.parent/"results/p129-b007/potrace-grid4.svg").getroot()
    assembled = ET.parse(folder/"hybrid-trazor-callout.svg").getroot()
    x0, y0, w0, h0 = view
    focus = np.s_[y0*4:(y0+h0)*4, x0*4:(x0+w0)*4]
    def crop_of(root):
        return render_gray(root, (0,0,780,576), 4)[focus]
    art = crop_of(assembled)
    target = assembled.find(f"./{tag('g')}[@id='chamada-esquerda-1-trecho']")
    target[0].set("y", str(int(target[0].get("y"))+2))
    labels = [
        ("Potrace 4×", crop_of(master)),
        ("Trecho preenchido selecionável", art),
        ("Teste de edição · deslocado 2 px", crop_of(assembled)),
    ]
    for column,(label_text, gray) in enumerate(labels):
        left = pad+column*(panel+gap)
        draw.text((left, 42), label_text, font=label, fill="#17334b")
        picture = Image.fromarray(gray).resize((panel,round(panel*view[3]/view[2])),Image.Resampling.BOX)
        image.paste(picture, (left,64))
        if column:
            x,y,w,h = metrics["clip"]
            factor = panel/view[2]
            draw.rectangle((left+(x-view[0])*factor, 64+(y-view[1])*factor,
                            left+(x+w-view[0])*factor,64+(y+h-view[1])*factor),
                           outline="#00659b", width=2)
    draw.text((pad,height-22), "Caixa azul marca o limite do clipe no SVG.", font=label, fill="#17334b")
    image.save(folder/"callout-preview.png", optimize=True)


if __name__ == "__main__":
    for case in CASES:
        preview(case)
    callout_preview()

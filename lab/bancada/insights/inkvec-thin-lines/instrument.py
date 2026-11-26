"""Add observation points to a disposable copy of Inkvec 0.3.1."""
import argparse
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("checkout", type=Path)
path = parser.parse_args().checkout / "crates/inkvec-trace/src/lib.rs"
code = path.read_text()
start = code.index("pub fn trace_color_full_with_alpha(")
finish = code.index('    sw.mark("split");', start)
body = code[start:finish]

def insert(body, after, addition):
    if body.count(after) != 1:
        raise ValueError(f"expected exactly one stage marker: {after}")
    return body.replace(after, after+"\n"+addition)

for marker, stage in [("    let mut labels = color::label_image_ids(&rgb, &ids, &pal);", "01-labels"),
                      ('    sw.mark("despeckle");', "02-despeckle"),
                      ('    sw.mark("blend_absorb");', "03-blends")]:
    body = insert(body, marker, f'    thin_dump("{stage}", &labels, &pal, &[], img.width, img.height);')
for marker, stage in [('    sw.mark("merge_bands");',"04-gradient-merge"),('    sw.mark("carve");',"05-carve")]:
    body = insert(body, marker,
                  f'    thin_dump("{stage}", &labels, &pal, &fills_by_label, img.width, img.height);')
helper = '''
fn thin_dump(name: &str, labels: &[u16], pal: &color::Palette,
             fills: &[gradient::FillFit], w: usize, h: usize) {
    let Some(dir) = inkvec_core::env::path("INKVEC_THIN_STAGES") else { return };
    let mut out = format!("P6\\n{w} {h}\\n255\\n").into_bytes();
    let mut ids = Vec::with_capacity(labels.len() * 2);
    for (i, &label) in labels.iter().enumerate() {
        ids.extend_from_slice(&label.to_le_bytes());
        let idx = label as usize;
        let c = match fills.get(idx) {
            Some(fill) => fill.model.color_at((i % w) as f64 + 0.5, (i / w) as f64 + 0.5),
            None => pal.rgb[idx],
        };
        out.extend(c.map(|v| (v.clamp(0.0, 1.0) * 255.0).round() as u8));
    }
    std::fs::write(dir.join(format!("{name}.ppm")), out).unwrap();
    std::fs::write(dir.join(format!("{name}.u16")), ids).unwrap();
}

'''
path.write_text(code[:start]+body+code[finish:]+helper)

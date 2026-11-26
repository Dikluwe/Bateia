"""Install an opt-in palette experiment in a disposable Inkvec checkout."""
import argparse
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("checkout", type=Path)
path = parser.parse_args().checkout / "crates/inkvec-trace/src/color/mdl.rs"
code = path.read_text()
anchor = "    let mut colors = walk.colors;"
assert code.count(anchor) == 1
rule = """    // Experiment for a tight palette: two neighboring paper tones should not
    // exhaust the budget when the raster contains a well-supported dark mode.
    // OKLab L and chroma are normalized. The floor uses mode population, not
    // inferred line shape. Use the ordinary acceptance checks on the candidate.
    if inkvec_core::env::flag("INKVEC_EXPERIMENT_DARK_INK")
        && max_colors == 2
        && walk.colors.len() == 2
        && walk.colors.iter().all(|c| c.l >= 0.80)
        && (walk.colors[0].l - walk.colors[1].l).abs() <= 0.10
        && modes.iter().filter(|(_, _, c)| c.a.hypot(c.b) > 0.035)
            .map(|(n, _, _)| *n as f32).sum::<f32>() <= total_px * 0.01
    {
        if let Some(&(_, _, dark)) = modes.iter().find(|&&(n, _, c)| {
            c.l <= 0.45 && c.a.hypot(c.b) <= 0.035 && n as f32 >= total_px * 0.01
                && walk.accepts(n, c)
        }) {
            walk.colors[1] = dark;
        }
    }
"""
path.write_text(code.replace(anchor,rule+anchor))

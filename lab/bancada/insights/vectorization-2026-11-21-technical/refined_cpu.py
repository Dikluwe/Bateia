"""Run the archived upstream optimization and merging with CPU compatibility."""
import argparse
import os
from pathlib import Path
import sys
import types

import numpy as np
import torch

from predict import verify_weights

parser = argparse.ArgumentParser()
parser.add_argument("kind", choices=["line", "curve"])
parser.add_argument("upstream", type=Path)
parser.add_argument("weights", type=Path)
parser.add_argument("source", type=Path)
parser.add_argument("output", type=Path)
parser.add_argument("--iterations", type=int, default=40)
parser.add_argument("--before-merge", action="store_true", help="Curves only")
args = parser.parse_args()
verify_weights(args.weights)

upstream = args.upstream.resolve()
sys.path.insert(0, str(upstream))
torch.set_num_threads(4)
torch.manual_seed(0)
np.random.seed(0)
os.environ["MPLBACKEND"] = "Agg"

# Compatibilidade dos módulos do protótipo com NumPy 1.26 em CPU.
np.bool = np.bool_
np.int = int
np.float = float

module = types.ModuleType("run_pipeline")
source = (upstream / "run_pipeline.py").read_text()
source = source.replace(".cuda().float()", ".to(device).float()")
source = source.replace("(image_tensor.shape[1], image_tensor.shape[2])",
                        "(image_tensor.shape[-2], image_tensor.shape[-1])")
source = source.replace("torch.load(options.model_path)", "torch.load(options.model_path, map_location=device, weights_only=True)")
source = source.replace("optimization_iters_n=options.diff_render_it)", "optimization_iters_n=options.diff_render_it, device=device)")
if args.before_merge and args.kind == "curve":
    source = source.replace("curve_merging(options, vector_image_from_optimization=optim_vector_image)",
                            "optim_vector_image")
exec(compile(source, str(upstream / "run_pipeline.py"), "exec"), module.__dict__)

args.output.mkdir(parents=True, exist_ok=True)
kind_pattern = "*blocks3*" if args.kind == "line" else "*blocks1*"
model_spec = next((upstream / "vectorization/models/specs").glob(kind_pattern))
sys.argv = [sys.argv[0], "--primitive_type", args.kind,
            "--data_dir", str(args.source.parent) + "/", "--image_name", args.source.name,
            "--output_dir", str(args.output) + "/", "--model_path", str(args.weights / f"{args.kind}s.weights"),
            "--json_path", str(model_spec), "--overlap", "16", "--diff_render_it", str(args.iterations)]
options = module.parse_args()
options.gpu = []
safe_types = [np.core.multiarray.scalar, np.dtype, type(np.dtype(np.float32)),
              type(np.dtype(np.float64)), type(np.dtype(np.int64))]
with torch.serialization.safe_globals(safe_types):
    result = module.main(options)
if args.kind == "line":
    np.save(args.output / "lines.npy", result[0], allow_pickle=False)

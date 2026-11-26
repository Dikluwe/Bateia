"""Run the official Deep Vectorization networks on CPU, before refinement."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
import torch

WEIGHT_HASHES = {
    "lines": "c92f62f1d6582efe9f51df8d991d6a561a424a46051be2f1b54d9fd326b9363e",
    "curves": "bac97280f52fa049e9f7f6a03dbc6921f2e67709b505a7139a7768f88038dc26",
}


def predict(model, gray):
    # Match the upstream 64px patch preprocessing: inverted luminance and
    # normalized coordinates only where the patch contains non-white pixels.
    tiles = []
    locations = []
    padded = np.pad(gray, 16, constant_values=255)
    for y in range(0, gray.shape[0] + 1, 48):
        for x in range(0, gray.shape[1] + 1, 48):
            tile = padded[y:y+64, x:x+64]
            tile = np.pad(tile, [(0, 64-tile.shape[0]), (0, 64-tile.shape[1])],
                          constant_values=255)
            if np.count_nonzero(tile < 180) >= 5:
                tiles.append(tile)
                locations.append((x-16, y-16))
    channel = 1 - np.stack(tiles).astype(np.float32) / 255
    axis = np.arange(1, 65, dtype=np.float32) / 64
    mask = channel > 0
    features = torch.from_numpy(np.stack((channel, mask * axis[None, :],
                                          mask * axis[:, None]), axis=1))
    with torch.inference_mode():
        output = torch.cat([model(batch, 10) for batch in features.split(16)]).numpy()
    proposals = []
    for (x, y), predictions in zip(locations, output, strict=True):
        for primitive in predictions:
            if not np.isfinite(primitive).all() or primitive[-1] < .5:
                continue
            coordinates = primitive[:-2].astype(float) * 64
            coordinates[::2] += x
            coordinates[1::2] += y
            proposals.append({
                "coordinates": coordinates.tolist(),
                "width": float(primitive[-2]) * 64,
                "confidence": float(primitive[-1]),
            })
    return {"tiles": len(tiles), "proposals": proposals}


def verify_weights(folder):
    for kind, expected in WEIGHT_HASHES.items():
        with (folder / f"{kind}.weights").open("rb") as weights_file:
            if hashlib.file_digest(weights_file, "sha256").hexdigest() != expected:
                raise ValueError(f"unexpected SHA-256 for {kind} checkpoint")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("weights", type=Path)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--white-paper", action="store_true")
    args = parser.parse_args()
    verify_weights(args.weights)
    sys.path.insert(0, str(args.upstream.resolve()))
    from vectorization import load_model
    from compare import otsu

    torch.set_num_threads(4)
    specs = args.upstream / "vectorization/models/specs"
    for kind, pattern in (("lines", "*blocks3*"), ("curves", "*blocks1*")):
        model = load_model(next(specs.glob(pattern)))
        # The legacy checkpoint includes NumPy scalar training statistics.
        safe_types = [np.core.multiarray.scalar, np.dtype, type(np.dtype(np.float32)),
                      type(np.dtype(np.float64)), type(np.dtype(np.int64))]
        with torch.serialization.safe_globals(safe_types):
            checkpoint = torch.load(args.weights / f"{kind}.weights", map_location="cpu",
                                    weights_only=True)
        state = {
            key.replace("hidden.transformer", "hidden.decoder.transformer", 1)
            if key.startswith("hidden.transformer") else key: value
            for key, value in checkpoint["model_state_dict"].items()
        }
        model.load_state_dict(state, strict=True)
        model.eval()
        for image in sorted(args.directory.glob("*/source.png")):
            gray = np.asarray(Image.open(image).convert("L"))
            if args.white_paper:
                gray = np.where(gray > otsu(gray), 255, gray).astype(np.uint8)
            result = predict(model, gray)
            suffix = "-white-paper" if args.white_paper else ""
            (image.parent / f"{kind}{suffix}.json").write_text(json.dumps(result, indent=2) + "\n")
            print(image.parent.name, kind, result["tiles"], len(result["proposals"]), flush=True)


if __name__ == "__main__":
    main()

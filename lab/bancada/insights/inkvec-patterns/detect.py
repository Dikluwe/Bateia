"""Conservative periodic-fill experiment for grayscale raster windows."""
from dataclasses import dataclass
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image
from scipy import ndimage, optimize


@dataclass
class Candidate:
    kind: str
    geometry: dict
    cell: str
    width: float
    height: float
    transform: str = ""

    def svg(self, shape, foreground, background):
        h, w = shape
        transform = f' patternTransform="{self.transform}"' if self.transform else ""
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">'
            f'<defs><pattern id="repeat" patternUnits="userSpaceOnUse" '
            f'width="{self.width:.6g}" height="{self.height:.6g}"{transform}>'
            f'<g fill="#{foreground:02x}{foreground:02x}{foreground:02x}">{self.cell}</g>'
            f'</pattern></defs><rect width="{w}" height="{h}" '
            f'fill="#{background:02x}{background:02x}{background:02x}"/>'
            f'<rect width="{w}" height="{h}" fill="url(#repeat)"/></svg>'
        )


def split_ink(gray):
    counts = np.bincount(gray.ravel(), minlength=256)
    quota = counts.cumsum()
    brightness = (counts * np.arange(256)).cumsum()
    numerator = (brightness[-1] * quota / quota[-1] - brightness) ** 2
    denom = quota * (quota[-1] - quota)
    variance = np.divide(numerator, denom, out=np.zeros_like(numerator), where=denom > 0)
    return int(variance.argmax())


def overlap(a, b):
    union = np.count_nonzero(a | b)
    return np.count_nonzero(a & b) / union if union else 1.0


def projected_cdf(t, a, b):
    """CDF of the projected area of a square pixel centered on zero."""
    largest, smallest = max(abs(a), abs(b)), min(abs(a), abs(b))
    if smallest < 1e-6:
        return np.clip(t/largest+.5, 0, 1)
    z = np.clip(t+(largest+smallest)/2, 0, largest+smallest)
    return (z*z - np.maximum(z-largest, 0)**2 -
            np.maximum(z-smallest, 0)**2)/(2*largest*smallest)


def refine_band(gray, sx, sy, w, h, params):
    def error(values):
        fx, fy, start, span = values
        u, v = fx/w, fy/h
        center = (fx*sx + fy*sy - start - span/2 + .5) % 1 - .5
        coverage = projected_cdf(span/2-center, u, v) - projected_cdf(-span/2-center, u, v)
        return coverage-gray

    fx, fy, start, span = params
    return optimize.least_squares(error, params, bounds=(
        [fx-.32, fy-.32, start-.15, max(.01, span-.15)],
        [fx+.32, fy+.32, start+.15, min(.99, span+.15)]), max_nfev=35).x


def line_candidates(mask, gray, foreground, background):
    h, w = mask.shape
    signal = mask - mask.mean()
    spectrum = abs(np.fft.rfft2(signal * np.outer(np.hanning(h), np.hanning(w))))
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.rfftfreq(w)[None, :]
    length = np.hypot(fy, fx)
    peaks = spectrum == ndimage.maximum_filter(spectrum, size=3, mode="wrap")
    eligible = peaks & (length <= .30) & (np.hypot(fy*h, fx*w) >= 2.65)
    indices = np.flatnonzero(eligible)
    indices = indices[np.argsort(spectrum.ravel()[indices])[-6:][::-1]]
    y, x = np.indices((h, w), dtype=float)
    x += .5
    y += .5
    # Use a fixed random subset to refine continuous frequencies on large inputs.
    sample = np.random.default_rng(42).choice(h*w, min(h*w, 10000), replace=False)
    sx, sy, weights = x.ravel()[sample]/w, y.ravel()[sample]/h, signal.ravel()[sample]
    coverage = np.clip((background-gray.ravel()[sample].astype(float))/(background-foreground), 0, 1)

    def energy(freq):
        phase = 2*np.pi*(freq[0]*sx + freq[1]*sy)
        return -(np.sum(weights*np.cos(phase))**2 + np.sum(weights*np.sin(phase))**2)

    for index in indices:
        row, col = np.unravel_index(index, spectrum.shape)
        center = [fx[0, col]*w, fy[row, 0]*h]
        bounds = [(value-.85, value+.85) for value in center]
        fit = optimize.minimize(energy, center, method="L-BFGS-B", bounds=bounds)
        u, v = fit.x / [w, h]
        norm = np.hypot(u, v)
        if norm < 1e-6 or norm > .30 or np.hypot(u*w, v*h) < 1.65:
            continue
        # Learn a single band in the circular phase profile.
        phase = (x*u + y*v) % 1
        bins = np.minimum((phase*64).astype(int), 63)
        population = np.bincount(bins.ravel(), minlength=64)
        ink = np.bincount(bins.ravel(), weights=mask.ravel(), minlength=64)
        if not population.any():
            continue
        # Score all contiguous intervals using the number of ink and background pixels.
        sums = np.r_[0, np.cumsum(np.tile(2*ink-population, 2))]
        starts = np.arange(64)[:, None]
        widths = np.arange(3, 61)[None, :]
        start, span = np.unravel_index(np.argmax(sums[starts+widths]-sums[starts]), (64, 58))
        span += 3
        fx_refined, fy_refined, start, span = refine_band(
            coverage, sx, sy, w, h, [fit.x[0], fit.x[1], start/64, span/64])
        start %= 1
        u, v = fx_refined/w, fy_refined/h
        period = float(1/np.hypot(u,v))
        actual_angle = float(np.degrees(np.arctan2(v, u)))
        angle = (actual_angle+90) % 180 - 90
        intervals = [(start, min(start+span, 1))]
        if start+span > 1:
            intervals.append((0, start+span-1))
        cell = "".join(f'<rect x="{lo*period:.6g}" width="{(hi-lo)*period:.6g}" height="32"/>'
                       for lo, hi in intervals)
        kind = "stripes" if abs(angle) < 8 or abs(angle) > 82 else "hatching"
        yield Candidate(kind, {"period": period, "normal_degrees": angle,
                               "phase_start": start, "duty": span},
                        cell, period, 32, f"rotate({actual_angle:.6g})")


def axis_periods(mask):
    scores = [
        (shift, overlap(mask[shift:], mask[:-shift]))
        for shift in range(3, min(48, mask.shape[0]//2)+1)
    ]
    if not scores:
        return []
    best = max(score for _, score in scores)
    return [shift for shift, score in scores if score >= max(.72, best-.035)][:4]


def dot_candidates(mask, gray, foreground, background):
    y, x = np.indices(mask.shape)
    for dy in axis_periods(mask):
        for dx in axis_periods(mask.T):
            bin_ids = ((y % dy)*dx + x % dx).ravel()
            population = np.bincount(bin_ids)
            ink = np.bincount(bin_ids, weights=mask.ravel())
            cell = (2*ink > population).reshape(dy, dx)
            empty_rows, empty_cols = ~cell.any(axis=1), ~cell.any(axis=0)
            if not (empty_rows.any() and empty_cols.any() and cell.sum() >= 4):
                continue
            shifted = np.roll(cell, (-empty_rows.argmax(), -empty_cols.argmax()), axis=(0, 1))
            if ndimage.label(shifted)[1] != 1:
                continue
            if not (cell[0].any() or cell[-1].any() or cell[:,0].any() or cell[:,-1].any()):
                weights = np.clip((background-gray.astype(float))/(background-foreground), 0, 1)
                averaged = np.bincount(bin_ids, weights=weights.ravel()) / population
                yy, xx = np.indices((dy, dx), dtype=float)
                def moments(coords):
                    center = float(np.average(coords+.5, weights=averaged.reshape(dy, dx)))
                    variance = np.average((coords+.5-center)**2, weights=averaged.reshape(dy, dx))
                    return center, 2*np.sqrt(max(.01, variance-1/12))
                cx, rx = moments(xx)
                cy, ry = moments(yy)
                ellipse = f'<ellipse cx="{cx:.6g}" cy="{cy:.6g}" rx="{rx:.6g}" ry="{ry:.6g}"/>'
                yield Candidate("dot-grid", {"width": dx, "height": dy, "motif": "ellipse"},
                                ellipse, dx, dy)
            coords = []
            for row, line in enumerate(cell):
                edges = np.flatnonzero(np.diff(np.r_[False, line, False]))
                coords.extend(f'M{lo} {row}h{hi-lo}v1H{lo}z' for lo, hi in zip(edges[::2], edges[1::2]))
            yield Candidate("dot-grid", {"width": dx, "height": dy},
                            '<path d="' + "".join(coords) + '"/>', dx, dy)


def render(svg, output, scale=1):
    subprocess.run(["rsvg-convert", "--background-color=white", "--zoom", str(scale),
                    "-o", str(output), str(svg)], check=True, capture_output=True)
    return np.asarray(Image.open(output).convert("L"))


def score(gray, predicted, cutoff):
    return {"iou": overlap(gray <= cutoff, predicted <= cutoff),
            "mae": float(np.abs(gray.astype(float)-predicted).mean())}


def detect(gray, work: Path):
    cutoff = split_ink(gray)
    mask = gray <= cutoff
    best = None
    if not .025 <= mask.mean() <= .85 or min(gray.shape) < 12:
        return cutoff, best
    foreground, background = (int(np.median(gray[mask])), int(np.median(gray[~mask])))
    cutoff = (foreground+background)//2
    mask = gray <= cutoff
    if background-foreground < 40:
        return cutoff, best
    svg, png = work/"candidate.svg", work/"candidate.png"
    candidates = (*line_candidates(mask, gray, foreground, background),
                  *dot_candidates(mask, gray, foreground, background))
    def rank(record):
        return ((1, -record["mae"], -record["bytes"]) if record["iou"] >= .94
                else (0, record["iou"], -record["mae"]))
    for candidate in candidates:
        content = candidate.svg(gray.shape, foreground, background)
        svg.write_text(content)
        metrics = score(gray, render(svg, png), cutoff)
        record = {"kind": candidate.kind, **candidate.geometry, **metrics, "bytes": len(content)}
        if best is None or rank(record) > rank(best[0]):
            best = record, content
    return cutoff, best

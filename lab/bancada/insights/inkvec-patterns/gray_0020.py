"""Fit grayscale hatch edges and compose editable bands into the complete 0020 SVG."""
import argparse
import hashlib
import json
from pathlib import Path
import re

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from detect import line_candidates, render, score, split_ink
from track_hatches import TECH, runs, track

ROOT = TECH.parent / "ink-cutout" / "results" / "0020"
SOURCE_HASH = "d36e977a1e2f2355e8d31d77ac57d2ed6292484ce06a5ea723d1c91a594bfe37"
BASELINES = {
    "inkvec-gray": ("inkvec-original.svg", "451b2cf659fe9ed8dfc339932fb7317c33830fcdc1f693b10d33c43a3b4010ca"),
    "inkvec-otsu": ("inkvec-otsu.svg", "9f799bb0932360d3564fd24b9f9965067f26d80b2fc7b284de0a59a766cf61a9"),
}
# Conservative inside of the hatched body. The annotated boundary is a search
# constraint. Visible ink running along the silhouette is left to the baseline.
BODY = [(10,309),(101,272),(209,249),(313,222),(415,208),(522,157),
        (734,157),(850,212),(940,233),(1031,352),(1031,374),(10,374)]
TOLERANCES = {"gray":.065, "gray-compact":.25, "gray-coarse":.45}
PROBES = (535,570,600,645,675,710)
BOOTSTRAP = (530,154,717,376)


def checked(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected hash for {path}")
    return path


def learn(gray, mask):
    x0,y0,x1,y1 = BOOTSTRAP
    local = gray[y0:y1,x0:x1]
    ink = mask[y0:y1,x0:x1]
    proposals = line_candidates(ink, local, int(np.median(local[ink])), int(np.median(local[~ink])))
    horizontal = [p.geometry for p in proposals if abs(p.geometry["normal_degrees"]) >= 88]
    candidates = [t for p in horizontal if (t:=track(ink,p["period"],p["normal_degrees"]))]
    best = max(candidates, key=lambda t:t["ink_share"])
    return np.array([s+y0 for s,_ in best["bands"]]), best["period_normal"]


def discover(mask, seeds, period):
    h,w = mask.shape
    body = Image.new("1",(w,h))
    ImageDraw.Draw(body).polygon(BODY,fill=1)
    inside = np.asarray(body)
    marks = []
    crossing = np.zeros_like(mask)
    for x in range(w):
        for top,bottom in runs(mask[:,x] & inside[:,x]):
            if bottom-top > .65*period:
                crossing[top:bottom,x] = True
            else:
                marks.append((x,top,bottom))
    crossing = ndimage.maximum_filter(crossing,size=(7,5))
    bands = [dict() for _ in seeds]
    for x,top,bottom in marks:
        i = int(np.argmin(abs(seeds-(top+bottom)/2)))
        if abs(seeds[i]-(top+bottom)/2) > .43*period:
            continue
        if i in (0,len(seeds)-1):
            edge = seeds[i] + (-period/2 if i==0 else period/2)
        floor = int(np.ceil((seeds[i-1]+seeds[i])/2 if i else edge))
        ceil = int(np.ceil((seeds[i]+seeds[i+1])/2 if i+1<len(seeds) else edge))
        lo,hi = max(floor,top-2),min(ceil,bottom+2)
        if top<=lo or bottom>=hi or not inside[lo:hi,x].all() or crossing[lo:hi,x].any():
            continue
        if np.count_nonzero(mask[lo:hi,x]) != bottom-top:
            continue
        bands[i][x] = (top,bottom,lo,hi)
    return bands


def contiguous(band):
    groups = []
    for x in sorted(band):
        if not groups or x != groups[-1][-1]+1:
            groups.append([])
        groups[-1].append(x)
    return [np.array(group) for group in groups if len(group)>=6]


def fit_edges(gray, x, top, bottom, lo, hi, black, paper):
    """Fit pixel coverage to intensities in native, horizontal cross sections."""
    rows = top[None,:] + np.arange(-2,7)[:,None]
    limits = (rows>=lo)&(rows<hi)
    gray_patch = gray[rows,x]
    shifts = np.arange(-.8,.801,.1)
    upper = top[None,:]+shifts[:,None]
    lower = bottom[None,:]+shifts[:,None]
    coverage = np.clip(
        np.minimum(rows[None,None,:,:]+1,lower[None,:,None,:]) -
        np.maximum(rows[None,None,:,:],upper[:,None,None,:]),0,1)
    error = (paper-(paper-black)*coverage-gray_patch)**2
    error = (error*limits).sum(axis=2) + .005*(shifts[:,None,None]**2+shifts[None,:,None]**2)
    first,last = np.unravel_index(error.reshape(len(shifts)**2,-1).argmin(axis=0),(len(shifts),len(shifts)))
    return upper[first,np.arange(len(x))],lower[last,np.arange(len(x))]


def compressed_points(x,y,tolerance):
    # Remove points whose vertical error is below the tolerance.
    keep = {0,len(x)-1}
    stack = [(0,len(x)-1)]
    while stack:
        start,stop = stack.pop()
        if stop<=start+1:
            continue
        ii = np.arange(start+1,stop)
        line = y[start]+(y[stop]-y[start])*(x[ii]-x[start])/(x[stop]-x[start])
        distance = abs(y[ii]-line)
        j = int(distance.argmax())
        if distance[j]>tolerance:
            index = int(ii[j])
            keep.add(index)
            stack.extend([(start,index),(index,stop)])
    return list(zip(x[sorted(keep)],y[sorted(keep)]))


def path_polygon(xs, top, bottom, tolerance):
    x = np.r_[xs[0],xs+.5,xs[-1]+1]
    top = np.r_[top[0],top,top[-1]]
    bottom = np.r_[bottom[0],bottom,bottom[-1]]
    coords = compressed_points(x,top,tolerance) + compressed_points(x,bottom,tolerance)[::-1]
    return "M" + " ".join(f"{u:g},{v:.2f}" for u,v in coords) + "z"


def rectangles(x, top, bottom):
    changes = np.flatnonzero(np.r_[True,(np.diff(top)!=0)|(np.diff(bottom)!=0),True])
    return "".join(f"M{x[a]} {top[a]}h{b-a}v{bottom[a]-top[a]}H{x[a]}z"
                   for a,b in zip(changes[:-1],changes[1:],strict=True))


def compose(gray, base, bands):
    h,w = gray.shape
    footprints = np.zeros_like(gray,bool)
    pieces = {name:[] for name in ("integer", *TOLERANCES)}
    backgrounds = []
    scopes = []
    for i,band in enumerate(bands,1):
        segments = {name:[] for name in pieces}
        xs_kept = []
        all_top, all_bottom = [], []
        # Use one robust median for the paper and dark end of each band.
        points = tuple(band.items())
        paper_levels = [v for x,(t,b,lo,hi) in points for v in (*gray[lo:t,x],*gray[b:hi,x])]
        dark_levels = [v for x,(t,b,_,_) in points for v in gray[t:b,x]]
        paper = int(np.percentile(paper_levels, 75))
        black = int(np.percentile(dark_levels, 25))
        for x in contiguous(band):
            top,bottom,lo,hi = np.array([band[k] for k in x]).T
            top_f,bottom_f = fit_edges(gray,x,top,bottom,lo,hi,black,paper)
            for a,b,k in zip(lo,hi,x,strict=True):
                assert not footprints[a:b,k].any()
                footprints[a:b,k] = True
            # The clear patch is shared between ablation and fitted variant.
            backgrounds.append(f'<path fill="rgb({paper},{paper},{paper})" d="{rectangles(x,lo,hi)}"/>')
            segments["integer"].append(rectangles(x,top,bottom))
            for name,tolerance in TOLERANCES.items():
                segments[name].append(path_polygon(x,top_f,bottom_f,tolerance))
            xs_kept.extend(map(int,x))
            all_top.extend((top_f-top).tolist())
            all_bottom.extend((bottom_f-bottom).tolist())
        assert xs_kept
        scopes.append({"band": i, "columns": len(xs_kept), "min_x": min(xs_kept), "max_x": max(xs_kept),
                       "mean_abs_top_shift": float(np.mean(abs(np.array(all_top)))),
                       "mean_abs_bottom_shift": float(np.mean(abs(np.array(all_bottom))))})
        for mode in pieces:
            pieces[mode].append(f'<path id="faixa-cinza-{i}" fill="rgb({black},{black},{black})" d="{"".join(segments[mode])}"/>')
    root = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">'
    background = '<g id="papel-reposto">' + "".join(backgrounds) + "</g>"
    # Nested source SVG preserves Inkvec's original viewBox, in particular its half-pixel offset.
    return {name: root+base+background+'<g id="hachuras-editaveis">'+''.join(paths)+'</g></svg>'
            for name,paths in pieces.items()},footprints,scopes


def evaluate(gray, mask, cutoff, art, footprints, out):
    y0,y1 = 164,371
    reference = [runs(mask[y0:y1,x]) for x in PROBES]
    results = {}
    base_raster = render(art["inkvec-gray"],out/"inkvec-gray.png")
    for name,svg in art.items():
        raster = render(svg,out/f"{name}.png")
        record = score(gray,raster,cutoff) | {"bytes":svg.stat().st_size}
        record["patch"] = score(gray[footprints],raster[footprints],cutoff)
        record["central_window"] = score(gray[y0:y1,530:717],raster[y0:y1,530:717],cutoff)
        intervals = [runs(raster[y0:y1,x]<=cutoff) for x in PROBES]
        record["probe_counts"] = [len(items) for items in intervals]
        record["probe_exact"] = sum(a==b for a,b in zip(intervals,reference,strict=True))
        if not name.startswith("inkvec-"):
            record["changed_outside_patch"] = int(np.count_nonzero((raster!=base_raster)&~footprints))
            assert not record["changed_outside_patch"]
        results[name] = record

    # At 4x neither fit is judged against a guessed subpixel ground truth.
    original4 = render(art["inkvec-gray"],out/"inkvec-gray-4x.png",4)
    fp4 = footprints.repeat(4,0).repeat(4,1)
    for name in ("integer", *TOLERANCES):
        fitted4 = render(art[name],out/f"{name}-4x.png",4)
        results[name]["changed_outside_patch_4x"] = int(np.count_nonzero((fitted4!=original4)&~fp4))
        assert not results[name]["changed_outside_patch_4x"]
    fitted = art["gray"].read_text()
    changed,n = re.subn(r'<path id="faixa-cinza-14"', '<path id="faixa-cinza-14" transform="translate(0 1)"', fitted)
    assert n==1
    edited_svg = out/"gray-edit.svg"
    edited_svg.write_text(changed)
    old = np.asarray(Image.open(out/"gray.png").convert("L"))
    edited = render(edited_svg,out/"gray-edit.png")
    path = re.search(r'<path id="faixa-cinza-14"[^>]*/>', fitted).group()
    isolated_svg = out/"isolated-probe.svg"
    header = f'<svg xmlns="http://www.w3.org/2000/svg" width="{gray.shape[1]}" height="{gray.shape[0]}">'
    isolated_svg.write_text(header+path+"</svg>")
    support = render(isolated_svg,out/"isolated-probe.png")<255
    support[1:] |= support[:-1].copy()
    diff = old!=edited
    assert diff.any() and not (diff&~support).any()
    results["gray"]["edit_changed_pixels"] = int(diff.sum())
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    out = parser.parse_args().output
    out.mkdir(parents=True,exist_ok=True)
    source = checked(TECH/"0020"/"source.png",SOURCE_HASH)
    gray = np.asarray(Image.open(source).convert("L"))
    cutoff = split_ink(gray)
    mask = gray<=cutoff
    art = {name:checked(ROOT/file,digest) for name,(file,digest) in BASELINES.items()}
    seeds,period = learn(gray,mask)
    assert len(seeds)==27
    bands = discover(mask,seeds,period)
    svgs,footprints,scopes = compose(gray,art["inkvec-gray"].read_text(),bands)
    for name,content in svgs.items():
        dest = out/f"{name}.svg"
        dest.write_text(content)
        art[name] = dest
    results = evaluate(gray,mask,cutoff,art,footprints,out)
    report = {"source_sha256":SOURCE_HASH,"inkvec_baselines":BASELINES,"body":BODY,"bootstrap":BOOTSTRAP,
              "cutoff":cutoff,"period":period,"band_centers":seeds.tolist(),"bands":scopes,
              "patch_pixels":int(footprints.sum()),"pixels":int(gray.size),
              "tolerances":TOLERANCES,"measurements":results}
    (out/"metrics.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(results,indent=2))


if __name__ == "__main__":
    main()

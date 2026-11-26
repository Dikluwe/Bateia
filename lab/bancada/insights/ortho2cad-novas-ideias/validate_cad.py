"""Interpret a restricted subset of generated CadQuery without executing model Python."""
import argparse
import ast
import json
import math
import operator
from pathlib import Path
import re

import cadquery as cq

OPS = dict(add=operator.add, sub=operator.sub, mult=operator.mul, div=operator.truediv,
           uadd=operator.pos, usub=operator.neg)
METHODS = set("""box rect circle ellipse cylinder polygon hole lineTo hLine vLine
 moveTo polyline close extrude cutThruAll cutBlind cut union intersect
 faces edges vertices workplane translate rotate center pushPoints
 fillet chamfer slot2D radiusArc spline threePointArc revolve wire
 mirrorX mirrorY add transformed toPending combine shells""".split())
PLANES = {"XY","XZ","YZ","front","back","left","right","top","bottom"}


class Unsupported(ValueError):
    pass


def interpret(tree):
    names = {}
    max_calls = 70
    calls = 0

    def value(node):
        nonlocal calls
        if isinstance(node, ast.Constant) and type(node.value) in (int,float,str,bool,type(None)):
            v=node.value
            if type(v) in (int,float) and (not math.isfinite(v) or abs(v)>100000):
                raise Unsupported("numeric literal outside the evaluation budget")
            if type(v) is str and len(v)>80:
                raise Unsupported("string too long")
            return v
        if isinstance(node,(ast.List,ast.Tuple)) and len(node.elts)<=140:
            result=[value(n) for n in node.elts]
            return tuple(result) if isinstance(node,ast.Tuple) else result
        if isinstance(node,ast.Name):
            if node.id not in names:
                raise Unsupported("undefined name: "+node.id)
            return names[node.id]
        if isinstance(node,(ast.UnaryOp,ast.BinOp)):
            key=type(node.op).__name__.lower()
            args=(value(node.operand),) if isinstance(node,ast.UnaryOp) else (value(node.left),value(node.right))
            if key in OPS and all(type(x) in (int,float) for x in args):
                v=OPS[key](*args)
                if math.isfinite(v) and abs(v)<=100000:
                    return v
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute):
            fn=node.func.attr
            if fn not in METHODS|{"Workplane","Plane","Vector"} or calls>=max_calls or any(k.arg is None for k in node.keywords):
                raise Unsupported("unsupported or excessive geometry calls: "+fn)
            calls+=1
            args=[value(a) for a in node.args]
            kwargs={k.arg:value(k.value) for k in node.keywords}
            host=node.func.value
            if isinstance(host,ast.Name) and host.id=="cq":
                if fn=="Vector" and len(args) in (2,3) and all(type(a) in (float,int) for a in args) and not kwargs:
                    return cq.Vector(*args)
                if fn=="Plane" and len(args) in (1,2,3) and all(isinstance(a,cq.Vector) for a in args) and not kwargs:
                    return cq.Plane(*args)
                if fn=="Workplane" and (not args or isinstance(args[0],cq.Plane)
                                        or isinstance(args[0],str) and args[0] in PLANES):
                    return cq.Workplane(*args,**kwargs)
                raise Unsupported("unsupported CadQuery constructor")
            obj=value(host)
            if fn in METHODS and isinstance(obj,cq.Workplane):
                return getattr(obj,fn)(*args,**kwargs)
        raise Unsupported("unsupported expression: "+type(node).__name__)

    for line in tree.body:
        if isinstance(line,ast.Import) and [(n.name,n.asname) for n in line.names]==[("cadquery","cq")]:
            continue
        if isinstance(line,ast.Assign) and len(line.targets)==1 and isinstance(line.targets[0],ast.Name):
            name=line.targets[0].id
            if name=="cq" or name.startswith("_"):
                raise Unsupported("reserved name")
            names[name]=value(line.value)
            continue
        raise Unsupported("unsupported statement: "+type(line).__name__)
    model=names.get("result",names.get("solid"))
    if not isinstance(model,cq.Workplane):
        raise Unsupported("No CadQuery Workplane named result or solid")
    return model


def measure(model):
    solids=model.solids().vals()
    if not solids or not all(s.isValid() for s in solids):
        raise Unsupported("No valid solid")
    box=cq.Compound.makeCompound(solids).BoundingBox()
    dims=[box.xlen,box.ylen,box.zlen]
    volume=sum(s.Volume() for s in solids)
    if min(dims)<=0 or volume<=0:
        raise Unsupported("Degenerate volume")
    return dict(solid_count=len(solids),bounding_box=dims,volume=volume,
                volume_fraction=volume/math.prod(dims),normalized_dimensions=[v/max(dims) for v in sorted(dims)])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    rows={}
    for f in sorted(args.output.glob("*.txt")):
        text=f.read_text()
        match=re.search(r"```(?:python|py)?[ \t]*\n(.*?)```",text,re.S|re.I)
        code=match.group(1) if match else text
        try:
            model=interpret(ast.parse(code))
            row=measure(model)
            cq.exporters.export(model,str(f.with_suffix(".step")))
            cq.exporters.export(model,str(f.with_suffix(".svg")),opt={
                "width":360,"height":300,"marginLeft":18,"marginTop":18,"showAxes":False,"showHidden":False})
        except Exception as e:
            row={"status":"unvalidated","reason":f"{type(e).__name__}: {e}"}
        rows[f.stem]=row
        print(f.stem,row,flush=True)
    (args.output/"validation.json").write_text(json.dumps(rows,indent=2)+"\n")


if __name__=="__main__":
    main()

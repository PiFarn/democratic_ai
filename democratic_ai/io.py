# democratic_ai/io.py

# democratic_ai/io.py
from __future__ import annotations
import json
from typing import Any

from .core import (
    Arrow,
    Cocone,
    CompositiveGraph,
    Cone,
    Functor,
    Object,
    SetModel,
    Sketch,
)


def _encode_val(v: Any) -> Any:
    if isinstance(v, tuple):
        return {"__tuple__": [_encode_val(x) for x in v]}
    return v


def _decode_val(v: Any) -> Any:
    if isinstance(v, dict) and "__tuple__" in v:
        return tuple(_decode_val(x) for x in v["__tuple__"])
    return v


def sketch_to_dict(sketch: Sketch) -> dict[str, Any]:
    """Sérialise une Sketch (objets, flèches, compositions, cônes, cocônes) en dictionnaire JSON-compatible."""
    def serialize_graph(g: CompositiveGraph) -> dict[str, Any]:
        return {
            "objects": [_encode_val(o.value) for o in g.objects],
            "arrows": [
                {"dom": _encode_val(a.dom.value), "value": _encode_val(a.value), "cod": _encode_val(a.cod.value)}
                for a in g.arrows
            ],
            "composables": [
                [
                    {"dom": _encode_val(a1.dom.value), "value": _encode_val(a1.value), "cod": _encode_val(a1.cod.value)},
                    {"dom": _encode_val(a2.dom.value), "value": _encode_val(a2.value), "cod": _encode_val(a2.cod.value)},
                    _encode_val(g.compose(a1, a2).value),
                ]
                for a1, a2 in g.composables
            ],
        }

    def serialize_functor(fn: Functor) -> dict[str, Any]:
        return {
            "dom": serialize_graph(fn.dom),
            "obj_map": [[_encode_val(k.value), _encode_val(v.value)] for k, v in fn.obj_map.items()],
            "arr_map": [
                [
                    {"dom": _encode_val(k.dom.value), "value": _encode_val(k.value), "cod": _encode_val(k.cod.value)},
                    {"dom": _encode_val(v.dom.value), "value": _encode_val(v.value), "cod": _encode_val(v.cod.value)},
                ]
                for k, v in fn.arr_map.items()
            ],
        }

    return {
        "graph": serialize_graph(sketch),
        "cones": [
            {
                "summit": _encode_val(c.summit.value),
                "base": serialize_functor(c.base),
                "projections": [
                    [
                        _encode_val(k.value),
                        {"dom": _encode_val(v.dom.value), "value": _encode_val(v.value), "cod": _encode_val(v.cod.value)},
                    ]
                    for k, v in c.projections.items()
                ],
            }
            for c in sketch.cones
        ],
        "cocones": [
            {
                "summit": _encode_val(cc.summit.value),
                "base": serialize_functor(cc.base),
                "injections": [
                    [
                        _encode_val(k.value),
                        {"dom": _encode_val(v.dom.value), "value": _encode_val(v.value), "cod": _encode_val(v.cod.value)},
                    ]
                    for k, v in cc.injections.items()
                ],
            }
            for cc in sketch.cocones
        ],
    }


def sketch_from_dict(data: dict[str, Any]) -> Sketch:
    """Reconstruit une Sketch à partir d'un dictionnaire désérialisé."""
    def parse_arrow(d: dict[str, Any]) -> Arrow:
        return Arrow(Object(_decode_val(d["dom"])), _decode_val(d["value"]), Object(_decode_val(d["cod"])))

    def parse_graph(gdata: dict[str, Any]) -> CompositiveGraph:
        objs = {Object(_decode_val(v)) for v in gdata["objects"]}
        arrs = {parse_arrow(ad) for ad in gdata["arrows"]}
        comp_table: dict[tuple[Any, Any], Any] = {}
        pairs = []
        for a1d, a2d, res_v in gdata["composables"]:
            a1, a2 = parse_arrow(a1d), parse_arrow(a2d)
            comp_table[(a1.value, a2.value)] = _decode_val(res_v)
            pairs.append((a1, a2))

        def comp_fn(v1: Any, v2: Any) -> Any:
            return comp_table[(v1, v2)]

        return CompositiveGraph(objs, arrs, composition=comp_fn, composable_pairs=pairs)

    base_g = parse_graph(data["graph"])
    sketch = Sketch(base_g.objects, base_g.arrows, base_g.composables, composition=base_g.composition)

    def parse_functor(fdata: dict[str, Any]) -> Functor:
        dom_g = parse_graph(fdata["dom"])
        omap = {Object(_decode_val(k)): Object(_decode_val(v)) for k, v in fdata["obj_map"]}
        amap = {parse_arrow(k): parse_arrow(v) for k, v in fdata["arr_map"]}
        return Functor(dom_g, sketch, omap, amap)

    cones = []
    for cd in data.get("cones", []):
        projs = {Object(_decode_val(k)): parse_arrow(v) for k, v in cd["projections"]}
        cones.append(Cone(Object(_decode_val(cd["summit"])), parse_functor(cd["base"]), projs))

    cocones = []
    for ccd in data.get("cocones", []):
        injs = {Object(_decode_val(k)): parse_arrow(v) for k, v in ccd["injections"]}
        cocones.append(Cocone(Object(_decode_val(ccd["summit"])), parse_functor(ccd["base"]), injs))

    sketch.cones = tuple(cones)
    sketch.cocones = tuple(cocones)
    return sketch


def save_sketch_json(sketch: Sketch, path: str) -> str:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(sketch_to_dict(sketch), f, indent=2, ensure_ascii=False)
    return path


def load_sketch_json(path: str) -> Sketch:
    with open(path, "r", encoding="utf-8") as f:
        return sketch_from_dict(json.load(f))


def save_model_json(model: SetModel, path: str) -> str:
    payload = {
        "sketch": sketch_to_dict(model.sketch),
        "sets": [[_encode_val(o.value), [_encode_val(x) for x in el]] for o, el in model.sets.items()],
        "funcs": [
            [
                {"dom": _encode_val(a.dom.value), "value": _encode_val(a.value), "cod": _encode_val(a.cod.value)},
                [[_encode_val(k), _encode_val(v)] for k, v in f_map.items()],
            ]
            for a, f_map in model.funcs.items()
        ],
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    return path


def load_model_json(path: str) -> SetModel:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    sketch = sketch_from_dict(data["sketch"])
    sets = {Object(_decode_val(o)): tuple(_decode_val(x) for x in el) for o, el in data["sets"]}
    funcs = {}
    for ad, pairs in data["funcs"]:
        arr = Arrow(Object(_decode_val(ad["dom"])), _decode_val(ad["value"]), Object(_decode_val(ad["cod"])))
        funcs[arr] = {_decode_val(k): _decode_val(v) for k, v in pairs}
    return SetModel(sketch, sets, funcs)


def save_functor_json(functor: Functor, path: str) -> str:
    """Sauvegarde un foncteur de schémas F : S -> T (domaine, codomaine et tables de correspondance) en JSON."""
    if not isinstance(functor.dom, Sketch) or not isinstance(functor.cod, Sketch):
        raise ValueError("Le domaine et le codomaine du foncteur doivent être des Sketch.")

    payload = {
        "dom": sketch_to_dict(functor.dom),
        "cod": sketch_to_dict(functor.cod),
        "obj_map": [[_encode_val(k.value), _encode_val(v.value)] for k, v in functor.obj_map.items()],
        "arr_map": [
            [
                {"dom": _encode_val(k.dom.value), "value": _encode_val(k.value), "cod": _encode_val(k.cod.value)},
                {"dom": _encode_val(v.dom.value), "value": _encode_val(v.value), "cod": _encode_val(v.cod.value)},
            ]
            for k, v in functor.arr_map.items()
        ],
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    return path


def load_functor_json(path: str) -> Functor:
    """Charge un foncteur de schémas F : S -> T depuis un fichier JSON."""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    dom_sketch = sketch_from_dict(data["dom"])
    cod_sketch = sketch_from_dict(data["cod"])
    omap = {Object(_decode_val(k)): Object(_decode_val(v)) for k, v in data["obj_map"]}
    amap = {
        Arrow(Object(_decode_val(k["dom"])), _decode_val(k["value"]), Object(_decode_val(k["cod"]))):
        Arrow(Object(_decode_val(v["dom"])), _decode_val(v["value"]), Object(_decode_val(v["cod"])))
        for k, v in data["arr_map"]
    }
    return Functor(dom_sketch, cod_sketch, omap, amap)

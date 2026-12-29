from __future__ import annotations
import ctypes
from pathlib import Path
import shutil
import subprocess

_DIR = Path(__file__).resolve().parent
_SRC = _DIR / "graph_sat.cpp"
_SO = _DIR / "libgraph_sat.so"

def compile_cpp_accelerator() -> bool:
    """Compile le noyau C++17 en bibliothèque partagée si g++ ou clang++ est disponible."""
    cxx = shutil.which("g++") or shutil.which("clang++")
    if not cxx or not _SRC.exists():
        return False
    res = subprocess.run(
        [cxx, "-O3", "-shared", "-fPIC", "-std=c++17", str(_SRC), "-o", str(_SO)],
        capture_output=True,
        text=True,
    )
    return res.returncode == 0 and _SO.exists()

def _load_lib() -> ctypes.CDLL | None:
    if not _SO.exists():
        compile_cpp_accelerator()
    if not _SO.exists():
        return None
    lib = ctypes.CDLL(str(_SO))
    int_p = ctypes.POINTER(ctypes.c_int32)
    lib.saturate_path_congruence.argtypes = [
        ctypes.c_int32, int_p, int_p, int_p, ctypes.c_int32,
        int_p, int_p, int_p, ctypes.c_int32, int_p,
    ]
    lib.saturate_path_congruence.restype = None
    return lib

_LIB = _load_lib()

def is_cpp_accel_available() -> bool:
    return _LIB is not None

def fast_saturate_paths(
    path_lengths: list[int],
    eq_pairs: list[tuple[int, int]],
    concats: list[tuple[int, int, int]],
) -> list[int]:
    """Calcule les classes d'équivalence de chemins via C++ (ou repli Python pur)."""
    n = len(path_lengths)
    if _LIB is None:
        parent = list(range(n))
        def find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        def unite(a: int, b: int) -> bool:
            ra, rb = find(a), find(b)
            if ra == rb:
                return False
            if (path_lengths[rb], rb) < (path_lengths[ra], ra):
                parent[ra] = rb
            else:
                parent[rb] = ra
            return True
        for a, b in eq_pairs:
            unite(a, b)
        changed = True
        while changed:
            changed = False
            seen: dict[tuple[int, int], int] = {}
            for l, r, res in concats:
                key = (find(l), find(r))
                if key in seen:
                    if unite(res, seen[key]):
                        changed = True
                else:
                    seen[key] = res
        return [find(i) for i in range(n)]

    c_len = (ctypes.c_int32 * n)(*path_lengths)
    m = len(eq_pairs)
    c_lhs = (ctypes.c_int32 * max(1, m))(*[p[0] for p in eq_pairs]) if m else (ctypes.c_int32 * 1)(0)
    c_rhs = (ctypes.c_int32 * max(1, m))(*[p[1] for p in eq_pairs]) if m else (ctypes.c_int32 * 1)(0)
    k = len(concats)
    c_cl = (ctypes.c_int32 * max(1, k))(*[c[0] for c in concats]) if k else (ctypes.c_int32 * 1)(0)
    c_cr = (ctypes.c_int32 * max(1, k))(*[c[1] for c in concats]) if k else (ctypes.c_int32 * 1)(0)
    c_cres = (ctypes.c_int32 * max(1, k))(*[c[2] for c in concats]) if k else (ctypes.c_int32 * 1)(0)
    c_out = (ctypes.c_int32 * n)()

    _LIB.saturate_path_congruence(n, c_len, c_lhs, c_rhs, m, c_cl, c_cr, c_cres, k, c_out)
    return list(c_out)

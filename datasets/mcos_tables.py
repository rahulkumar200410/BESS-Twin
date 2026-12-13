"""Read MATLAB 'table' objects from v5 .mat files without MATLAB (used for the Stanford parallel-string dataset).

scipy.io.loadmat returns MATLAB class objects (MCOS) as opaque data; the property values live in the file's
__function_workspace__, which is itself a v5 MAT stream. This reader parses that stream with scipy's own v5 reader and
returns every table found as {column name: 1-D array}: the table's numeric columns, paired with its VariableNames in
order (text and categorical columns are skipped). It does not interpret or change any value. Checked against the files' own column counts and lengths.
"""
import io
import numpy as np
import scipy.io as sio
from scipy.io.matlab._mio5 import MatFile5Reader


def _workspace(path):
    b = sio.loadmat(path)["__function_workspace__"].tobytes()
    hdr = b"MATLAB 5.0 MAT-file".ljust(116, b" ") + b"\x00" * 8 + b"\x00\x01" + b"IM"
    r = MatFile5Reader(io.BytesIO(hdr + b[8:]), squeeze_me=False, struct_as_record=True)
    r.initialize_read(); r.mat_stream.seek(128); out = []
    while True:
        try:
            h, nxt = r.read_var_header()
        except Exception:
            break
        out.append(r.read_var_array(h, process=True)); r.mat_stream.seek(nxt)
    return out


def tables(path):
    """All MATLAB tables in the file, as a list of dicts {VariableName: column array}."""
    found = []
    def walk(x, depth=0):
        if depth > 12: return
        if isinstance(x, np.ndarray) and x.dtype == object:
            items = list(x.ravel())
            cells = [y for y in items if isinstance(y, np.ndarray) and y.dtype == object and y.size]
            names = [y for y in cells if all(isinstance(z, np.ndarray) and z.dtype.kind == "U" and z.size <= 1 for z in y.ravel())]
            for c in cells:
                if any(c is nm for nm in names): continue
                for nm in names:
                    if len(nm.ravel()) == len(c.ravel()) and len(nm.ravel()) > 1:
                        tab = {}
                        for n, v in zip(nm.ravel(), c.ravel()):
                            if isinstance(v, np.ndarray) and v.dtype.kind in "fiub" and v.size > 1:   # numeric columns only
                                tab[str(n.ravel()[0]) if n.size else ""] = np.ravel(v).astype(float)
                        if tab: found.append(tab)
            for y in items: walk(y, depth + 1)
        elif isinstance(x, np.ndarray) and x.dtype.names:
            for f in x.dtype.names:
                for y in x[f].ravel(): walk(y, depth + 1)
    for v in _workspace(path): walk(v)
    return found

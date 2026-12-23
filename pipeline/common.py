"""Shared by every pipeline stage: projection, tiles, the packed file format."""
import os, json, gzip, math, pickle, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
RAW = os.path.join(ROOT, 'raw'); STAGE = os.path.join(RAW, 'stage'); OUT = os.path.join(ROOT, 'public', 'world')
os.makedirs(STAGE, exist_ok=True); os.makedirs(OUT, exist_ok=True)
# x = metres east, z = metres SOUTH of the origin, y = metres up (NAVD88). Same axes as three.js.
LON0, LAT0 = -122.4376, 37.7700
_p = math.radians(LAT0)
KX = 111412.84 * math.cos(_p) - 93.5 * math.cos(3 * _p); KZ = 111132.92 - 559.82 * math.cos(2 * _p) + 1.175 * math.cos(4 * _p)
def project(lon, lat): return (np.asarray(lon) - LON0) * KX, -(np.asarray(lat) - LAT0) * KZ
def unproject(x, z): return LON0 + np.asarray(x) / KX, LAT0 - np.asarray(z) / KZ
T = 256.0                 # tile size, metres. Tile (i, j) covers x in [i*T, (i+1)*T), z in [j*T, (j+1)*T)
I0, I1, J0, J1 = -30, 30, -28, 30   # tiles that exist at all
CELL = 4.0                # height grid spacing; 64 cells a tile
SEA = 0.6                 # height of the water
def stage(name, make):
    """Caches make()'s result in raw/stage; delete the file to redo it."""
    p = os.path.join(STAGE, name + '.pkl')
    if os.path.exists(p):
        with open(p, 'rb') as f: return pickle.load(f)
    t = time.time(); v = make()
    with open(p + '.part', 'wb') as f: pickle.dump(v, f, protocol=5)
    os.replace(p + '.part', p); print(f'[{name}] {time.time()-t:.0f}s', flush=True); return v
TYPES = {'uint8': 1, 'int8': 1, 'uint16': 2, 'int16': 2, 'uint32': 4, 'int32': 4, 'float32': 4}
def pack(path, meta, arrays):
    """One gzip file: u32 length of JSON, JSON {meta, arrays:{name:[type, byteOffset, count]}}, then the arrays, 4-byte aligned."""
    toc, blobs, off = {}, [], 0
    for k, a in arrays.items():
        a = np.ascontiguousarray(a); assert a.dtype.name in TYPES, (k, a.dtype)
        b = a.tobytes(); toc[k] = [a.dtype.name, off, int(a.size)]; b += b'\0' * (-len(b) % 4); blobs.append(b); off += len(b)
    head = json.dumps({'meta': meta, 'arrays': toc}, separators=(',', ':')).encode(); head += b' ' * (-(len(head)) % 4)
    data = gzip.compress(len(head).to_bytes(4, 'little') + head + b''.join(blobs), 9, mtime=0)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f: f.write(data)
    return len(data)
def unpack(path):
    d = gzip.decompress(open(path, 'rb').read()); n = int.from_bytes(d[:4], 'little'); h = json.loads(d[4:4+n])
    return h['meta'], {k: np.frombuffer(d, t, c, 4 + n + o) for k, (t, o, c) in h['arrays'].items()}

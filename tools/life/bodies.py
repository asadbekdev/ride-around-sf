"""Bodies in the poses of the crowd's clips, for tools/life/make.py to lay blankets on and to measure: .venv/bin/python tools/life/bodies.py shots/life/bodies.npz
Reads public/people/crowd.bin as features/people/gpu.ts does. Prints where hands, feet and seats are."""
import sys, os, numpy as np; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'pipeline'))
from common import unpack
meta, a = unpack('public/people/crowd.bin'); nv = len(a['part'])
def steps(b, k, n, m): z = b[k * 2 * n:(k * 2 + 1) * n].astype(np.int64) | b[(k * 2 + 1) * n:(k * 2 + 2) * n].astype(np.int64) << 8; return np.cumsum(z >> 1 ^ -(z & 1)) / m
pos = np.stack([steps(a['pos'], k, nv, 8191) for k in range(3)], 1); bone = a['bone'].reshape(-1, 4); wgt = a['wgt'].reshape(-1, 4) / 255.; move = {}; o = 0
for n, r in meta['rigs'].items(): c = r['cols'] * r['bones'] * 7; move[n] = np.cumsum(a['move'][o:o + c].reshape(r['bones'], 7, r['cols']).astype(np.int64), 2).astype(np.int16) / 32767.; o += c
def matrix(rig, col):
    m = move[rig][:, :, int(col)]; q = m[:, :4] / np.linalg.norm(m[:, :4], axis=1, keepdims=True); x, y, z, w = q.T; R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]).transpose(2, 0, 1); return R, m[:, 4:] * 4
def body(name, lod, clip, t=0.):
    row = next(q for q in meta['table'] if q[0] == name and q[1] == lod); _, _, v0, n, i0, ni, *b = row; P = np.array(b[:3]) + pos[v0:v0 + n] * np.array(b[3:]); rig = meta['figures'][name]['rig']; c = meta['rigs'][rig]['clips'][clip]; R, T = matrix(rig, c[0] + t * c[1]); B, W = bone[v0:v0 + n], wgt[v0:v0 + n]; W = np.concatenate([W[:, :3], 1 - W[:, :3].sum(1, keepdims=True)], 1) if lod == 0 else np.pad(W[:, :2] / W[:, :2].sum(1, keepdims=True), ((0, 0), (0, 2))); Q = np.einsum('vk,vkij,vj->vi', W, R[B], P) + np.einsum('vk,vki->vi', W, T[B])
    ix = []; top = 0; z = a['idx']; half = len(z) // 2
    for k in range(i0, i0 + ni): i = top - (int(z[k]) | int(z[half + k]) << 8); ix.append(i); top += i == top
    F = np.array(ix).reshape(-1, 3) - (v0 if min(ix) >= v0 else 0); p = a['part'][v0:v0 + n]; return Q, F[((p == 0) | (p > 7))[F].all(1)]        # without the bags and phones that are only sometimes there
def joint(rig, name, clip, t=0.):
    r = meta['rigs'][rig]; b = r['names'].index(name); c = r['clips'][clip]; R, T = matrix(rig, c[0] + t * c[1]); return R[b] @ np.array(r['joints'][b]) + T[b]
if __name__ == '__main__':
    out = {}
    for rig, name in (('m', 'Male_Adult_10'), ('f', 'Female_Adult_07')):
        for clip in ('sitwall', 'sitwall2', 'sleep', 'sit', 'crouch', 'push 0', 'kneeltalk', 'talk'):
            P, F = body(name, 1, clip); out[f'{rig}_{clip}_P'] = P; out[f'{rig}_{clip}_F'] = F; print(rig, clip, 'box', P.min(0).round(2), P.max(0).round(2), *(f"{j} {joint(rig, j, clip).round(2)}" for j in ('Pelvis', 'L Hand', 'R Hand', 'L Calf', 'L Foot', 'Head') if j in meta['rigs'][rig]['names']))
        P, F = body(name, 1, 'sit'); m = (np.abs(P[:, 0]) < .12) & (P[:, 2] < .1) & (P[:, 2] > -.2); print('seat', P[m, 1].min().round(3))
    np.savez(sys.argv[1], **out)

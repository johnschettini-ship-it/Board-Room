"""Trial build (spike): the crew's 13x20 pixel sprites as 3D-printable figures, in two styles.

A: pixel figure. Each pixel is a 2.5 mm cube; each row of the body rounds off in depth.
B: rounded toy. The same figure, subdivided and smoothed (Taubin), colours kept per face.

Input: out/crew.json from dump-sprites.ts (the sprites as the office draws them).
Output in out/: a lineup of all six in both styles, Zorya's turnaround (front, 3/4,
side, back) in both styles, and single-colour STLs of Zorya for a test print.
See README.md in this folder.
"""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw
import trimesh

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out') + os.sep
OUT_C = (0x14, 0x18, 0x26)          # the sprites' outline colour (also the pupils)
VOX_MM = 2.5                         # one pixel = 2.5 mm

# The body's own shape (SPR.down), painted at (1, 3) in the 13x20 sprite.
SPR_DOWN = ['...........', '...........', '...ooooo...', '..obbbbbo..', '.obbbbbbbo.', '.obbbbbbbo.', '.obbbbbbbo.',
            '.okbbbbbko.', '.obbbmbbbo.', '.oblllllbo.', '.oblllllbo.', '.obbbbbbbo.', '..oBBBBBo..', '...ooooo...']
BODY = np.zeros((20, 13), bool)
for r, row in enumerate(SPR_DOWN):
    for c, ch in enumerate(row):
        if ch != '.': BODY[3 + r, 1 + c] = True


def load(px):
    a = np.array(px, np.uint8).reshape(20, 13, 4)
    return a[..., :3].astype(int), a[..., 3] > 0


def classify(rgb, op):
    """Outline pixels: the dark colour where the body's own shape has its outline ('o'), or outside the body
    (arms, feet, hats). Dark pixels inside the body are the pupils and stay."""
    dark = np.all(rgb == OUT_C, axis=2) & op
    edge = np.zeros_like(op)
    for y in range(20):
        for x in range(13):
            if not dark[y, x]: continue
            r, c = y - 3, x - 1
            ch = SPR_DOWN[r][c] if 0 <= r < 14 and 0 <= c < 11 else '.'
            if ch in 'o.': edge[y, x] = True
    return edge


def body_colour(rgb, op, edge):
    cols = [tuple(rgb[y, x]) for y in range(20) for x in range(13) if BODY[y, x] and op[y, x] and not edge[y, x]]
    vals, counts = np.unique(np.array(cols), axis=0, return_counts=True)
    return tuple(int(v) for v in vals[counts.argmax()])


def darken(c, f=0.78):
    return tuple(int(v * f) for v in c)


def runs(mask_row):
    out, x = [], 0
    while x < 13:
        if not mask_row[x]: x += 1; continue
        a = x
        while x < 13 and mask_row[x]: x += 1
        out.append((a, x - 1))
    return out


def voxelize(rgb, op):
    """A colour grid [z(up), y(depth, front=0), x]: each part's rows round off in depth."""
    edge = classify(rgb, op)
    base = body_colour(rgb, op, edge)
    D = 11
    mid = D // 2
    rows = [y for y in range(20) if op[y].any()]
    top, bottom = rows[0], rows[-1]
    H = bottom - top + 1
    vol = np.zeros((H, D, 13), bool)
    col = np.zeros((H, D, 13, 3), int)
    def fill_of(y, x):
        if BODY[y, x]: return base
        for dy, dx in ((-1, 0), (0, -1), (0, 1), (1, 0)):
            yy, xx = y + dy, x + dx
            if 0 <= yy < 20 and 0 <= xx < 13 and op[yy, xx] and not edge[yy, xx] and not BODY[yy, xx]: return tuple(rgb[yy, xx])
        return base
    for y in range(top, bottom + 1):
        for part in (BODY[y] & op[y], ~BODY[y] & op[y]):
            for a, b in runs(part):
                c, r = (a + b) / 2, (b - a) / 2 + 0.5
                body = BODY[y, a]
                touches = (a > 0 and BODY[y, a - 1]) or (b < 12 and BODY[y, b + 1])
                for xx in range(a, b + 1):
                    t = (xx - c) / r
                    h = int(round(r * 0.82 * math.sqrt(max(0.0, 1 - t * t))))
                    if not body and (touches or y >= 15): h = max(h, 1)   # arms, ear cups and feet get some depth
                    h = min(h, mid)
                    z = bottom - y
                    own = tuple(rgb[y, xx])
                    fill = fill_of(y, xx) if edge[y, xx] else own
                    for d in range(mid - h, mid + h + 1):
                        vol[z, d, xx] = True
                        front = d == mid - h
                        if edge[y, xx]:
                            col[z, d, xx] = darken(fill) if front else fill   # a faint rim on the front only
                        elif body:
                            col[z, d, xx] = own if front or own == base or y >= bottom - 3 else base
                        else:
                            col[z, d, xx] = own
    # a base plate under the feet
    plate = np.zeros((2, D, 13), bool); plate[:, 1:D - 1, 0:13] = True
    vol = np.concatenate([plate, vol], axis=0)
    col = np.concatenate([np.full((2, D, 13, 3), (0x2b, 0x2f, 0x45)), col], axis=0)
    return vol, col


# ---------- meshes ----------
FACES = {  # normal, 4 corners (unit cube at origin; axes x, y(depth), z(up))
    (1, 0, 0): [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)], (-1, 0, 0): [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)],
    (0, 1, 0): [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)], (0, -1, 0): [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)],
    (0, 0, 1): [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], (0, 0, -1): [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)],
}


def voxel_quads(vol, col):
    """Exposed cube faces: (corners in mm xyz, colour, normal)."""
    Z, D, X = vol.shape
    quads = []
    for z in range(Z):
        for d in range(D):
            for x in range(X):
                if not vol[z, d, x]: continue
                for n, corners in FACES.items():
                    zz, dd, xx = z + n[2], d + n[1], x + n[0]
                    if 0 <= zz < Z and 0 <= dd < D and 0 <= xx < X and vol[zz, dd, xx]: continue
                    pts = [((x + cx) * VOX_MM, (d + cy) * VOX_MM, (z + cz) * VOX_MM) for cx, cy, cz in corners]
                    quads.append((pts, tuple(col[z, d, x]), n))
    return quads


def voxel_mesh(quads):
    v, f, fc = [], [], []
    for pts, c, n in quads:
        i = len(v); v += pts; f += [(i, i + 1, i + 2), (i, i + 2, i + 3)]; fc += [c, c]
    m = trimesh.Trimesh(np.array(v, float), np.array(f), process=True)
    return m, fc


def smooth_mesh(vol, col, levels=2, iterations=14):
    """Style B: the pixel figure itself, subdivided and rounded off (Taubin smoothing keeps the volume and every
    part connected); each small face keeps its cube face's colour, so eyes stay crisp. The base stays flat."""
    figure = vol.copy(); figure[:2] = False
    quads = voxel_quads(figure, col)
    m, fc = voxel_mesh(quads)
    fc = np.array(fc)
    v, f = m.vertices, m.faces
    for _ in range(levels):
        v, f, idx = trimesh.remesh.subdivide(v, f, return_index=True)
        new_fc = np.zeros((len(f), 3), int)
        for old, news in idx.items(): new_fc[news] = fc[old]
        fc = new_fc
    sm = trimesh.Trimesh(v, f, process=False)
    trimesh.smoothing.filter_taubin(sm, lamb=0.5, nu=-0.53, iterations=iterations)
    plate = np.zeros_like(vol); plate[:2] = vol[:2]
    pq = voxel_quads(plate, col)
    pm, pfc = voxel_mesh(pq)
    both = trimesh.util.concatenate([sm, pm])
    return both, np.concatenate([fc, np.array(pfc)])


# ---------- rendering: depth buffer, light, outlines ----------
def render(polys, yaw, pitch, size=520, scale=None, center=None, crease=True):
    """polys: list of (pts3 [N,3] mm, rgb, normal[3]). Orthographic; the camera looks along +y after yaw and pitch."""
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    def rot(v):
        x, y, z = v[..., 0], v[..., 1], v[..., 2]
        x1, y1 = cy * x - sy * y, sy * x + cy * y
        return np.stack([x1, cp * y1 + sp * z, -sp * y1 + cp * z], -1)
    SS = 2
    Wd = size * SS
    zb = np.full((Wd, Wd), np.inf)
    img = np.zeros((Wd, Wd, 3)); img[:] = (246, 243, 236)
    fid = np.full((Wd, Wd), -1)
    Ld = np.array([-0.5, -0.8, 0.65]); Ld /= np.linalg.norm(Ld)
    k = 0
    for pts, c, n in polys:
        n2 = rot(np.array(n, float))
        if n2[1] > 0.02: continue
        lam = max(0.0, float(n2 @ Ld))
        shade = min(1.08, 0.6 + 0.48 * lam)
        rgb = np.minimum(255, np.array(c, float) * shade)
        q = rot(np.array(pts, float) - center)
        sx = Wd / 2 + q[:, 0] * scale * SS
        sy_ = Wd * 0.58 - q[:, 2] * scale * SS
        dep = q[:, 1]
        for tri in ((0, 1, 2), (0, 2, 3)) if len(q) == 4 else ((0, 1, 2),):
            x0, y0, d0 = sx[tri[0]], sy_[tri[0]], dep[tri[0]]
            x1, y1, d1 = sx[tri[1]], sy_[tri[1]], dep[tri[1]]
            x2, y2, d2 = sx[tri[2]], sy_[tri[2]], dep[tri[2]]
            den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(den) < 1e-9: continue
            xa, xb = max(0, int(math.floor(min(x0, x1, x2)))), min(Wd - 1, int(math.ceil(max(x0, x1, x2))))
            ya, yb = max(0, int(math.floor(min(y0, y1, y2)))), min(Wd - 1, int(math.ceil(max(y0, y1, y2))))
            if xb < xa or yb < ya: continue
            gx, gy = np.meshgrid(np.arange(xa, xb + 1) + 0.5, np.arange(ya, yb + 1) + 0.5)
            w0 = ((y1 - y2) * (gx - x2) + (x2 - x1) * (gy - y2)) / den
            w1 = ((y2 - y0) * (gx - x2) + (x0 - x2) * (gy - y2)) / den
            w2 = 1 - w0 - w1
            inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not inside.any(): continue
            dz = w0 * d0 + w1 * d1 + w2 * d2
            sub = zb[ya:yb + 1, xa:xb + 1]
            win = inside & (dz < sub)
            sub[win] = dz[win]
            img[ya:yb + 1, xa:xb + 1][win] = rgb
            fid[ya:yb + 1, xa:xb + 1][win] = k if crease else (0 if np.isfinite(dz[win]).all() else -1)
        k += 1
    # outlines: the silhouette always; creases where neighbouring pixels come from differently lit faces
    obj = np.isfinite(zb)
    lum = img.mean(-1)
    edge = np.zeros_like(obj)
    for dy, dx in ((0, 1), (1, 0)):
        a = obj[: Wd - dy, : Wd - dx]; b = obj[dy:, dx:]
        e = a != b
        if crease:
            e |= a & b & (np.abs(lum[: Wd - dy, : Wd - dx] - lum[dy:, dx:]) > 18)
        edge[: Wd - dy, : Wd - dx] |= e
    img[edge] = img[edge] * 0.35 + np.array((40, 36, 48)) * 0.65
    out = Image.fromarray(img.clip(0, 255).astype(np.uint8))
    return out.resize((size, size), Image.LANCZOS)


def quads_to_polys(quads):
    return [(np.array(p, float), c, n) for p, c, n in quads]


def tris_to_polys(m, vc):
    polys = []
    fn = m.face_normals
    for i, f in enumerate(m.faces):
        polys.append((m.vertices[f], tuple(int(x) for x in vc[i]), tuple(fn[i])))
    return polys


def sheet(name, polys, center, scale, title, crease=True):
    views = [('FRONT', 0, 0.0), ('3/4', -0.62, 0.32), ('SIDE', -math.pi / 2, 0.0), ('BACK', math.pi, 0.0)]
    tiles = [render(polys, yaw, pitch, scale=scale, center=center, crease=crease) for _, yaw, pitch in views]
    W = 520
    out = Image.new('RGB', (W * 4, W + 70), (246, 243, 236))
    d = ImageDraw.Draw(out)
    for i, (t, (lab, _, _)) in enumerate(zip(tiles, views)):
        out.paste(t, (i * W, 60))
        d.text((i * W + 20, 30), lab, fill=(90, 90, 100))
    d.text((20, 8), title, fill=(30, 30, 40))
    return out


def main():
    crew = json.load(open(HERE + 'crew.json'))
    order = ['nova', 'pax', 'iris', 'kit', 'vale', 'dot']
    A_tiles, B_tiles = [], []
    for cid in order:
        name = crew[cid]['name']
        rgb, op = load(crew[cid]['px'])
        vol, col = voxelize(rgb, op)
        quads = voxel_quads(vol, col)
        mA, _ = voxel_mesh(quads)
        mB, vcB = smooth_mesh(vol, col)
        center = np.array([13 * VOX_MM / 2, 11 * VOX_MM / 2, vol.shape[0] * VOX_MM / 2])
        polysA = quads_to_polys(quads)
        polysB = tris_to_polys(mB, vcB)
        scale = 7.2
        A_tiles.append(render(polysA, -0.62, 0.32, scale=scale, center=center))
        B_tiles.append(render(polysB, -0.62, 0.32, scale=scale, center=center, crease=False))
        if cid == 'nova':
            sheet(name, polysA, center, scale, f'{name} - style A, pixel figure').save(HERE + 'turnaround-A-zorya.png')
            sheet(name, polysB, center, scale, f'{name} - style B, smoothed toy', crease=False).save(HERE + 'turnaround-B-zorya.png')
            mA.export(HERE + 'zorya-A-pixel.stl'); mB.export(HERE + 'zorya-B-smooth.stl')
            print('Zorya A: watertight', mA.is_watertight, f'{mA.extents.round(1)} mm', len(mA.faces), 'faces',
                  '| B: shells', len(mB.split(only_watertight=False)), f'{mB.extents.round(1)} mm', len(mB.faces), 'faces')
        print(name, 'done', flush=True)
    W = 520
    line = Image.new('RGB', (W * 6, W * 2 + 90), (246, 243, 236))
    d = ImageDraw.Draw(line)
    for i, t in enumerate(A_tiles): line.paste(t, (i * W, 40))
    for i, t in enumerate(B_tiles): line.paste(t, (i * W, W + 80))
    d.text((20, 12), 'A - pixel figures (each pixel a 2.5 mm cube)', fill=(30, 30, 40))
    d.text((20, W + 52), 'B - smoothed toys (same volume, rounded)', fill=(30, 30, 40))
    line.save(HERE + 'lineup-A-vs-B.png')


main()

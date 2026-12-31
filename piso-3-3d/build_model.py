import os, struct, json, math

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))

# ==============================================================================
# PROPUESTA AI · 2 MINIDEPARTAMENTOS LUMINOSOS (Rama: ai/2-minidepartamentos)
# Terreno 3er Piso: 4.76m interior libre (X in [-2.38, +2.38]) x 20.59m (Z in [-10.58, +10.01])
# Colindancias ciegas en 3 lados (-X, +X, -Z). Unica fachada a calle en +Z (+10.01m).
# ==============================================================================

MATS = {
    "concrete_floor": (0.76, 0.78, 0.80, 1.0, 0.05, 0.90),
    "wood_floor":     (0.77, 0.65, 0.50, 1.0, 0.04, 0.78),
    "tile_bath":      (0.84, 0.88, 0.90, 1.0, 0.05, 0.65),
    "deck_wood":      (0.58, 0.43, 0.29, 1.0, 0.04, 0.85),
    "wall_perim":     (0.88, 0.86, 0.83, 1.0, 0.02, 0.88),
    "wall_new":       (0.95, 0.94, 0.91, 1.0, 0.02, 0.85),
    "wall_accent":    (0.78, 0.82, 0.77, 1.0, 0.02, 0.85),
    "column":         (0.54, 0.58, 0.64, 1.0, 0.05, 0.82),
    "tragaluz":       (0.45, 0.72, 0.88, 1.0, 0.05, 0.65),
    "stair":          (0.68, 0.64, 0.58, 1.0, 0.05, 0.85),
    "roof":           (0.32, 0.36, 0.42, 1.0, 0.05, 0.90),
    "pergola":        (0.42, 0.31, 0.22, 1.0, 0.05, 0.82),
    "metal_black":    (0.16, 0.18, 0.21, 1.0, 0.55, 0.40),
    "glass":          (0.58, 0.84, 0.97, 0.32, 0.10, 0.10),
    "door_wood":      (0.64, 0.47, 0.33, 1.0, 0.05, 0.72),
    "oak":            (0.72, 0.56, 0.39, 1.0, 0.05, 0.72),
    "walnut":         (0.40, 0.29, 0.20, 1.0, 0.05, 0.70),
    "sofa_sand":      (0.84, 0.80, 0.73, 1.0, 0.02, 0.92),
    "sofa_sage":      (0.52, 0.64, 0.56, 1.0, 0.02, 0.92),
    "cushion_terra":  (0.78, 0.45, 0.33, 1.0, 0.02, 0.90),
    "bed_linen":      (0.94, 0.94, 0.92, 1.0, 0.02, 0.90),
    "bed_throw":      (0.36, 0.49, 0.58, 1.0, 0.02, 0.90),
    "bed_throw2":     (0.70, 0.48, 0.36, 1.0, 0.02, 0.90),
    "rug_warm":       (0.82, 0.77, 0.69, 1.0, 0.01, 0.96),
    "ceramic":        (0.96, 0.97, 0.98, 1.0, 0.08, 0.25),
    "counter_stone":  (0.92, 0.91, 0.88, 1.0, 0.08, 0.38),
    "cabinet_white":  (0.92, 0.92, 0.90, 1.0, 0.05, 0.60),
    "cabinet_sage":   (0.58, 0.66, 0.60, 1.0, 0.05, 0.65),
    "appliance_inox": (0.72, 0.75, 0.79, 1.0, 0.65, 0.32),
    "screen_dark":    (0.10, 0.12, 0.15, 1.0, 0.20, 0.25),
    "foliage":        (0.28, 0.56, 0.31, 1.0, 0.02, 0.85),
    "terracotta":     (0.68, 0.38, 0.26, 1.0, 0.02, 0.85),
}

class MeshBuilder:
    def __init__(self, name, label, default_mat, default_visible=True):
        self.name = name
        self.label = label
        self.default_mat = default_mat
        self.default_visible = default_visible
        self.quads = []
        self.edges = []

    def add_quad(self, p0, p1, p2, p3, mat=None, add_outline=False, expected_dir=None):
        mat = mat or self.default_mat
        ux, uy, uz = p1[0]-p0[0], p1[1]-p0[1], p1[2]-p0[2]
        vx, vy, vz = p3[0]-p0[0], p3[1]-p0[1], p3[2]-p0[2]
        nx = uy*vz - uz*vy
        ny = uz*vx - ux*vz
        nz = ux*vy - uy*vx
        ln = math.sqrt(nx*nx + ny*ny + nz*nz)
        if ln < 1e-8:
            return
        n = (nx/ln, ny/ln, nz/ln)
        if expected_dir is not None:
            dot = n[0]*expected_dir[0] + n[1]*expected_dir[1] + n[2]*expected_dir[2]
            if dot < 0:
                p1, p3 = p3, p1
                n = (-n[0], -n[1], -n[2])
        self.quads.append((p0, p1, p2, p3, n, mat))
        if add_outline:
            for a, b in ((p0,p1),(p1,p2),(p2,p3),(p3,p0)):
                self.edges.append((*a, *b))

    def add_box(self, x0, y0, z0, x1, y1, z1, mat=None, outline=True, skip_faces=()):
        mat = mat or self.default_mat
        if x0 > x1: x0, x1 = x1, x0
        if y0 > y1: y0, y1 = y1, y0
        if z0 > z1: z0, z1 = z1, z0
        if (x1 - x0) < 1e-4 or (y1 - y0) < 1e-4 or (z1 - z0) < 1e-4:
            return
        if '+Y' not in skip_faces:
            self.add_quad((x0,y1,z0), (x0,y1,z1), (x1,y1,z1), (x1,y1,z0), mat, False, (0, 1, 0))
        if '-Y' not in skip_faces:
            self.add_quad((x0,y0,z0), (x1,y0,z0), (x1,y0,z1), (x0,y0,z1), mat, False, (0,-1, 0))
        if '+Z' not in skip_faces:
            self.add_quad((x0,y0,z1), (x1,y0,z1), (x1,y1,z1), (x0,y1,z1), mat, False, (0, 0, 1))
        if '-Z' not in skip_faces:
            self.add_quad((x1,y0,z0), (x0,y0,z0), (x0,y1,z0), (x1,y1,z0), mat, False, (0, 0,-1))
        if '+X' not in skip_faces:
            self.add_quad((x1,y0,z1), (x1,y0,z0), (x1,y1,z0), (x1,y1,z1), mat, False, (1, 0, 0))
        if '-X' not in skip_faces:
            self.add_quad((x0,y0,z0), (x0,y0,z1), (x0,y1,z1), (x0,y1,z0), mat, False, (-1,0, 0))
        if outline:
            pts = [
                ((x0,y0,z0),(x1,y0,z0)), ((x1,y0,z0),(x1,y0,z1)), ((x1,y0,z1),(x0,y0,z1)), ((x0,y0,z1),(x0,y0,z0)),
                ((x0,y1,z0),(x1,y1,z0)), ((x1,y1,z0),(x1,y1,z1)), ((x1,y1,z1),(x0,y1,z1)), ((x0,y1,z1),(x0,y1,z0)),
                ((x0,y0,z0),(x0,y1,z0)), ((x1,y0,z0),(x1,y1,z0)), ((x1,y0,z1),(x1,y1,z1)), ((x0,y0,z1),(x0,y1,z1))
            ]
            for a, b in pts:
                self.edges.append((*a, *b))

    def add_wall_x(self, z_center, x0, x1, thickness=0.12, h=2.75, openings=(), mat=None):
        z0, z1 = z_center - thickness/2, z_center + thickness/2
        xs = sorted(set([x0, x1] + [x for o in openings for x in (o[0], o[1]) if x0 < x < x1]))
        ys = sorted(set([0.0, h] + [y for o in openings for y in (o[2], o[3]) if 0.0 < y < h]))
        for i in range(len(xs) - 1):
            xa, xb = xs[i], xs[i+1]
            xc = 0.5*(xa+xb)
            for j in range(len(ys) - 1):
                ya, yb = ys[j], ys[j+1]
                yc = 0.5*(ya+yb)
                if not any(ox0 <= xc <= ox1 and oy0 <= yc <= oy1 for (ox0, ox1, oy0, oy1) in openings):
                    self.add_box(xa, ya, z0, xb, yb, z1, mat=mat, outline=True)

    def add_wall_z(self, x_center, z0, z1, thickness=0.12, h=2.75, openings=(), mat=None):
        x0, x1 = x_center - thickness/2, x_center + thickness/2
        zs = sorted(set([z0, z1] + [z for o in openings for z in (o[0], o[1]) if z0 < z < z1]))
        ys = sorted(set([0.0, h] + [y for o in openings for y in (o[2], o[3]) if 0.0 < y < h]))
        for i in range(len(zs) - 1):
            za, zb = zs[i], zs[i+1]
            zc = 0.5*(za+zb)
            for j in range(len(ys) - 1):
                ya, yb = ys[j], ys[j+1]
                yc = 0.5*(ya+yb)
                if not any(oz0 <= zc <= oz1 and oy0 <= yc <= oy1 for (oz0, oz1, oy0, oy1) in openings):
                    self.add_box(x0, ya, za, x1, yb, zb, mat=mat, outline=True)

    def to_mesh_by_mat(self, max_subdiv=None):
        groups = {}
        for (p0, p1, p2, p3, n, mat) in self.quads:
            if mat not in groups:
                groups[mat] = ([], [], [])
            verts, norms, tris = groups[mat]
            if max_subdiv is None:
                nu, nv = 1, 1
            else:
                lu = math.dist(p0, p1)
                lv = math.dist(p0, p3)
                nu = max(1, int(math.ceil(lu / max_subdiv)))
                nv = max(1, int(math.ceil(lv / max_subdiv)))
            def bilerp(u, v):
                return (
                    (1-u)*(1-v)*p0[0] + u*(1-v)*p1[0] + u*v*p2[0] + (1-u)*v*p3[0],
                    (1-u)*(1-v)*p0[1] + u*(1-v)*p1[1] + u*v*p2[1] + (1-u)*v*p3[1],
                    (1-u)*(1-v)*p0[2] + u*(1-v)*p1[2] + u*v*p2[2] + (1-u)*v*p3[2],
                )
            base = len(verts)
            for iv in range(nv + 1):
                vf = iv / nv
                for iu in range(nu + 1):
                    uf = iu / nu
                    verts.append(bilerp(uf, vf))
                    norms.append(n)
            stride = nu + 1
            for iv in range(nv):
                for iu in range(nu):
                    a = base + iv * stride + iu
                    b = a + 1
                    c = a + stride + 1
                    d = a + stride
                    tris.append((a, b, c))
                    tris.append((a, c, d))
        return groups

def add_zoned_slab(mb, x_min, x_max, z_min, z_max, y_bot, y_top, holes, zones, default_mat):
    """Single non-overlapping slab top surface with per-zone materials (zero coplanar zebra fighting!)."""
    all_rects = list(holes) + [(z[0], z[1], z[2], z[3]) for z in zones]
    xs = sorted(set([x_min, x_max] + [x for r in all_rects for x in (r[0], r[1]) if x_min < x < x_max]))
    zs = sorted(set([z_min, z_max] + [z for r in all_rects for z in (r[2], r[3]) if z_min < z < z_max]))
    for i in range(len(xs) - 1):
        xa, xb = xs[i], xs[i+1]
        xc = 0.5 * (xa + xb)
        for j in range(len(zs) - 1):
            za, zb = zs[j], zs[j+1]
            zc = 0.5 * (za + zb)
            if any(hx0 <= xc <= hx1 and hz0 <= zc <= hz1 for (hx0, hx1, hz0, hz1) in holes):
                continue
            mat = default_mat
            for (zx0, zx1, zz0, zz1, zmat) in zones:
                if zx0 <= xc <= zx1 and zz0 <= zc <= zz1:
                    mat = zmat
                    break
            mb.add_quad((xa, y_top, za), (xa, y_top, zb), (xb, y_top, zb), (xb, y_top, za), mat, False, (0, 1, 0))
            mb.add_quad((xa, y_bot, za), (xb, y_bot, za), (xb, y_bot, zb), (xa, y_bot, zb), default_mat, False, (0,-1, 0))

    mb.add_quad((x_min,y_bot,z_max), (x_max,y_bot,z_max), (x_max,y_top,z_max), (x_min,y_top,z_max), default_mat, False, (0, 0, 1))
    mb.add_quad((x_max,y_bot,z_min), (x_min,y_bot,z_min), (x_min,y_top,z_min), (x_max,y_top,z_min), default_mat, False, (0, 0,-1))
    mb.add_quad((x_max,y_bot,z_max), (x_max,y_bot,z_min), (x_max,y_top,z_min), (x_max,y_top,z_max), default_mat, False, (1, 0, 0))
    mb.add_quad((x_min,y_bot,z_min), (x_min,y_bot,z_max), (x_min,y_top,z_max), (x_min,y_top,z_min), default_mat, False, (-1,0, 0))
    for (hx0, hx1, hz0, hz1) in holes:
        mb.add_quad((hx0, y_bot, hz0), (hx1, y_bot, hz0), (hx1, y_top, hz0), (hx0, y_top, hz0), default_mat, True, (0, 0, 1))
        mb.add_quad((hx1, y_bot, hz1), (hx0, y_bot, hz1), (hx0, y_top, hz1), (hx1, y_top, hz1), default_mat, True, (0, 0,-1))
        mb.add_quad((hx0, y_bot, hz1), (hx0, y_bot, hz0), (hx0, y_top, hz0), (hx0, y_top, hz1), default_mat, True, (1, 0, 0))
        mb.add_quad((hx1, y_bot, hz0), (hx1, y_bot, hz1), (hx1, y_top, hz1), (hx1, y_top, hz0), default_mat, True, (-1,0, 0))
    for a, b in (((x_min,y_top,z_min),(x_max,y_top,z_min)),
                 ((x_max,y_top,z_min),(x_max,y_top,z_max)),
                 ((x_max,y_top,z_max),(x_min,y_top,z_max)),
                 ((x_min,y_top,z_max),(x_min,y_top,z_min))):
        mb.edges.append((*a, *b))

# ==============================================================================
# FIXED STRUCTURAL GEOMETRY
# ==============================================================================
X_L, X_R = -2.38, 2.38
Z_BACK, Z_BALC, Z_FRONT = -10.58, 8.88, 10.01
WALL_T = 0.15
WALL_H = 2.75
BALC_H = 1.05

COL_Z_PAIRS = sorted([-10.45, -6.82, -2.85, 1.12, 5.18, 9.05])
HOLE_TRAG1 = (-2.38, -1.82, -2.78, -1.45)
HOLE_TRAG2 = ( 1.52,  2.38, -10.58, -8.98)
HOLE_STAIR = ( 1.40,  2.38,  5.20,  8.28)

# ==============================================================================
# LAYER 1: PISO (Non-overlapping zoned finishes -> 100% smooth, ZERO zebra lines!)
# ==============================================================================
m_piso = MeshBuilder("Piso", "Piso y acabados (madera/deck)", "concrete_floor")
FLOOR_ZONES = [
    # Street Balcony & Patios -> Warm exterior wood deck
    (X_L,  X_R,  Z_BALC, Z_FRONT, "deck_wood"),
    (X_L, -0.75, -3.35,  -1.45,   "deck_wood"),
    (0.45, X_R,  Z_BACK, -8.98,   "deck_wood"),
    # Bathrooms -> Crisp light ceramic tile
    (X_L, -0.22,  1.75,   3.35,   "tile_bath"),
    (0.45, X_R,  -8.98,  -6.82,   "tile_bath"),
    # Living room rugs integrated cleanly into floor plane (zero z-fighting!)
    (-2.05, 0.45,  6.15,  8.35,   "rug_warm"),
    (-2.05, 0.35, -6.20, -3.85,   "rug_warm"),
    # Depa 1 & Depa 2 interior oak flooring
    (X_L,  1.14, -1.45,  Z_BALC,  "wood_floor"),
    (X_L,  X_R,  Z_BACK, -1.45,   "wood_floor"),
]
add_zoned_slab(m_piso, X_L, X_R, Z_BACK, Z_FRONT, -0.18, 0.0, [HOLE_TRAG1, HOLE_TRAG2, HOLE_STAIR], FLOOR_ZONES, "concrete_floor")

# ==============================================================================
# LAYER 2: MUROS PERIMETRALES + BALCON CALLE
# ==============================================================================
m_muros = MeshBuilder("Muros_Perimetrales", "Muros perimetrales + Balcón Calle", "wall_perim")

def add_side_wall_clean(x_out, x_in, z_start, z_end, wall_h, col_zs, inner_face_tag, inner_dir):
    m_muros.add_box(min(x_out, x_in), -0.18, z_start, max(x_out, x_in), wall_h, z_end, mat="wall_perim", outline=True, skip_faces=(inner_face_tag,))
    cur = z_start
    for cz in col_zs:
        c0, c1 = cz - 0.13, cz + 0.13
        if c1 <= z_start or c0 >= z_end: continue
        if c0 > cur + 0.005:
            za, zb = cur, min(z_end, c0)
            m_muros.add_quad((x_in, 0.0, za), (x_in, 0.0, zb), (x_in, wall_h, zb), (x_in, wall_h, za), "wall_perim", False, inner_dir)
        cur = max(cur, min(z_end, c1))
    if z_end > cur + 0.005:
        m_muros.add_quad((x_in, 0.0, cur), (x_in, 0.0, z_end), (x_in, wall_h, z_end), (x_in, wall_h, cur), "wall_perim", False, inner_dir)

m_muros.add_box(X_L - WALL_T, -0.18, Z_BACK - WALL_T, X_R + WALL_T, WALL_H, Z_BACK, mat="wall_perim")
add_side_wall_clean(X_L - WALL_T, X_L, Z_BACK, Z_BALC, WALL_H, COL_Z_PAIRS, '+X', (1, 0, 0))
add_side_wall_clean(X_R + WALL_T, X_R, Z_BACK, Z_BALC, WALL_H, COL_Z_PAIRS, '-X', (-1, 0, 0))
m_muros.add_box(X_L - WALL_T, -0.18, Z_BALC, X_L, BALC_H, Z_FRONT, mat="wall_new")
m_muros.add_box(X_R, -0.18, Z_BALC, X_R + WALL_T, BALC_H, Z_FRONT, mat="wall_new")
m_muros.add_box(X_L - WALL_T, -0.18, Z_FRONT, X_R + WALL_T, BALC_H, Z_FRONT + WALL_T, mat="wall_new")

# ==============================================================================
# LAYER 3: COLUMNAS SIMETRICAS (12)
# ==============================================================================
m_cols = MeshBuilder("Columnas", "Columnas simétricas (12)", "column")
for cz in COL_Z_PAIRS:
    m_cols.add_box(X_L, 0.0, cz - 0.13, X_L + 0.17, WALL_H, cz + 0.13, mat="column", skip_faces=('-X',))
    m_cols.add_box(X_R - 0.17, 0.0, cz - 0.13, X_R, WALL_H, cz + 0.13, mat="column", skip_faces=('+X',))

# ==============================================================================
# LAYER 4: TRAGALUCES (2)
# ==============================================================================
m_trag = MeshBuilder("Tragaluces", "Tragaluces / Pozos de luz (2)", "tragaluz")
CURB_T, CURB_H, SHAFT_BOT = 0.08, 0.35, -1.20
x0, x1, z0, z1 = HOLE_TRAG1
m_trag.add_box(x1, SHAFT_BOT, z0 - CURB_T, x1 + CURB_T, CURB_H, z1 + CURB_T, mat="tragaluz")
m_trag.add_box(x0, SHAFT_BOT, z0 - CURB_T, x1, CURB_H, z0, mat="tragaluz")
m_trag.add_box(x0, SHAFT_BOT, z1, x1, CURB_H, z1 + CURB_T, mat="tragaluz")

x0, x1, z0, z1 = HOLE_TRAG2
m_trag.add_box(x0 - CURB_T, SHAFT_BOT, z0, x0, CURB_H, z1 + CURB_T, mat="tragaluz")
m_trag.add_box(x0, SHAFT_BOT, z1, x1, CURB_H, z1 + CURB_T, mat="tragaluz")

# ==============================================================================
# LAYER 5: ESCALERA (13 peldanos)
# ==============================================================================
m_stair = MeshBuilder("Escalera", "Escalera común (13 peldaños)", "stair")
sx0, sx1, sz0, sz1 = HOLE_STAIR
N_STEPS = 13
step_dz = (sz1 - sz0) / N_STEPS
step_dy = 2.34 / N_STEPS
for s in range(N_STEPS):
    za = sz0 + s * step_dz
    zb = za + step_dz
    y_top = -(s + 1) * step_dy
    m_stair.add_box(sx0, y_top - 0.18, za, sx1, y_top, zb, mat="stair")
m_stair.add_box(sx0 - 0.08, -2.34, sz0, sx0, 0.90, sz1 + 0.08, mat="stair")
m_stair.add_box(sx0, -2.34, sz1, sx1, 0.90, sz1 + 0.08, mat="stair")

# ==============================================================================
# LAYER 6: MUROS NUEVOS INTERIORES (strictly stopping at inner faces -> zero overlap!)
# ==============================================================================
m_new = MeshBuilder("Muros_Nuevos", "Muros nuevos (2 Minidepas)", "wall_new")

# Hall/Galeria Comun wall (X = +1.20m)
m_new.add_wall_z(1.20, -1.38, Z_BALC - 0.06, thickness=0.12, h=WALL_H,
                 openings=[(4.05, 4.95, 0.0, 2.15)], mat="wall_new")
m_new.add_wall_x(8.32, 1.26, X_R, thickness=0.12, h=WALL_H, mat="wall_new")

# Depa 1 Interior walls
m_new.add_wall_x(3.35, X_L, -0.28, thickness=0.12, h=WALL_H, mat="wall_new")
m_new.add_wall_z(-0.22, 1.81, 3.41, thickness=0.12, h=WALL_H,
                 openings=[(2.05, 2.80, 0.0, 2.10)], mat="wall_new")
m_new.add_wall_x(1.75, X_L, 1.14, thickness=0.12, h=WALL_H,
                 openings=[(0.05, 0.90, 0.0, 2.15)], mat="wall_accent")

# Main dividing wall Depa 1 / Depa 2 (Z = -1.45m)
m_new.add_wall_x(-1.45, X_L, X_R, thickness=0.14, h=WALL_H,
                 openings=[(-2.15, -0.95, 1.65, 2.50), (1.34, 2.24, 0.0, 2.15)], mat="wall_new")

# Depa 2 Central Light Patio glass enclosure walls
m_new.add_wall_z(-0.75, -3.30, -1.52, thickness=0.10, h=WALL_H,
                 openings=[(-3.20, -1.60, 0.0, 2.40)], mat="wall_new")
m_new.add_wall_x(-3.35, X_L, -0.70, thickness=0.10, h=WALL_H,
                 openings=[(-2.22, -0.90, 0.0, 2.40)], mat="wall_new")

# Depa 2 Living vs Bedroom+Bath divider at Z = -6.82m (stops cleanly at inner column faces +-2.21!)
m_new.add_wall_x(-6.82, X_L + 0.17, X_R - 0.17, thickness=0.12, h=WALL_H,
                 openings=[(-0.55, 0.30, 0.0, 2.15), (0.65, 1.40, 0.0, 2.10)], mat="wall_accent")

# Depa 2 Bedroom vs Bath+Laundry wall (X = +0.45m, starts cleanly from Z=-10.58 to -6.88)
m_new.add_wall_z(0.45, Z_BACK, -6.88, thickness=0.12, h=WALL_H,
                 openings=[(-10.35, -9.10, 0.0, 2.40)], mat="wall_new")

# Depa 2 Bath vs Rear Patio wall (Z = -8.98m)
m_new.add_wall_x(-8.98, 0.51, X_R, thickness=0.12, h=WALL_H,
                 openings=[(0.75, 2.05, 1.70, 2.45)], mat="wall_new")

# Front Street Sliding Glass Facade lintel & side piers (Z = +8.88m)
m_new.add_wall_x(Z_BALC, X_L, X_R, thickness=0.12, h=WALL_H,
                 openings=[(-2.20, 2.20, 0.0, 2.45)], mat="wall_new")

# ==============================================================================
# LAYER 7: VENTANAS, MAMPARAS, PUERTAS Y BARANDAS
# ==============================================================================
m_open = MeshBuilder("Ventanas_Puertas", "Mamparas, ventanas y puertas", "metal_black")

def add_sliding_glass_x(z, x0, x1, y0, y1, panels=2):
    ft = 0.045
    m_open.add_box(x0, y0, z-0.035, x1, y0+ft, z+0.035, mat="metal_black")
    m_open.add_box(x0, y1-ft, z-0.035, x1, y1, z+0.035, mat="metal_black")
    m_open.add_box(x0, y0, z-0.035, x0+ft, y1, z+0.035, mat="metal_black")
    m_open.add_box(x1-ft, y0, z-0.035, x1, y1, z+0.035, mat="metal_black")
    pw = (x1 - x0) / panels
    for p in range(1, panels):
        mx = x0 + p * pw
        m_open.add_box(mx - 0.025, y0, z-0.035, mx + 0.025, y1, z+0.035, mat="metal_black")
    m_open.add_box(x0+ft, y0+ft, z-0.008, x1-ft, y1-ft, z+0.008, mat="glass", outline=False)

def add_sliding_glass_z(x, z0, z1, y0, y1, panels=2):
    ft = 0.045
    m_open.add_box(x-0.035, y0, z0, x+0.035, y0+ft, z1, mat="metal_black")
    m_open.add_box(x-0.035, y1-ft, z0, x+0.035, y1, z1, mat="metal_black")
    m_open.add_box(x-0.035, y0, z0, x+0.035, y1, z0+ft, mat="metal_black")
    m_open.add_box(x-0.035, y0, z1-ft, x+0.035, y1, z1, mat="metal_black")
    pw = (z1 - z0) / panels
    for p in range(1, panels):
        mz = z0 + p * pw
        m_open.add_box(x-0.035, y0, mz-0.025, x+0.035, y1, mz+0.025, mat="metal_black")
    m_open.add_box(x-0.008, y0+ft, z0+ft, x+0.008, y1-ft, z1-ft, mat="glass", outline=False)

def add_door_x(z, x0, x1, h=2.15, open_dir=1):
    # Trim stands 1.5cm proud of wall thickness (0.075 vs 0.06) so zero coplanar flicker!
    m_open.add_box(x0, 0.0, z-0.075, x0+0.045, h, z+0.075, mat="walnut", outline=False)
    m_open.add_box(x1-0.045, 0.0, z-0.075, x1, h, z+0.075, mat="walnut", outline=False)
    m_open.add_box(x0, h-0.045, z-0.075, x1, h, z+0.075, mat="walnut", outline=False)
    w = (x1 - x0) - 0.09
    if open_dir > 0:
        m_open.add_box(x0+0.045, 0.01, z+0.06, x0+0.095, h-0.045, z+0.06 + w*0.85, mat="door_wood")
    else:
        m_open.add_box(x0+0.045, 0.01, z-0.06 - w*0.85, x0+0.095, h-0.045, z-0.06, mat="door_wood")

def add_door_z(x, z0, z1, h=2.15, open_dir=-1):
    m_open.add_box(x-0.075, 0.0, z0, x+0.075, h, z0+0.045, mat="walnut", outline=False)
    m_open.add_box(x-0.075, 0.0, z1-0.045, x+0.075, h, z1, mat="walnut", outline=False)
    m_open.add_box(x-0.075, h-0.045, z0, x+0.075, h, z1, mat="walnut", outline=False)
    w = (z1 - z0) - 0.09
    if open_dir < 0:
        m_open.add_box(x-0.06 - w*0.85, 0.01, z0+0.045, x-0.06, h-0.045, z0+0.095, mat="door_wood")
    else:
        m_open.add_box(x+0.06, 0.01, z0+0.045, x+0.06 + w*0.85, h-0.045, z0+0.095, mat="door_wood")

add_sliding_glass_x(Z_BALC, -2.20, 2.20, 0.0, 2.45, panels=4)
m_open.add_box(X_L-0.06, BALC_H+0.08, Z_FRONT+0.04, X_R+0.06, BALC_H+0.13, Z_FRONT+0.10, mat="metal_black")
for px in (-2.2, -1.1, 0.0, 1.1, 2.2):
    m_open.add_box(px-0.02, BALC_H, Z_FRONT+0.05, px+0.02, BALC_H+0.09, Z_FRONT+0.09, mat="metal_black", outline=False)
add_sliding_glass_x(-1.45, -2.15, -0.95, 1.65, 2.50, panels=2)
add_sliding_glass_z(-0.75, -3.20, -1.60, 0.0, 2.40, panels=2)
add_sliding_glass_x(-3.35, -2.22, -0.90, 0.0, 2.40, panels=2)
add_sliding_glass_z(0.45, -10.35, -9.10, 0.0, 2.40, panels=2)
add_sliding_glass_x(-8.98, 0.75, 2.05, 1.70, 2.45, panels=2)
m_open.add_box(-1.82, 0.35, -2.78, -1.78, 1.05, -1.45, mat="glass", outline=True)
m_open.add_box(1.48, 0.35, -10.58, 1.52, 1.05, -8.98, mat="glass", outline=True)
add_door_z(1.20, 4.05, 4.95, h=2.15, open_dir=-1)
add_door_z(-0.22, 2.05, 2.80, h=2.10, open_dir=-1)
add_door_x(1.75, 0.05, 0.90, h=2.15, open_dir=-1)
add_door_x(-1.45, 1.34, 2.24, h=2.15, open_dir=-1)
add_door_x(-6.82, -0.55, 0.30, h=2.15, open_dir=-1)
add_door_x(-6.82, 0.65, 1.40, h=2.10, open_dir=-1)

# ==============================================================================
# FURNITURE HELPERS (Zero coplanar overlapping boxes!)
# ==============================================================================
def add_bed(mb, cx, cz, orient='Z+', throw_mat="bed_throw"):
    if orient == 'Z+':
        mb.add_box(cx-0.82, 0.14, cz-0.96, cx+0.82, 0.36, cz+1.00, mat="oak")
        # Non-overlapping upper linen + lower throw blanket!
        mb.add_box(cx-0.78, 0.36, cz-0.94, cx+0.78, 0.56, cz+0.08, mat="bed_linen")
        mb.add_box(cx-0.79, 0.36, cz+0.08, cx+0.79, 0.58, cz+0.98, mat=throw_mat)
        mb.add_box(cx-0.88, 0.10, cz-1.04, cx+0.88, 1.12, cz-0.96, mat="walnut")
        mb.add_box(cx-0.68, 0.56, cz-0.88, cx-0.06, 0.69, cz-0.48, mat="ceramic", outline=False)
        mb.add_box(cx+0.06, 0.56, cz-0.88, cx+0.68, 0.69, cz-0.48, mat="ceramic", outline=False)
        mb.add_box(cx-1.32, 0.01, cz-0.98, cx-0.90, 0.48, cz-0.58, mat="oak")
        mb.add_box(cx+0.90, 0.01, cz-0.98, cx+1.32, 0.48, cz-0.58, mat="oak")
    elif orient == 'X+':
        mb.add_box(cx-0.96, 0.14, cz-0.82, cx+1.00, 0.36, cz+0.82, mat="oak")
        mb.add_box(cx-0.94, 0.36, cz-0.78, cx+0.08, 0.56, cz+0.78, mat="bed_linen")
        mb.add_box(cx+0.08, 0.36, cz-0.79, cx+0.98, 0.58, cz+0.79, mat=throw_mat)
        mb.add_box(cx-1.04, 0.10, cz-0.88, cx-0.96, 1.12, cz+0.88, mat="walnut")
        mb.add_box(cx-0.88, 0.56, cz-0.68, cx-0.48, 0.69, cz-0.06, mat="ceramic", outline=False)
        mb.add_box(cx-0.88, 0.56, cz+0.06, cx-0.48, 0.69, cz+0.68, mat="ceramic", outline=False)
        mb.add_box(cx-0.98, 0.01, cz-1.30, cx-0.58, 0.48, cz-0.88, mat="oak")
        mb.add_box(cx-0.98, 0.01, cz+0.88, cx-0.58, 0.48, cz+1.30, mat="oak")

def add_plant(mb, cx, cz, size=0.38):
    r = size * 0.45
    mb.add_box(cx-r, 0.01, cz-r, cx+r, size*0.95, cz+r, mat="terracotta")
    f = size * 0.68
    mb.add_box(cx-f, size*0.95, cz-f, cx+f, size*1.90, cz+f, mat="foliage", outline=False)
    mb.add_box(cx-f*0.65, size*1.90, cz-f*0.65, cx+f*0.65, size*2.42, cz+f*0.65, mat="foliage", outline=False)

def add_stool(mb, cx, cz, h=0.66):
    mb.add_box(cx-0.17, h-0.05, cz-0.17, cx+0.17, h, cz+0.17, mat="oak")
    mb.add_box(cx-0.15, 0.01, cz-0.15, cx-0.11, h-0.05, cz-0.11, mat="metal_black", outline=False)
    mb.add_box(cx+0.11, 0.01, cz-0.15, cx+0.15, h-0.05, cz-0.11, mat="metal_black", outline=False)
    mb.add_box(cx-0.15, 0.01, cz+0.11, cx-0.11, h-0.05, cz+0.15, mat="metal_black", outline=False)
    mb.add_box(cx+0.11, 0.01, cz+0.11, cx+0.15, h-0.05, cz+0.15, mat="metal_black", outline=False)

# ==============================================================================
# LAYER 8: MOBILIARIO DEPA 1 ("Calle & Balcon")
# ==============================================================================
m_d1 = MeshBuilder("Muebles_Depa1", "Muebles Depa 1 (Frente Calle)", "sofa_sand")

# Balcon
m_d1.add_box(-2.25, 0.01, 9.60, -0.85, 0.42, 9.95, mat="terracotta")
m_d1.add_box(-2.18, 0.42, 9.66, -0.92, 0.88, 9.90, mat="foliage", outline=False)
add_plant(m_d1, 2.02, 9.62, 0.42)
m_d1.add_box(0.15, 0.56, 9.26, 0.70, 0.61, 9.74, mat="oak")
m_d1.add_box(0.39, 0.01, 9.46, 0.46, 0.56, 9.54, mat="metal_black", outline=False)
m_d1.add_box(-0.42, 0.01, 9.24, 0.04, 0.44, 9.70, mat="sofa_sage")
m_d1.add_box(-0.42, 0.44, 9.24, -0.34, 0.82, 9.70, mat="sofa_sage")
m_d1.add_box(0.82, 0.01, 9.24, 1.28, 0.44, 9.70, mat="sofa_sage")
m_d1.add_box(1.20, 0.44, 9.24, 1.28, 0.82, 9.70, mat="sofa_sage")

# Sala Depa 1
m_d1.add_box(-2.32, 0.12, 6.20, -1.42, 0.44, 8.30, mat="sofa_sand")
m_d1.add_box(-2.32, 0.44, 6.20, -2.08, 0.86, 8.30, mat="sofa_sand")
m_d1.add_box(-2.08, 0.44, 6.20, -1.44, 0.64, 6.36, mat="sofa_sand")
m_d1.add_box(-2.08, 0.44, 8.14, -1.44, 0.64, 8.30, mat="sofa_sand")
m_d1.add_box(-2.06, 0.44, 6.45, -1.92, 0.72, 6.82, mat="cushion_terra", outline=False)
m_d1.add_box(-2.06, 0.44, 7.68, -1.92, 0.72, 8.05, mat="cushion_terra", outline=False)
m_d1.add_box(-1.02, 0.34, 6.75, -0.44, 0.40, 7.75, mat="walnut")
m_d1.add_box(-0.94, 0.01, 6.85, -0.52, 0.34, 7.65, mat="metal_black", outline=False)
# TV console + 55" TV standing 5cm clear of the X=1.14 wall face (zero wall clipping!)
m_d1.add_box(0.68, 0.18, 6.45, 1.09, 0.56, 8.05, mat="oak")
m_d1.add_box(1.00, 0.86, 6.62, 1.07, 1.60, 7.88, mat="screen_dark")
add_plant(m_d1, 0.85, 8.45, 0.35)

# Cocina Americana + Barra Depa 1
m_d1.add_box(-2.35, 0.01, 3.46, -1.70, 1.82, 4.12, mat="appliance_inox")
m_d1.add_box(-2.35, 0.01, 4.14, -1.74, 0.88, 5.85, mat="cabinet_sage")
m_d1.add_box(-2.35, 0.88, 4.14, -1.72, 0.92, 5.85, mat="counter_stone")
m_d1.add_box(-2.22, 0.92, 4.32, -1.84, 0.96, 4.86, mat="appliance_inox")
m_d1.add_box(-2.22, 0.92, 5.15, -1.84, 0.96, 5.72, mat="screen_dark")
m_d1.add_box(-2.35, 1.50, 4.14, -2.02, 2.22, 5.85, mat="cabinet_white")
m_d1.add_box(-1.72, 0.01, 5.30, -0.15, 0.90, 5.82, mat="oak")
m_d1.add_box(-1.72, 0.90, 5.25, -0.12, 0.95, 5.88, mat="counter_stone")
add_stool(m_d1, -1.25, 6.08)
add_stool(m_d1, -0.52, 6.08)

# Bano 1
m_d1.add_box(-2.35, 0.01, 1.83, -1.48, 0.10, 3.27, mat="ceramic")
m_d1.add_box(-1.50, 0.10, 2.38, -1.46, 2.05, 3.27, mat="glass", outline=True)
m_d1.add_box(-1.20, 0.01, 3.05, -0.80, 0.80, 3.26, mat="ceramic")
m_d1.add_box(-1.18, 0.01, 2.66, -0.82, 0.42, 3.05, mat="ceramic")
m_d1.add_box(-0.74, 0.25, 2.84, -0.32, 0.82, 3.26, mat="oak")
m_d1.add_box(-0.68, 0.82, 2.90, -0.38, 0.92, 3.20, mat="ceramic", outline=False)
m_d1.add_box(0.50, 0.01, 1.85, 1.09, 0.88, 2.50, mat="ceramic")
m_d1.add_box(0.50, 0.90, 1.85, 1.09, 1.72, 2.50, mat="appliance_inox")

# Dormitorio 1 + Home Office
add_bed(m_d1, -1.30, 0.28, orient='X+', throw_mat="bed_throw")
m_d1.add_box(0.52, 0.01, -1.34, 1.09, 2.38, 0.55, mat="cabinet_white")
m_d1.add_box(-1.80, 0.72, -1.34, -0.48, 0.76, -0.82, mat="oak")
m_d1.add_box(-1.76, 0.01, -1.31, -1.72, 0.72, -0.86, mat="metal_black", outline=False)
m_d1.add_box(-0.56, 0.01, -1.31, -0.52, 0.72, -0.86, mat="metal_black", outline=False)
m_d1.add_box(-1.35, 0.01, -0.76, -0.92, 0.46, -0.35, mat="sofa_sage")

# ==============================================================================
# LAYER 9: MOBILIARIO DEPA 2 ("Oasis Doble Patio")
# ==============================================================================
m_d2 = MeshBuilder("Muebles_Depa2", "Muebles Depa 2 (Doble Patio Luz)", "sofa_sage")

# Patio Jardin Central
add_plant(m_d2, -1.18, -1.85, 0.48)
add_plant(m_d2, -1.22, -2.92, 0.42)
m_d2.add_box(-1.55, 0.01, -2.65, -1.05, 0.42, -2.15, mat="oak")

# Cocina Lineal + Comedor 4 personas Depa 2
m_d2.add_box(1.70, 0.01, -3.20, 2.35, 1.82, -2.54, mat="appliance_inox")
m_d2.add_box(1.74, 0.01, -5.55, 2.35, 0.88, -3.22, mat="cabinet_white")
m_d2.add_box(1.72, 0.88, -5.55, 2.35, 0.92, -3.22, mat="counter_stone")
m_d2.add_box(1.84, 0.92, -4.15, 2.22, 0.96, -3.55, mat="appliance_inox")
m_d2.add_box(1.84, 0.92, -5.25, 2.22, 0.96, -4.65, mat="screen_dark")
m_d2.add_box(2.02, 1.50, -5.55, 2.35, 2.22, -3.22, mat="oak")
# Comedor 4 sillas
m_d2.add_box(-0.25, 0.72, -3.02, 0.95, 0.77, -2.24, mat="oak")
for lx in (-0.20, 0.88):
    for lz in (-2.96, -2.30):
        m_d2.add_box(lx, 0.01, lz, lx+0.05, 0.72, lz+0.05, mat="metal_black", outline=False)
for cx in (0.05, 0.65):
    m_d2.add_box(cx-0.19, 0.01, -3.38, cx+0.19, 0.45, -3.02, mat="sofa_sand")
    m_d2.add_box(cx-0.19, 0.01, -2.24, cx+0.19, 0.45, -1.88, mat="sofa_sand")

# Sala Luminosa Depa 2
m_d2.add_box(-2.32, 0.12, -6.10, -1.42, 0.44, -3.85, mat="sofa_sage")
m_d2.add_box(-1.42, 0.12, -6.10, -0.78, 0.44, -5.25, mat="sofa_sage")
m_d2.add_box(-2.32, 0.44, -6.10, -2.08, 0.86, -3.85, mat="sofa_sage")
m_d2.add_box(-2.08, 0.44, -6.10, -0.78, 0.86, -5.86, mat="sofa_sage")
m_d2.add_box(-2.06, 0.44, -4.45, -1.92, 0.72, -4.05, mat="cushion_terra", outline=False)
m_d2.add_box(-2.06, 0.44, -5.55, -1.92, 0.72, -5.15, mat="cushion_terra", outline=False)
m_d2.add_box(-0.98, 0.34, -4.95, -0.35, 0.40, -4.05, mat="walnut")
m_d2.add_box(0.42, 0.14, -5.75, 0.76, 0.60, -4.25, mat="oak")
m_d2.add_box(0.56, 0.62, -5.58, 0.62, 1.38, -4.42, mat="screen_dark")
add_plant(m_d2, -2.02, -3.62, 0.36)

# Bano 2
m_d2.add_box(1.50, 0.01, -8.88, 2.35, 0.10, -7.85, mat="ceramic")
m_d2.add_box(1.48, 0.10, -8.88, 1.52, 2.05, -7.85, mat="glass", outline=True)
m_d2.add_box(1.86, 0.01, -7.52, 2.35, 0.80, -7.12, mat="ceramic")
m_d2.add_box(1.56, 0.01, -7.50, 1.86, 0.42, -7.14, mat="ceramic")
m_d2.add_box(0.55, 0.25, -8.88, 1.32, 0.82, -8.44, mat="oak")
m_d2.add_box(0.72, 0.82, -8.82, 1.16, 0.92, -8.50, mat="ceramic", outline=False)

# Dormitorio Suite Fondo Depa 2
add_bed(m_d2, -1.02, -9.48, orient='Z+', throw_mat="bed_throw2")
m_d2.add_box(-2.35, 0.01, -8.35, -1.78, 2.38, -6.92, mat="cabinet_white")
m_d2.add_box(-1.55, 0.01, -7.25, -0.68, 0.72, -6.92, mat="oak")

# Patio Posterior & Lavanderia
m_d2.add_box(0.58, 0.01, -10.48, 1.24, 0.86, -9.86, mat="ceramic")
m_d2.add_box(0.58, 0.86, -10.48, 1.24, 0.90, -9.86, mat="counter_stone", outline=False)
add_plant(m_d2, 0.92, -9.28, 0.36)

# ==============================================================================
# LAYER 10: TECHO CON PATIOS ABIERTOS + CLARABOYAS + PERGOLA
# ==============================================================================
m_techo = MeshBuilder("Techo", "Techo (patios abiertos + claraboyas)", "roof", default_visible=False)
ROOF_HOLES = [
    (-2.38, -0.75, -3.35, -1.45),
    ( 0.45,  2.38, -10.58, -8.98),
    (-1.90, -0.80,  2.15,  3.00),
    ( 1.50,  2.15,  0.10,  2.60),
]
add_zoned_slab(m_techo, X_L - WALL_T, X_R + WALL_T, Z_BACK - WALL_T, Z_BALC, 2.75, 2.88, ROOF_HOLES, [], "roof")
for pz in (9.08, 9.34, 9.60, 9.86):
    m_techo.add_box(X_L, 2.66, pz - 0.04, X_R, 2.78, pz + 0.04, mat="pergola")
for pz in (-3.10, -2.75, -2.40, -2.05, -1.70):
    m_techo.add_box(-2.38, 2.70, pz - 0.035, -0.75, 2.80, pz + 0.035, mat="pergola")

layers = [m_piso, m_muros, m_cols, m_trag, m_stair, m_new, m_open, m_d1, m_d2, m_techo]

# ==============================================================================
# EXPORT 1: Multi-Material GLTF 2.0 (piso-limpio.glb)
# ==============================================================================
mat_names = list(MATS.keys())
mat_idx_map = {k: i for i, k in enumerate(mat_names)}
gltf_materials = []
for k in mat_names:
    r, g, b, a, met, rough = MATS[k]
    m_def = {"name": f"Mat_{k}", "doubleSided": True,
             "pbrMetallicRoughness": {"baseColorFactor": [r, g, b, a], "metallicFactor": met, "roughnessFactor": rough}}
    if a < 0.99: m_def["alphaMode"] = "BLEND"
    gltf_materials.append(m_def)

bin_buf = bytearray()
buffer_views, accessors, meshes, nodes = [], [], [], []
for mb in layers:
    groups = mb.to_mesh_by_mat(max_subdiv=None)
    prims = []
    for mat_key, (verts, norms, tris) in groups.items():
        if not tris: continue
        while len(bin_buf) % 4: bin_buf.append(0)
        pos_off = len(bin_buf)
        xs = [v[0] for v in verts]; ys = [v[1] for v in verts]; zs = [v[2] for v in verts]
        for v in verts: bin_buf.extend(struct.pack("<fff", *v))
        pos_bv = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": pos_off, "byteLength": len(verts)*12, "target": 34962})
        pos_acc = len(accessors)
        accessors.append({"bufferView": pos_bv, "componentType": 5126, "count": len(verts), "type": "VEC3",
                          "min": [min(xs), min(ys), min(zs)], "max": [max(xs), max(ys), max(zs)]})

        while len(bin_buf) % 4: bin_buf.append(0)
        nrm_off = len(bin_buf)
        for n in norms: bin_buf.extend(struct.pack("<fff", *n))
        nrm_bv = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": nrm_off, "byteLength": len(norms)*12, "target": 34962})
        nrm_acc = len(accessors)
        accessors.append({"bufferView": nrm_bv, "componentType": 5126, "count": len(norms), "type": "VEC3"})

        while len(bin_buf) % 4: bin_buf.append(0)
        ind_off = len(bin_buf)
        use_u32 = len(verts) > 65530
        fmt = "<III" if use_u32 else "<HHH"
        for t in tris: bin_buf.extend(struct.pack(fmt, *t))
        ind_bv = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": ind_off, "byteLength": len(tris)*(12 if use_u32 else 6), "target": 34963})
        ind_acc = len(accessors)
        accessors.append({"bufferView": ind_bv, "componentType": 5125 if use_u32 else 5123, "count": len(tris)*3, "type": "SCALAR"})

        prims.append({"attributes": {"POSITION": pos_acc, "NORMAL": nrm_acc}, "indices": ind_acc, "material": mat_idx_map[mat_key]})
    m_i = len(meshes)
    meshes.append({"name": mb.name, "primitives": prims})
    nodes.append({"name": mb.name, "mesh": m_i})

while len(bin_buf) % 4: bin_buf.append(0)
gltf_obj = {
    "asset": {"version": "2.0", "generator": "Antigravity Architectural Studio (2 Minidepas)"},
    "scene": 0, "scenes": [{"name": "Propuesta_2_Minidepartamentos", "nodes": list(range(len(nodes)))}],
    "nodes": nodes, "meshes": meshes, "materials": gltf_materials,
    "accessors": accessors, "bufferViews": buffer_views, "buffers": [{"byteLength": len(bin_buf)}]
}
json_bytes = json.dumps(gltf_obj, separators=(",", ":")).encode("utf-8")
while len(json_bytes) % 4: json_bytes += b" "
glb_path = os.path.join(PROJ_DIR, "piso-limpio.glb")
with open(glb_path, "wb") as f:
    total = 12 + 8 + len(json_bytes) + 8 + len(bin_buf)
    f.write(struct.pack("<4sII", b"glTF", 2, total))
    f.write(struct.pack("<I4s", len(json_bytes), b"JSON"))
    f.write(json_bytes)
    f.write(struct.pack("<I4s", len(bin_buf), b"BIN\x00"))
    f.write(bin_buf)

# ==============================================================================
# EXPORT 2: Clean Subdivided Web JSON (piso-limpio.json)
# ==============================================================================
web_data = {
    "meta": {
        "title": "Propuesta IA · 2 Minidepartamentos Luminosos",
        "branch": "ai/2-minidepartamentos",
        "summary": "Depa 1 Frente Calle (~41 m²) + Depa 2 Doble Patio de Luz (~44 m²)"
    },
    "labels": [
        {"pos": [0.0, 1.35, 10.35], "text": "🏙️ CALLE · Balcón Depa 1 (5.5 m²)", "cls": "street"},
        {"pos": [-0.70, 1.15, 7.25], "text": "🛋️ DEPA 1 · Sala (12.7 m²)", "cls": "d1"},
        {"pos": [-0.90, 1.15, 4.65], "text": "🍳 Cocina 1 + Barra (7.3 m²)", "cls": "d1"},
        {"pos": [-1.30, 1.15, 2.55], "text": "🚿 Baño 1 (3.5 m²)", "cls": "d1"},
        {"pos": [-0.75, 1.15, 0.25], "text": "🛏️ Dormitorio 1 · Queen (11.2 m²)", "cls": "d1"},
        {"pos": [1.82, 1.15, 6.75], "text": "🪜 Escalera + Galería Común", "cls": "zone"},
        {"pos": [-1.70, 0.90, -2.40], "text": "🌿 Patio Central (3.1 m²)", "cls": "sky"},
        {"pos": [1.15, 1.15, -3.20], "text": "🍽️ DEPA 2 · Comedor & Cocina", "cls": "d2"},
        {"pos": [-0.90, 1.15, -5.20], "text": "🛋️ DEPA 2 · Sala (16 m²)", "cls": "d2"},
        {"pos": [1.45, 1.15, -7.90], "text": "🚿 Baño 2 (4.0 m²)", "cls": "d2"},
        {"pos": [-1.05, 1.15, -8.90], "text": "🛏️ Dormitorio 2 · Suite (10.8 m²)", "cls": "d2"},
        {"pos": [1.45, 0.90, -9.85], "text": "☀️ Patio / Lavandería (2.9 m²)", "cls": "sky"}
    ],
    "layers": []
}

SX, SY, SZ = 0.36, 0.80, 0.48
tot_tris = 0
for mb in layers:
    subdiv = 0.50 if mb.name in ("Piso", "Muros_Perimetrales", "Muros_Nuevos", "Techo") else 0.70
    groups = mb.to_mesh_by_mat(max_subdiv=subdiv)
    all_verts, all_tris, all_cols = [], [], []
    for mat_key, (verts, norms, tris) in groups.items():
        if not tris: continue
        r0, g0, b0, a0, _, _ = MATS[mat_key]
        base = len(all_verts) // 3
        for v in verts:
            all_verts.extend((round(v[0], 3), round(v[1], 3), round(v[2], 3)))
        for (ia, ib, ic) in tris:
            all_tris.extend((base + ia, base + ib, base + ic))
            nx, ny, nz = norms[ia]
            sun_dot = max(0.0, nx*SX + ny*SY + nz*SZ)
            hemi = 0.56 + 0.16 * ny
            side = nx * 0.05
            light = min(1.12, max(0.35, hemi + sun_dot * 0.32 + side))
            rr = min(255, int(r0 * 255 * light))
            gg = min(255, int(g0 * 255 * light))
            bb = min(255, int(b0 * 255 * light))
            all_cols.append(f"rgba({rr},{gg},{bb},{a0:.2f})" if a0 < 0.99 else f"rgb({rr},{gg},{bb})")

    tot_tris += len(all_tris) // 3
    r0, g0, b0, _, _, _ = MATS[mb.default_mat]
    web_data["layers"].append({
        "id": mb.name, "label": mb.label, "defaultVisible": mb.default_visible,
        "color": [int(r0*255), int(g0*255), int(b0*255)],
        "verts": all_verts, "tris": all_tris, "triColors": all_cols,
        "edges": [round(c, 3) for e in mb.edges for c in e]
    })

json_path = os.path.join(PROJ_DIR, "piso-limpio.json")
with open(json_path, "w") as f:
    json.dump(web_data, f, separators=(",", ":"))
print(f"Polished 2-Minidepas: GLB={total} bytes | Web tris={tot_tris}")

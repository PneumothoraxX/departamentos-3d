import os, struct, json, math
PROJ_DIR = os.path.dirname(os.path.abspath(__file__))

class MeshBuilder:
    def __init__(self, name, label, color_rgba, metallic=0.05, roughness=0.85):
        self.name = name
        self.label = label
        self.color = color_rgba
        self.metallic = metallic
        self.roughness = roughness
        self.quads = []
        self.edges = []

    def add_quad(self, p0, p1, p2, p3, add_outline=True, expected_dir=None):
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
        self.quads.append((p0, p1, p2, p3, n))
        if add_outline:
            for a, b in ((p0,p1),(p1,p2),(p2,p3),(p3,p0)):
                self.edges.append((*a, *b))

    def add_box(self, x0, y0, z0, x1, y1, z1, outline=True, skip_faces=()):
        if x0 > x1: x0, x1 = x1, x0
        if y0 > y1: y0, y1 = y1, y0
        if z0 > z1: z0, z1 = z1, z0
        if '+Y' not in skip_faces:
            self.add_quad((x0,y1,z0), (x0,y1,z1), (x1,y1,z1), (x1,y1,z0), False, (0, 1, 0))
        if '-Y' not in skip_faces:
            self.add_quad((x0,y0,z0), (x1,y0,z0), (x1,y0,z1), (x0,y0,z1), False, (0,-1, 0))
        if '+Z' not in skip_faces:
            self.add_quad((x0,y0,z1), (x1,y0,z1), (x1,y1,z1), (x0,y1,z1), False, (0, 0, 1))
        if '-Z' not in skip_faces:
            self.add_quad((x1,y0,z0), (x0,y0,z0), (x0,y1,z0), (x1,y1,z0), False, (0, 0,-1))
        if '+X' not in skip_faces:
            self.add_quad((x1,y0,z1), (x1,y0,z0), (x1,y1,z0), (x1,y1,z1), False, (1, 0, 0))
        if '-X' not in skip_faces:
            self.add_quad((x0,y0,z0), (x0,y0,z1), (x0,y1,z1), (x0,y1,z0), False, (-1,0, 0))
        if outline:
            pts = [
                ((x0,y0,z0),(x1,y0,z0)), ((x1,y0,z0),(x1,y0,z1)), ((x1,y0,z1),(x0,y0,z1)), ((x0,y0,z1),(x0,y0,z0)),
                ((x0,y1,z0),(x1,y1,z0)), ((x1,y1,z0),(x1,y1,z1)), ((x1,y1,z1),(x0,y1,z1)), ((x0,y1,z1),(x0,y1,z0)),
                ((x0,y0,z0),(x0,y1,z0)), ((x1,y0,z0),(x1,y1,z0)), ((x1,y0,z1),(x1,y1,z1)), ((x0,y0,z1),(x0,y1,z1))
            ]
            for a, b in pts:
                self.edges.append((*a, *b))

    def to_mesh(self, max_subdiv=None):
        verts, norms, tris = [], [], []
        for (p0, p1, p2, p3, n) in self.quads:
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
        return verts, norms, tris

def add_slab_with_holes(mb, x_min, x_max, z_min, z_max, y_bot, y_top, holes):
    xs = sorted(set([x_min, x_max] + [x for h in holes for x in (h[0], h[1]) if x_min < x < x_max]))
    zs = sorted(set([z_min, z_max] + [z for h in holes for z in (h[2], h[3]) if z_min < z < z_max]))
    for i in range(len(xs) - 1):
        xa, xb = xs[i], xs[i+1]
        xc = 0.5 * (xa + xb)
        for j in range(len(zs) - 1):
            za, zb = zs[j], zs[j+1]
            zc = 0.5 * (za + zb)
            in_hole = any(hx0 <= xc <= hx1 and hz0 <= zc <= hz1 for (hx0, hx1, hz0, hz1) in holes)
            if not in_hole:
                mb.add_quad((xa, y_top, za), (xa, y_top, zb), (xb, y_top, zb), (xb, y_top, za), False, (0, 1, 0))
                mb.add_quad((xa, y_bot, za), (xb, y_bot, za), (xb, y_bot, zb), (xa, y_bot, zb), False, (0,-1, 0))
    mb.add_quad((x_min,y_bot,z_max), (x_max,y_bot,z_max), (x_max,y_top,z_max), (x_min,y_top,z_max), False, (0, 0, 1))
    mb.add_quad((x_max,y_bot,z_min), (x_min,y_bot,z_min), (x_min,y_top,z_min), (x_max,y_top,z_min), False, (0, 0,-1))
    mb.add_quad((x_max,y_bot,z_max), (x_max,y_bot,z_min), (x_max,y_top,z_min), (x_max,y_top,z_max), False, (1, 0, 0))
    mb.add_quad((x_min,y_bot,z_min), (x_min,y_bot,z_max), (x_min,y_top,z_max), (x_min,y_top,z_min), False, (-1,0, 0))

    for (hx0, hx1, hz0, hz1) in holes:
        mb.add_quad((hx0, y_bot, hz0), (hx1, y_bot, hz0), (hx1, y_top, hz0), (hx0, y_top, hz0), True, (0, 0, 1))
        mb.add_quad((hx1, y_bot, hz1), (hx0, y_bot, hz1), (hx0, y_top, hz1), (hx1, y_top, hz1), True, (0, 0,-1))
        mb.add_quad((hx0, y_bot, hz1), (hx0, y_bot, hz0), (hx0, y_top, hz0), (hx0, y_top, hz1), True, (1, 0, 0))
        mb.add_quad((hx1, y_bot, hz0), (hx1, y_bot, hz1), (hx1, y_top, hz1), (hx1, y_top, hz0), True, (-1,0, 0))

    for a, b in (((x_min,y_top,z_min),(x_max,y_top,z_min)),
                 ((x_max,y_top,z_min),(x_max,y_top,z_max)),
                 ((x_max,y_top,z_max),(x_min,y_top,z_max)),
                 ((x_min,y_top,z_max),(x_min,y_top,z_min))):
        mb.edges.append((*a, *b))

# Pure symmetric rectangle: X in [-2.38, +2.38] (4.76m clear interior), Z in [-10.58, +10.01] (20.59m clear interior)
X_L, X_R = -2.38, 2.38
Z_BACK, Z_ROOF_END, Z_FRONT = -10.58, 9.18, 10.01

HOLE_TRAG1 = (-2.38, -1.82, -2.78, -1.45)   # Tragaluz 1 (Centro-Izquierda: 0.56m x 1.33m)
HOLE_TRAG2 = ( 1.52,  2.38, -10.58, -8.98)  # Tragaluz 2 (Fondo-Derecha: 0.86m x 1.60m)
HOLE_STAIR = ( 1.40,  2.38,  5.20,  8.28)   # Escalera (Frente-Derecha: 0.98m x 3.08m)

# 1. Piso: ONE continuous pure rectangle [-2.38, +2.38] x [-10.58, +10.01] (zero T-shape!)
m_piso = MeshBuilder("Piso", "Piso (Losa limpia)", (0.76, 0.79, 0.83, 1.0), roughness=0.9)
add_slab_with_holes(m_piso, X_L, X_R, Z_BACK, Z_FRONT, -0.18, 0.0, [HOLE_TRAG1, HOLE_TRAG2, HOLE_STAIR])

# 2. Muros Perimetrales: 100% straight rectangular perimeter + lower front U-section facing street
m_muros = MeshBuilder("Muros_Perimetrales", "Muros perimetrales y Pared U", (0.87, 0.85, 0.82, 1.0), roughness=0.85)
WALL_T = 0.15
WALL_H = 2.75
FRONT_U_H = 2.45

# Strictly 6 symmetric column pairs (12 columns total)!
COL_Z_PAIRS = sorted([-10.45, -6.82, -2.85, 1.12, 5.18, 9.05])

def add_side_wall_clean(x_out, x_in, z_start, z_end, wall_h, col_zs, inner_face_tag, inner_dir):
    m_muros.add_box(min(x_out, x_in), -0.18, z_start, max(x_out, x_in), wall_h, z_end, outline=True, skip_faces=(inner_face_tag,))
    cur = z_start
    for cz in col_zs:
        c0, c1 = cz - 0.13, cz + 0.13
        if c1 <= z_start or c0 >= z_end:
            continue
        if c0 > cur + 0.005:
            za, zb = cur, min(z_end, c0)
            m_muros.add_quad((x_in, 0.0, za), (x_in, 0.0, zb), (x_in, wall_h, zb), (x_in, wall_h, za), False, inner_dir)
        cur = max(cur, min(z_end, c1))
    if z_end > cur + 0.005:
        za, zb = cur, z_end
        m_muros.add_quad((x_in, 0.0, za), (x_in, 0.0, zb), (x_in, wall_h, zb), (x_in, wall_h, za), False, inner_dir)

# Back wall (Z = -10.58)
m_muros.add_box(X_L - WALL_T, -0.18, Z_BACK - WALL_T, X_R + WALL_T, WALL_H, Z_BACK)

# Main straight side walls (Z = -10.58 .. +9.18 at full height 2.75m)
add_side_wall_clean(X_L - WALL_T, X_L, Z_BACK, Z_ROOF_END, WALL_H, COL_Z_PAIRS, '+X', (1, 0, 0))
add_side_wall_clean(X_R + WALL_T, X_R, Z_BACK, Z_ROOF_END, WALL_H, COL_Z_PAIRS, '-X', (-1, 0, 0))

# Front U-shaped street wall (Z = +9.18 .. +10.01, CONTINUOUS straight line at X_L=-2.38 and X_R=+2.38, height 2.45m, NO T-step, NO corner pillars!)
m_muros.add_box(X_L - WALL_T, -0.18, Z_ROOF_END, X_L, FRONT_U_H, Z_FRONT)
m_muros.add_box(X_R, -0.18, Z_ROOF_END, X_R + WALL_T, FRONT_U_H, Z_FRONT)
m_muros.add_box(X_L - WALL_T, -0.18, Z_FRONT, X_R + WALL_T, FRONT_U_H, Z_FRONT + WALL_T)

# 3. Columnas Estructurales: ONLY the 6 symmetric pairs (12 columns total)!
m_cols = MeshBuilder("Columnas", "Columnas simétricas (12)", (0.54, 0.59, 0.66, 1.0), roughness=0.8)
for cz in COL_Z_PAIRS:
    m_cols.add_box(X_L, 0.0, cz - 0.13, X_L + 0.17, WALL_H, cz + 0.13, skip_faces=('-X',))
    m_cols.add_box(X_R - 0.17, 0.0, cz - 0.13, X_R, WALL_H, cz + 0.13, skip_faces=('+X',))

# 4. Tragaluces (2 pozos de luz)
m_trag = MeshBuilder("Tragaluces", "Tragaluces / Pozos de luz (2)", (0.42, 0.72, 0.90, 1.0), roughness=0.7)
CURB_T = 0.09
CURB_H = 0.42
SHAFT_BOT = -1.40

x0, x1, z0, z1 = HOLE_TRAG1
m_trag.add_box(x1, SHAFT_BOT, z0 - CURB_T, x1 + CURB_T, CURB_H, z1 + CURB_T)
m_trag.add_box(x0, SHAFT_BOT, z0 - CURB_T, x1, CURB_H, z0)
m_trag.add_box(x0, SHAFT_BOT, z1, x1, CURB_H, z1 + CURB_T)

x0, x1, z0, z1 = HOLE_TRAG2
m_trag.add_box(x0 - CURB_T, SHAFT_BOT, z0, x0, CURB_H, z1 + CURB_T)
m_trag.add_box(x0, SHAFT_BOT, z1, x1, CURB_H, z1 + CURB_T)

# 5. Escalera (13 peldaños + baranda lateral)
m_stair = MeshBuilder("Escalera", "Escalera (13 peldaños)", (0.68, 0.64, 0.58, 1.0), roughness=0.85)
sx0, sx1, sz0, sz1 = HOLE_STAIR
N_STEPS = 13
step_dz = (sz1 - sz0) / N_STEPS
step_dy = 2.34 / N_STEPS
for s in range(N_STEPS):
    za = sz0 + s * step_dz
    zb = za + step_dz
    y_top = -(s + 1) * step_dy
    y_bot = y_top - 0.18
    m_stair.add_box(sx0, y_bot, za, sx1, y_top, zb)
m_stair.add_box(sx0 - 0.09, -2.34, sz0, sx0, 0.90, sz1 + 0.09)
m_stair.add_box(sx0, -2.34, sz1, sx1, 0.90, sz1 + 0.09)

# 6. Techo (con aberturas de los 2 tragaluces)
m_techo = MeshBuilder("Techo", "Techo (con huecos de tragaluz)", (0.34, 0.38, 0.44, 1.0), roughness=0.9)
add_slab_with_holes(m_techo, X_L - WALL_T, X_R + WALL_T, Z_BACK - WALL_T, Z_ROOF_END, 2.75, 2.88, [HOLE_TRAG1, HOLE_TRAG2])

layers = [m_piso, m_muros, m_cols, m_trag, m_stair, m_techo]

# Export GLB
bin_buf = bytearray()
buffer_views, accessors, materials, meshes, nodes = [], [], [], [], []
for idx, mb in enumerate(layers):
    verts, norms, tris = mb.to_mesh(max_subdiv=None)
    materials.append({
        "name": f"Mat_{mb.name}", "doubleSided": True,
        "pbrMetallicRoughness": {"baseColorFactor": list(mb.color), "metallicFactor": mb.metallic, "roughnessFactor": mb.roughness}
    })
    while len(bin_buf) % 4: bin_buf.append(0)
    pos_off = len(bin_buf)
    xs = [v[0] for v in verts]; ys = [v[1] for v in verts]; zs = [v[2] for v in verts]
    for v in verts: bin_buf.extend(struct.pack("<fff", *v))
    pos_bv = len(buffer_views)
    buffer_views.append({"buffer": 0, "byteOffset": pos_off, "byteLength": len(verts)*12, "target": 34962})
    pos_acc = len(accessors)
    accessors.append({"bufferView": pos_bv, "componentType": 5126, "count": len(verts), "type": "VEC3", "min": [min(xs), min(ys), min(zs)], "max": [max(xs), max(ys), max(zs)]})

    while len(bin_buf) % 4: bin_buf.append(0)
    nrm_off = len(bin_buf)
    for n in norms: bin_buf.extend(struct.pack("<fff", *n))
    nrm_bv = len(buffer_views)
    buffer_views.append({"buffer": 0, "byteOffset": nrm_off, "byteLength": len(norms)*12, "target": 34962})
    nrm_acc = len(accessors)
    accessors.append({"bufferView": nrm_bv, "componentType": 5126, "count": len(norms), "type": "VEC3"})

    while len(bin_buf) % 4: bin_buf.append(0)
    ind_off = len(bin_buf)
    for t in tris: bin_buf.extend(struct.pack("<HHH", *t))
    ind_bv = len(buffer_views)
    buffer_views.append({"buffer": 0, "byteOffset": ind_off, "byteLength": len(tris)*6, "target": 34963})
    ind_acc = len(accessors)
    accessors.append({"bufferView": ind_bv, "componentType": 5123, "count": len(tris)*3, "type": "SCALAR"})

    meshes.append({"name": mb.name, "primitives": [{"attributes": {"POSITION": pos_acc, "NORMAL": nrm_acc}, "indices": ind_acc, "material": idx}]})
    nodes.append({"name": mb.name, "mesh": idx})

while len(bin_buf) % 4: bin_buf.append(0)
gltf_obj = {
    "asset": {"version": "2.0", "generator": "Antigravity Clean CAD Reconstructor"},
    "scene": 0, "scenes": [{"name": "Piso_Limpio", "nodes": list(range(len(nodes)))}],
    "nodes": nodes, "meshes": meshes, "materials": materials,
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

web_data = {
    "meta": {"width_interior": 4.76, "width_exterior": 5.06, "length_interior": 20.59, "wall_height": 2.75, "front_u_height": 2.45},
    "layers": []
}
for mb in layers:
    verts, norms, tris = mb.to_mesh(max_subdiv=0.42)
    web_data["layers"].append({
        "id": mb.name, "label": mb.label, "defaultVisible": mb.name != "Techo",
        "color": [int(mb.color[0]*255), int(mb.color[1]*255), int(mb.color[2]*255)],
        "verts": [round(c, 3) for v in verts for c in v],
        "norms": [round(c, 3) for n in norms for c in n],
        "tris": [idx for t in tris for idx in t],
        "edges": [round(c, 3) for e in mb.edges for c in e]
    })
with open(os.path.join(PROJ_DIR, "piso-limpio.json"), "w") as f:
    json.dump(web_data, f, separators=(",", ":"))
print("Rebuilt symmetric rectangular clean GLB & JSON, bytes:", total)

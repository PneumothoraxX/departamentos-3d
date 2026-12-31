import os, struct, json, math
import bpy
import numpy as np
from mathutils import Vector

# ==============================================================================
# EXTRACTOR 1:1 DESDE piso2_maqueta.blend -> piso-limpio.glb, piso-limpio.json,
# piso-limpio.blend y piso_cpu.bin
# Preserva 100% las dimensiones, muros, vigas, columnas, puertas, ventanas,
# tragaluces, pisos y escaleras reales verificadas en piso2_maqueta.blend!
#
# Sistema centrado para el visor web (Three.js Y-up, coincide en orientacion con
# piso2_planta.png y piso2_isometrica.png):
#   X_web = X_blend - 10.0   (en [-10.00, +10.00]: Izq = Oeste/Ambiente A, Der = Este/Calle)
#   Y_web = Z_blend          (altura: piso = 0.00, muros = 2.37, escalera [-2.73, +2.56])
#   Z_web = 2.5 - Y_blend    (en [-2.50, +2.50]: Arriba -Z = Norte/Escaleras, Abajo +Z = Sur)
# ==============================================================================

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_BLEND = os.path.join(PROJ_DIR, "piso2_maqueta.blend")

bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)

# Polished architectural palette faithful to piso2_maqueta.blend materials
MAT_DEFS = {
    "Piso_neutro":      (0.73, 0.65, 0.55, 1.0, 0.04, 0.82),
    "Muro_exterior":    (0.76, 0.76, 0.75, 1.0, 0.02, 0.88),
    "Muro_interior":    (0.93, 0.92, 0.89, 1.0, 0.02, 0.85),
    "Columnas_y_vigas": (0.55, 0.57, 0.61, 1.0, 0.05, 0.82),
    "Puerta":           (0.54, 0.38, 0.25, 1.0, 0.05, 0.72),
    "Vidrio":           (0.48, 0.78, 0.96, 0.38, 0.10, 0.12),
    "Hueco_marca":      (0.22, 0.62, 0.90, 1.0, 0.05, 0.60),
    "Escalera_mat":     (0.84, 0.82, 0.78, 1.0, 0.04, 0.85),
    "Techo_mat":        (0.32, 0.36, 0.42, 1.0, 0.05, 0.90),
}

COLLECTION_SPECS = [
    ("07_Pisos",                 "Pisos",             "07 · Pisos limpios",           "Piso_neutro",      True),
    ("01_Muros_exteriores",      "Muros_Exteriores",  "01 · Muros exteriores",        "Muro_exterior",    True),
    ("02_Muros_interiores",      "Muros_Interiores",  "02 · Muros interiores",        "Muro_interior",    True),
    ("06_Columnas_y_estructura", "Columnas",          "06 · Columnas estructurales",  "Columnas_y_vigas", True),
    ("09_Vigas",                 "Vigas",             "09 · Vigas bajo losa (5)",     "Columnas_y_vigas", True),
    ("08_Escaleras",             "Escaleras",         "08 · Escaleras (baja y sube)", "Escalera_mat",     True),
    ("03_Puertas",               "Puertas",           "03 · Puertas y marcos (4)",    "Puerta",           True),
    ("04_Ventanas",              "Ventanas",          "04 · Ventanas de vidrio (4)",  "Vidrio",           True),
    ("05_Tragaluces_y_huecos",   "Tragaluces_Huecos", "05 · Tragaluces y huecos",     "Hueco_marca",      True),
]

def bl_to_web(v):
    # Orientation-preserving rigid transform (det = +1 -> face winding stays CCW!)
    # X_w = X_bl - 10.0, Y_w = Z_bl, Z_w = 2.5 - Y_bl
    # Check basis: e1=(1,0,0), e2=(0,0,-1), e3=(0,1,0) -> e1 x e2 = (0,1,0) = e3 (det = +1!)
    return (float(v.x - 10.0), float(v.z), float(2.5 - v.y))

def bl_norm_to_web(n):
    nx, ny, nz = float(n.x), float(n.z), float(-n.y)
    ln = math.sqrt(nx*nx + ny*ny + nz*nz) or 1.0
    return (nx/ln, ny/ln, nz/ln)

def subdiv_quad(p0, p1, p2, p3, max_step):
    if max_step is None:
        return [p0, p1, p2, p3], [(0, 1, 2), (0, 2, 3)]
    lu = max(math.dist(p0, p1), math.dist(p3, p2))
    lv = max(math.dist(p0, p3), math.dist(p1, p2))
    nu = max(1, int(math.ceil(lu / max_step)))
    nv = max(1, int(math.ceil(lv / max_step)))
    verts, tris = [], []
    for iv in range(nv + 1):
        vf = iv / nv
        for iu in range(nu + 1):
            uf = iu / nu
            verts.append((
                (1-uf)*(1-vf)*p0[0] + uf*(1-vf)*p1[0] + uf*vf*p2[0] + (1-uf)*vf*p3[0],
                (1-uf)*(1-vf)*p0[1] + uf*(1-vf)*p1[1] + uf*vf*p2[1] + (1-uf)*vf*p3[1],
                (1-uf)*(1-vf)*p0[2] + uf*(1-vf)*p1[2] + uf*vf*p2[2] + (1-uf)*vf*p3[2],
            ))
    stride = nu + 1
    for iv in range(nv):
        for iu in range(nu):
            a = iv * stride + iu
            b = a + 1
            c = a + stride + 1
            d = a + stride
            tris.append((a, b, c))
            tris.append((a, c, d))
    return verts, tris

extracted_layers = []

for col_name, layer_id, label, fallback_mat, def_vis in COLLECTION_SPECS:
    col = bpy.data.collections.get(col_name)
    if not col:
        print("WARNING: Missing collection", col_name)
        continue
    faces = []   # (verts_poly_web, normal_web, mat_key)
    edges = []   # (x1, y1, z1, x2, y2, z2)
    for obj in col.objects:
        if obj.type != 'MESH' or obj.hide_viewport or obj.hide_render:
            continue
        mw = obj.matrix_world
        m3 = mw.to_3x3().inverted().transposed()
        me = obj.data
        w_verts = [bl_to_web(mw @ vt.co) for vt in me.vertices]

        mat_key = fallback_mat
        if col_name != "08_Escaleras" and me.materials and me.materials[0]:
            mn = me.materials[0].name
            if mn in MAT_DEFS:
                mat_key = mn

        for poly in me.polygons:
            p_pts = [w_verts[vi] for vi in poly.vertices]
            n_w = bl_norm_to_web(m3 @ poly.normal)
            faces.append((p_pts, n_w, mat_key))

        # Extract sharp architectural edges (angle between adjacent polygon normals > 25 deg, or boundary edges)
        edge_polys = {}
        for poly in me.polygons:
            n_w = bl_norm_to_web(m3 @ poly.normal)
            vs = list(poly.vertices)
            for k in range(len(vs)):
                ek = tuple(sorted((vs[k], vs[(k+1) % len(vs)])))
                edge_polys.setdefault(ek, []).append(n_w)
        for (va, vb), nlist in edge_polys.items():
            is_sharp = len(nlist) != 2
            if len(nlist) == 2:
                dot = nlist[0][0]*nlist[1][0] + nlist[0][1]*nlist[1][1] + nlist[0][2]*nlist[1][2]
                if dot < 0.90:
                    is_sharp = True
            if is_sharp:
                pa, pb = w_verts[va], w_verts[vb]
                edges.append((*pa, *pb))

    extracted_layers.append({
        "id": layer_id,
        "label": label,
        "default_mat": fallback_mat,
        "default_visible": def_vis,
        "faces": faces,
        "edges": edges,
    })

# Add clean optional Techo layer (Z_bl in [2.374, 2.50], default hidden, auto-shown in 1st-person Walk mode)
# Holes in ceiling: Tragaluz Ambiente A [0.19..1.09, 3.90..4.80], Tragaluz Bano [7.63..8.94, 0.05..0.78], Escalera sube [15.30..18.895, 3.70..4.95]
TECHO_HOLES = [
    (0.19, 1.09, 3.90, 4.80),
    (7.63, 8.94, 0.05, 0.78),
    (15.30, 18.895, 3.70, 4.95),
]
xs_t = sorted(set([0.0, 20.0] + [x for h in TECHO_HOLES for x in (h[0], h[1])]))
ys_t = sorted(set([0.0, 5.0]  + [y for h in TECHO_HOLES for y in (h[2], h[3])]))
techo_faces, techo_edges = [], []
zb0, zb1 = 2.374, 2.50
for i in range(len(xs_t) - 1):
    xa, xb = xs_t[i], xs_t[i+1]
    xc = 0.5 * (xa + xb)
    for j in range(len(ys_t) - 1):
        ya, yb = ys_t[j], ys_t[j+1]
        yc = 0.5 * (ya + yb)
        if any(hx0 <= xc <= hx1 and hy0 <= yc <= hy1 for (hx0, hx1, hy0, hy1) in TECHO_HOLES):
            continue
        # Bottom face (normal -Y_web = (0, -1, 0)) & Top face (normal +Y_web = (0, 1, 0))
        p00 = bl_to_web(Vector((xa, ya, zb0)))
        p10 = bl_to_web(Vector((xb, ya, zb0)))
        p11 = bl_to_web(Vector((xb, yb, zb0)))
        p01 = bl_to_web(Vector((xa, yb, zb0)))
        # Verify CCW for normal (0,-1,0): u=p10-p00=(dx,0,0), v=p01-p00=(0,0,-dy) -> u x v = (0, +dx*dy, 0) -> reverse!
        techo_faces.append(([p00, p01, p11, p10], (0.0, -1.0, 0.0), "Techo_mat"))
        q00 = bl_to_web(Vector((xa, ya, zb1)))
        q10 = bl_to_web(Vector((xb, ya, zb1)))
        q11 = bl_to_web(Vector((xb, yb, zb1)))
        q01 = bl_to_web(Vector((xa, yb, zb1)))
        techo_faces.append(([q00, q10, q11, q01], (0.0, 1.0, 0.0), "Techo_mat"))

for (xa, ya, xb, yb) in ((0,0,20,0),(20,0,20,5),(20,5,0,5),(0,5,0,0)):
    techo_edges.append((*bl_to_web(Vector((xa, ya, zb1))), *bl_to_web(Vector((xb, yb, zb1)))))

extracted_layers.append({
    "id": "Techo",
    "label": "10 · Techo / Losa superior (2.37 m)",
    "default_mat": "Techo_mat",
    "default_visible": False,
    "faces": techo_faces,
    "edges": techo_edges,
})

def build_layer_geometry(lyr, max_step=None):
    groups = {}
    for (pts, n_w, mat_key) in lyr["faces"]:
        verts, norms, tris = groups.setdefault(mat_key, ([], [], []))
        if len(pts) == 4 and max_step is not None:
            sv, st = subdiv_quad(pts[0], pts[1], pts[2], pts[3], max_step)
            # Check winding against n_w!
            a0, b0, c0 = sv[st[0][0]], sv[st[0][1]], sv[st[0][2]]
            ux, uy, uz = b0[0]-a0[0], b0[1]-a0[1], b0[2]-a0[2]
            vx, vy, vz = c0[0]-a0[0], c0[1]-a0[1], c0[2]-a0[2]
            cx, cy, cz = uy*vz - uz*vy, uz*vx - ux*vz, ux*vy - uy*vx
            flip = (cx*n_w[0] + cy*n_w[1] + cz*n_w[2]) < 0
            base = len(verts)
            verts.extend(sv)
            norms.extend([n_w] * len(sv))
            for (i0, i1, i2) in st:
                tris.append((base+i0, base+i2, base+i1) if flip else (base+i0, base+i1, base+i2))
        else:
            base = len(verts)
            verts.extend(pts)
            norms.extend([n_w] * len(pts))
            for k in range(1, len(pts) - 1):
                a0, b0, c0 = pts[0], pts[k], pts[k+1]
                ux, uy, uz = b0[0]-a0[0], b0[1]-a0[1], b0[2]-a0[2]
                vx, vy, vz = c0[0]-a0[0], c0[1]-a0[1], c0[2]-a0[2]
                cx, cy, cz = uy*vz - uz*vy, uz*vx - ux*vz, ux*vy - uy*vx
                flip = (cx*n_w[0] + cy*n_w[1] + cz*n_w[2]) < 0
                tris.append((base, base+k+1, base+k) if flip else (base, base+k, base+k+1))
    return groups

# ==============================================================================
# EXPORT 1: piso-limpio.glb (Multi-Material GLTF 2.0)
# ==============================================================================
mat_names = list(MAT_DEFS.keys())
mat_idx_map = {k: i for i, k in enumerate(mat_names)}
gltf_materials = []
for k in mat_names:
    r, g, b, a, met, rough = MAT_DEFS[k]
    m_def = {"name": f"Mat_{k}", "doubleSided": True,
             "pbrMetallicRoughness": {"baseColorFactor": [r, g, b, a], "metallicFactor": met, "roughnessFactor": rough}}
    if a < 0.99:
        m_def["alphaMode"] = "BLEND"
    gltf_materials.append(m_def)

bin_buf = bytearray()
buffer_views, accessors, meshes, nodes = [], [], [], []
for lyr in extracted_layers:
    groups = build_layer_geometry(lyr, max_step=None)
    prims = []
    for mat_key, (verts, norms, tris) in groups.items():
        if not tris:
            continue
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
    meshes.append({"name": lyr["id"], "primitives": prims})
    nodes.append({"name": lyr["id"], "mesh": m_i})

while len(bin_buf) % 4: bin_buf.append(0)
gltf_obj = {
    "asset": {"version": "2.0", "generator": "Antigravity Studio (piso2_maqueta 1:1)"},
    "scene": 0,
    "scenes": [{"name": "Piso2_Maqueta_Verificada", "nodes": list(range(len(nodes)))}],
    "nodes": nodes, "meshes": meshes, "materials": gltf_materials,
    "accessors": accessors, "bufferViews": buffer_views, "buffers": [{"byteLength": len(bin_buf)}]
}
json_bytes = json.dumps(gltf_obj, separators=(",", ":")).encode("utf-8")
while len(json_bytes) % 4: json_bytes += b" "
glb_path = os.path.join(PROJ_DIR, "piso-limpio.glb")
with open(glb_path, "wb") as f:
    total_glb = 12 + 8 + len(json_bytes) + 8 + len(bin_buf)
    f.write(struct.pack("<4sII", b"glTF", 2, total_glb))
    f.write(struct.pack("<I4s", len(json_bytes), b"JSON"))
    f.write(json_bytes)
    f.write(struct.pack("<I4s", len(bin_buf), b"BIN\x00"))
    f.write(bin_buf)

# ==============================================================================
# EXPORT 2: piso-limpio.json (Subdivided Web Viewer Geometry + Exact Room Labels)
# ==============================================================================
def lbl_pos(x_bl, y_bl, z_bl=1.15):
    return [round(x_bl - 10.0, 2), round(z_bl, 2), round(2.5 - y_bl, 2)]

web_data = {
    "meta": {
        "title": "2do Piso · Maqueta Real Verificada (Sin Muebles)",
        "branch": "main (piso2_maqueta)",
        "summary": "20.00 m × 5.00 m · Alt. 2.37 m (vigas 2.17 m) · Divisiones, muros, tragaluces y escaleras reales"
    },
    "bounds": {
        "xMin": -10.0, "xMax": 10.0,
        "zMin": -2.5,  "zMax": 2.5,
        "maxH": 2.60
    },
    "labels": [
        {"pos": lbl_pos(2.15, 2.25, 1.15),  "text": "🏠 Ambiente A (17.0 m²)",       "cls": "d2"},
        {"pos": lbl_pos(0.64, 4.35, 0.75),  "text": "☀️ Tragaluz (0.9×0.9m)",        "cls": "sky"},
        {"pos": lbl_pos(5.25, 3.82, 1.15),  "text": "🛏️ Habitación B (6.4 m²)",     "cls": "d2"},
        {"pos": lbl_pos(5.64, 1.32, 1.15),  "text": "🛏️ Dormitorio C (9.2 m²)",     "cls": "d2"},
        {"pos": lbl_pos(8.28, 2.40, 1.15),  "text": "🚿 Baño (3.8 m²)",              "cls": "zone"},
        {"pos": lbl_pos(8.28, 0.42, 0.75),  "text": "☀️ Tragaluz (1.3×0.7m)",        "cls": "sky"},
        {"pos": lbl_pos(12.25, 2.35, 1.15), "text": "🏛️ Sala (29.8 m²)",             "cls": "d1"},
        {"pos": lbl_pos(17.20, 3.08, 1.15), "text": "🚶 Pasillo (4.2 m²)",           "cls": "zone"},
        {"pos": lbl_pos(17.62, 1.20, 1.15), "text": "🛏️ Dormitorio E (10.7 m²)",    "cls": "d1"},
        {"pos": lbl_pos(17.10, 4.32, 1.35), "text": "🪜 Escaleras (Baja 1ro / Sube 3ro)", "cls": "street"}
    ],
    "layers": []
}

SX, SY, SZ = 0.38, 0.80, 0.46
tot_tris = 0
for lyr in extracted_layers:
    subdiv = 0.50 if lyr["id"] in ("Pisos", "Muros_Exteriores", "Muros_Interiores", "Techo") else 0.65
    groups = build_layer_geometry(lyr, max_step=subdiv)
    all_verts, all_tris, all_cols = [], [], []
    for mat_key, (verts, norms, tris) in groups.items():
        if not tris:
            continue
        r0, g0, b0, a0, _, _ = MAT_DEFS[mat_key]
        base = len(all_verts) // 3
        for v in verts:
            all_verts.extend((round(v[0], 3), round(v[1], 3), round(v[2], 3)))
        for (ia, ib, ic) in tris:
            all_tris.extend((base + ia, base + ib, base + ic))
            nx, ny, nz = norms[ia]
            sun_dot = max(0.0, nx*SX + ny*SY + nz*SZ)
            light = min(1.12, max(0.36, 0.58 + 0.16*ny + sun_dot*0.30 + nz*0.04))
            rr = min(255, int(r0 * 255 * light))
            gg = min(255, int(g0 * 255 * light))
            bb = min(255, int(b0 * 255 * light))
            all_cols.append(f"rgba({rr},{gg},{bb},{a0:.2f})" if a0 < 0.99 else f"rgb({rr},{gg},{bb})")

    tot_tris += len(all_tris) // 3
    r0, g0, b0, _, _, _ = MAT_DEFS[lyr["default_mat"]]
    web_data["layers"].append({
        "id": lyr["id"],
        "label": lyr["label"],
        "defaultVisible": lyr["default_visible"],
        "color": [int(r0*255), int(g0*255), int(b0*255)],
        "verts": all_verts,
        "tris": all_tris,
        "triColors": all_cols,
        "edges": [round(c, 3) for e in lyr["edges"] for c in e]
    })

json_path = os.path.join(PROJ_DIR, "piso-limpio.json")
with open(json_path, "w") as f:
    json.dump(web_data, f, separators=(",", ":"))

# ==============================================================================
# EXPORT 3: piso_cpu.bin (Ghost scan directly from 99_Referencia_escaneo in piso2_maqueta.blend!)
# ==============================================================================
ref_col = bpy.data.collections.get("99_Referencia_escaneo")
if ref_col:
    all_v, all_t, all_n = [], [], []
    v_off = 0
    for obj in ref_col.objects:
        if obj.type != 'MESH':
            continue
        mw = obj.matrix_world
        me = obj.data
        me.calc_loop_triangles()
        # Transform each vertex with mw then bl_to_web
        vb = np.array([bl_to_web(mw @ vt.co) for vt in me.vertices], dtype=np.float32)
        tb = np.array([lt.vertices for lt in me.loop_triangles], dtype=np.int32) + v_off
        all_v.append(vb)
        all_t.append(tb)
        v_off += len(vb)
    Vg = np.vstack(all_v)
    Tg = np.vstack(all_t)
    p0, p1, p2 = Vg[Tg[:,0]], Vg[Tg[:,1]], Vg[Tg[:,2]]
    cross = np.cross(p1 - p0, p2 - p0)
    areas = 0.5 * np.linalg.norm(cross, axis=1)
    nu = cross / (2 * areas[:, None] + 1e-12)

    step = max(1, len(Tg) // 55000)
    sel = np.arange(0, len(Tg), step)
    T_sub = Tg[sel]
    nu_sub = nu[sel]
    used_v, new_T = np.unique(T_sub, return_inverse=True)
    V_sub = Vg[used_v]
    new_T = new_T.reshape(-1, 3).astype(np.uint32)

    bin_path = os.path.join(PROJ_DIR, "piso_cpu.bin")
    with open(bin_path, "wb") as f:
        f.write(struct.pack("<II", len(V_sub), len(new_T)))
        f.write(V_sub.astype("<f4").tobytes())
        recs = bytearray()
        for ti in range(len(new_T)):
            a, b, c = int(new_T[ti,0]), int(new_T[ti,1]), int(new_T[ti,2])
            nx_v, ny_v, nz_v = float(nu_sub[ti,0]), float(nu_sub[ti,1]), float(nu_sub[ti,2])
            lt = min(1.0, max(0.38, 0.62 + 0.24*ny_v + 0.14*nx_v + 0.12*nz_v))
            recs.extend(struct.pack("<IIIBBBB", a, b, c, int(165*lt), int(205*lt), int(245*lt), 255))
        f.write(recs)
    print(f"Exported ghost mesh piso_cpu.bin from 99_Referencia_escaneo: tris={len(new_T)}")

# ==============================================================================
# EXPORT 4: Save clean piso-limpio.blend (piso2_maqueta without heavy 99_Referencia_escaneo)
# ==============================================================================
if ref_col:
    for obj in list(ref_col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.collections.remove(ref_col)
for block in list(bpy.data.meshes):
    if block.users == 0:
        bpy.data.meshes.remove(block)
for block in list(bpy.data.materials):
    if block.users == 0:
        bpy.data.materials.remove(block)
for block in list(bpy.data.images):
    if block.users == 0:
        bpy.data.images.remove(block)

clean_blend = os.path.join(PROJ_DIR, "piso-limpio.blend")
bpy.ops.wm.save_as_mainfile(filepath=clean_blend)
print(f"Done! piso-limpio.glb={total_glb} bytes | Web tris={tot_tris} | Saved {clean_blend}")

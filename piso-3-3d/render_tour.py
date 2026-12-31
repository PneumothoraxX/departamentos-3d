import sys, os, math, time
import bpy, bmesh, gpu
from mathutils import Vector

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))

# ==============================================================================
# CINEMATIC WALKTHROUGH WAYPOINTS (glTF / Three.js Y-up coords: X, Y_up, Z)
# Shared 1:1 between Blender 5.3 MP4 and index.html 🎬 Tour Guiado!
# Format: (time_sec, cam_pos=(x,y,z), look_at=(x,y,z), roof_visible, focal_mm)
# Total duration: 48.0 seconds @ 30 fps = 1440 frames
# ==============================================================================
FPS = 30
DURATION = 48.0

WAYPOINTS = [
    # ACTO 1: Subiendo Escalera Comun peldano a peldano -> Galeria Comun (0s - 7.4s)
    ( 0.0, ( 1.89, -0.35,  7.90), ( 1.86,  0.65,  5.30), True,  19.0),
    ( 3.0, ( 1.89,  0.68,  6.50), ( 1.84,  1.38,  4.65), True,  19.0),
    ( 5.6, ( 1.84,  1.56,  5.08), ( 1.68,  1.50,  3.80), True,  19.0),
    ( 7.2, ( 1.76,  1.56,  4.56), ( 0.30,  1.48,  4.56), True,  19.0),

    # ACTO 2: Depa 1 · Puerta -> Cocina/Barra -> Sala -> Balcon Calle -> Bano 1 -> Dorm 1 -> Salida (7.4s - 28.0s)
    ( 9.0, ( 0.52,  1.56,  4.56), (-1.45,  1.32,  5.15), True,  19.0),  # Cruzando centro de puerta Depa 1 (Z=4.56), vista Cocina + Barra
    (11.4, ( 0.16,  1.56,  5.85), (-1.25,  1.28,  7.45), True,  19.0),  # Pasando barra hacia Sala Depa 1
    (13.8, ( 0.05,  1.54,  7.55), (-0.10,  1.32,  9.75), True,  19.0),  # Frente a mampara panoramica mirando Balcon de Calle
    (16.2, (-0.15,  1.54,  8.05), (-1.35,  1.25,  5.55), True,  19.0),  # Giro apreciando Sala + Cocina Americana desde el frente
    (18.6, ( 0.24,  1.56,  4.85), ( 0.18,  1.40,  2.35), True,  19.0),  # Avanzando hacia zona privada Depa 1
    (20.4, ( 0.25,  1.56,  2.48), (-1.50,  1.25,  2.58), True,  19.0),  # Vistazo al Bano 1 por su puerta abierta
    (21.7, ( 0.52,  1.56,  1.82), ( 0.25,  1.35,  0.65), True,  19.0),  # Alineado al centro del vano Dormitorio 1 (X=0.52)
    (23.2, ( 0.22,  1.52,  0.76), (-1.35,  1.05,  0.22), True,  19.0),  # Interior Dormitorio 1 (pasada la hoja de puerta): Cama Queen!
    (24.8, ( 0.20,  1.52,  0.68), (-1.20,  1.05, -1.08), True,  19.0),  # Paneo a Escritorio Home Office + ventana alta
    (26.2, ( 0.52,  1.56,  1.95), ( 0.52,  1.48,  4.56), True,  19.0),  # Saliendo recto por el vano de Dormitorio 1
    (27.4, ( 0.55,  1.56,  4.56), ( 1.78,  1.48,  4.56), True,  19.0),  # Frente a puerta principal Depa 1 antes de salir
    (28.6, ( 1.78,  1.56,  4.48), ( 1.80,  1.46,  1.00), True,  19.0),  # En Galeria Comun mirando hacia Depa 2

    # ACTO 3: Galeria -> Depa 2 · Patio Central -> Comedor/Cocina -> Sala -> Bano 2 -> Suite & Patio Fondo (28.6s - 42.2s)
    (30.8, ( 1.82,  1.56, -0.85), ( 1.80,  1.44, -2.50), True,  19.0),  # Llegando al vano de puerta Depa 2 (X=1.82)
    (32.4, ( 1.68,  1.56, -2.05), (-1.40,  1.20, -2.40), True,  19.0),  # Entrando a Depa 2: Patio Jardin Central acristalado
    (34.4, ( 1.32,  1.54, -3.10), (-1.15,  1.18, -2.45), True,  19.0),  # Comedor 4 personas + Patio Central con plantas y pergola
    (36.4, ( 1.20,  1.54, -4.55), (-1.40,  1.15, -5.15), True,  19.0),  # Cocina Lineal + amplia Sala Luminosa en L
    (38.0, ( 1.02,  1.56, -5.95), ( 1.25,  1.25, -7.85), True,  19.0),  # Vistazo hacia Bano 2 por su puerta
    (39.1, (-0.06,  1.56, -6.30), (-0.25,  1.30, -8.20), True,  19.0),  # Alineado al centro del vano Suite 2 (X=-0.06, Z=-6.82)
    (40.5, (-0.18,  1.50, -7.55), (-1.05,  0.98, -9.48), True,  19.0),  # Interior Suite 2: vista limpia de Cama Queen + closet
    (42.2, (-0.05,  1.48, -8.95), ( 1.35,  1.08, -9.85), True,  19.0),  # Frente a mampara mirando Patio Posterior y Lavanderia!

    # ACTO 4: Pull-back Cinematografico -> Toma Aerea General de toda la planta (42.2s - 48.0s)
    (43.5, (-1.80,  4.80, -8.60), (-0.15,  0.70, -3.20), False, 24.0),  # Se descubre la maqueta y asciende suavemente
    (46.2, (-8.80, 10.60, -7.40), ( 0.00,  0.50, -0.30), False, 30.0),  # Toma aerea general amplia de ambos Minidepartamentos
    (48.0, (-9.40, 11.00, -5.40), ( 0.00,  0.50, -0.30), False, 31.0),  # Cierre orbital cinematografico
]

def lerp(a, b, u):
    return a + (b - a) * u

def smooth_hermite_vec(pts, ts, t):
    t = max(ts[0], min(ts[-1], t))
    n = len(ts)
    idx = n - 2
    for i in range(n - 1):
        if ts[i] <= t <= ts[i+1]:
            idx = i
            break
    dt = max(1e-6, ts[idx+1] - ts[idx])
    u = (t - ts[idx]) / dt
    # Centripetal / monotone tangents so path NEVER overshoots into walls on tight doorway turns!
    out = []
    for k in range(3):
        p1 = pts[idx][k]
        p2 = pts[idx+1][k]
        if idx > 0:
            m1 = 0.5 * ((p2 - p1) / dt + (p1 - pts[idx-1][k]) / max(1e-6, ts[idx] - ts[idx-1])) * dt
        else:
            m1 = (p2 - p1)
        if idx + 2 < n:
            m2 = 0.5 * ((pts[idx+2][k] - p2) / max(1e-6, ts[idx+2] - ts[idx+1]) + (p2 - p1) / dt) * dt
        else:
            m2 = (p2 - p1)
        # Clamp tangent magnitude to prevent overshoot around sharp doorway corners
        delta = p2 - p1
        if delta == 0.0:
            m1 = m2 = 0.0
        else:
            if m1 * delta < 0: m1 = 0.0
            if m2 * delta < 0: m2 = 0.0
            max_m = 2.2 * abs(delta)
            m1 = max(-max_m, min(max_m, m1))
            m2 = max(-max_m, min(max_m, m2))
        u2, u3 = u*u, u*u*u
        h00 = 2*u3 - 3*u2 + 1
        h10 = u3 - 2*u2 + u
        h01 = -2*u3 + 3*u2
        h11 = u3 - u2
        out.append(h00*p1 + h10*m1 + h01*p2 + h11*m2)
    return tuple(out), idx, u

TS = [w[0] for w in WAYPOINTS]
POS_LIST = [w[1] for w in WAYPOINTS]
LOOK_LIST = [w[2] for w in WAYPOINTS]

def sample_tour(t):
    pos, idx, u = smooth_hermite_vec(POS_LIST, TS, t)
    look, _, _ = smooth_hermite_vec(LOOK_LIST, TS, t)
    roof_vis = WAYPOINTS[idx][3] and (t < 42.4)
    focal = lerp(WAYPOINTS[idx][4], WAYPOINTS[min(len(WAYPOINTS)-1, idx+1)][4], u)
    return pos, look, roof_vis, focal

def gltf_to_blender(pt):
    return Vector((pt[0], -pt[2], pt[1]))

def srgb_to_linear(c):
    return ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92

# ==============================================================================
# BUILD CINEMATIC BLENDER SCENE
# ==============================================================================
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(PROJ_DIR, 'piso-limpio.glb'))

# Weld coincident quad vertices once so Freestyle runs cleanly with zero duplicate-edge warnings!
for obj in bpy.data.objects:
    if obj.type == 'MESH':
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
        bm.to_mesh(obj.data)
        bm.free()

sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.render.fps = FPS
sc.frame_start = 1
sc.frame_end = int(DURATION * FPS)

techo_obj = bpy.data.objects.get('Techo')

# Fix sRGB -> Linear gamma on imported materials AND make glass crystal clear!
for mat in bpy.data.materials:
    if not mat.node_tree:
        continue
    bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not bsdf:
        continue
    rgba = list(bsdf.inputs['Base Color'].default_value)
    bsdf.inputs['Base Color'].default_value = (
        srgb_to_linear(rgba[0]),
        srgb_to_linear(rgba[1]),
        srgb_to_linear(rgba[2]),
        rgba[3]
    )
    if 'glass' in mat.name.lower():
        if hasattr(mat, 'surface_render_method'):
            mat.surface_render_method = 'BLENDED'
        bsdf.inputs['Base Color'].default_value = (0.65, 0.88, 0.98, 1.0)
        bsdf.inputs['Alpha'].default_value = 0.11
        bsdf.inputs['Roughness'].default_value = 0.03
        if hasattr(mat, 'use_raytrace_refraction'):
            mat.use_raytrace_refraction = False

# Dark architectural studio background for aerial shot + crisp natural skylight from Sun & Sky!
world = bpy.data.worlds.new("ArchWorld")
sc.world = world
bg = world.node_tree.nodes.get('Background')
if bg:
    bg.inputs[0].default_value = (0.045, 0.062, 0.095, 1.0)
    bg.inputs[1].default_value = 1.0

# Use GPU EEVEE fast GI / shadows instead of single-threaded CPU Freestyle so 1440 frames @ 1080p fly on GTX 1650!
sc.render.use_freestyle = False
if hasattr(sc.eevee, 'use_shadows'):
    sc.eevee.use_shadows = True
if hasattr(sc.eevee, 'shadow_ray_count'):
    sc.eevee.shadow_ray_count = 1
if hasattr(sc.eevee, 'shadow_step_count'):
    sc.eevee.shadow_step_count = 3
if hasattr(sc.eevee, 'shadow_resolution_scale'):
    sc.eevee.shadow_resolution_scale = 0.55
if hasattr(sc.eevee, 'use_raytracing'):
    sc.eevee.use_raytracing = False

# Warm Golden-Hour Sun casting natural light through Balcony & Open Patios
sun_data = bpy.data.lights.new(name="SunLight", type='SUN')
sun_data.energy = 3.2
sun_data.color = (1.0, 0.93, 0.83)
sun_data.angle = math.radians(4.0)
sun_obj = bpy.data.objects.new(name="SunLight", object_data=sun_data)
sc.collection.objects.link(sun_obj)
sun_obj.rotation_euler = (math.radians(34), math.radians(-26), math.radians(24))

# Soft cool fill sun from opposite sky angle (shadowless fill so exterior aerial shot has rich 3D shading!)
fill_data = bpy.data.lights.new(name="SkyFill", type='SUN')
fill_data.energy = 1.05
fill_data.color = (0.76, 0.86, 1.0)
fill_data.use_shadow = False
fill_obj = bpy.data.objects.new(name="SkyFill", object_data=fill_data)
sc.collection.objects.link(fill_obj)
fill_obj.rotation_euler = (math.radians(48), math.radians(140), math.radians(-30))

# Realistic warm interior LED ceiling lights (balanced 16W - 32W radiant flux -> zero wall blowout!)
INTERIOR_LIGHTS = [
    ( 1.82, 2.50,  6.40, 22.0, 1.1, (1.0, 0.92, 0.82)),  # Escalera
    ( 1.78, 2.50,  1.60, 20.0, 1.3, (1.0, 0.92, 0.82)),  # Galeria Comun
    (-0.65, 2.58,  7.25, 34.0, 1.7, (1.0, 0.91, 0.80)),  # Depa 1 Sala
    (-0.95, 2.58,  4.65, 28.0, 1.4, (1.0, 0.94, 0.85)),  # Depa 1 Cocina
    (-1.10, 2.58,  2.55, 18.0, 0.8, (0.96, 0.97, 1.00)), # Depa 1 Bano
    (-0.75, 2.58,  0.20, 30.0, 1.5, (1.0, 0.90, 0.78)),  # Depa 1 Dormitorio
    (-1.55, 2.65, -2.40, 26.0, 1.3, (0.85, 0.94, 1.00)), # Patio Central Skylight boost
    ( 0.80, 2.58, -2.80, 28.0, 1.4, (1.0, 0.93, 0.84)),  # Depa 2 Comedor/Cocina
    (-0.85, 2.58, -5.05, 34.0, 1.7, (1.0, 0.91, 0.80)),  # Depa 2 Sala
    ( 1.35, 2.58, -7.95, 16.0, 0.8, (0.96, 0.97, 1.00)), # Depa 2 Bano
    (-0.85, 2.58, -8.55, 30.0, 1.5, (1.0, 0.90, 0.78)),  # Depa 2 Suite
    (-0.10, 2.65,  9.45, 32.0, 1.8, (0.90, 0.96, 1.00)), # Balcon Calle daylight boost
    ( 1.25, 2.65, -9.75, 24.0, 1.2, (0.85, 0.94, 1.00)), # Patio Posterior Skylight boost
]
for li, (lx, ly, lz, watts, sz, col) in enumerate(INTERIOR_LIGHTS):
    ld = bpy.data.lights.new(name=f"RoomLight_{li}", type='AREA')
    ld.energy = watts
    ld.size = sz
    ld.color = col
    # Keep shadows strictly on SunLight so interior area fill lights render 6x faster in EEVEE Next!
    ld.use_shadow = False
    lo = bpy.data.objects.new(name=f"RoomLight_{li}", object_data=ld)
    sc.collection.objects.link(lo)
    lo.location = gltf_to_blender((lx, ly, lz))

try:
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    sc.view_settings.view_transform = 'Filmic'
sc.view_settings.exposure = 0.35

# Camera + Track-To Target
cam_data = bpy.data.cameras.new("TourCam")
cam_data.lens = 19.0
cam_data.sensor_width = 36.0
cam_data.clip_start = 0.08
cam_data.clip_end = 120.0
cam_obj = bpy.data.objects.new("TourCam", cam_data)
sc.collection.objects.link(cam_obj)
sc.camera = cam_obj

target_obj = bpy.data.objects.new("TourTarget", None)
sc.collection.objects.link(target_obj)

trk = cam_obj.constraints.new(type='TRACK_TO')
trk.target = target_obj
trk.track_axis = 'TRACK_NEGATIVE_Z'
trk.up_axis = 'UP_Y'

# Verify wall clearance across all 1440 frames
min_wall_dist = 999.0
worst_frame = -1
check_objs = [bpy.data.objects[n] for n in ('Muros_Perimetrales', 'Muros_Nuevos', 'Columnas') if n in bpy.data.objects]

total_frames = int(DURATION * FPS)
for f in range(1, total_frames + 1):
    t = (f - 1) / FPS
    pos_g, look_g, roof_vis, focal = sample_tour(t)
    pos_b = gltf_to_blender(pos_g)
    look_b = gltf_to_blender(look_g)

    cam_obj.location = pos_b
    cam_obj.keyframe_insert(data_path="location", frame=f)
    target_obj.location = look_b
    target_obj.keyframe_insert(data_path="location", frame=f)
    cam_data.lens = focal
    cam_data.keyframe_insert(data_path="lens", frame=f)

    if techo_obj:
        techo_obj.hide_render = not roof_vis
        techo_obj.hide_viewport = not roof_vis
        techo_obj.keyframe_insert(data_path="hide_render", frame=f)
        techo_obj.keyframe_insert(data_path="hide_viewport", frame=f)

    if roof_vis and f > int(7.3 * FPS):
        for co in check_objs:
            ok, closest, _, _ = co.closest_point_on_mesh(pos_b)
            if ok:
                d = (closest - pos_b).length
                if d < min_wall_dist:
                    min_wall_dist = d
                    worst_frame = f

print(f"Minimum camera-to-wall clearance across interior walkthrough: {min_wall_dist*100:.1f} cm (at frame {worst_frame}, t={(worst_frame-1)/FPS:.1f}s)")

preview_mode = "--preview" in sys.argv
if preview_mode:
    sc.render.resolution_x = 960
    sc.render.resolution_y = 540
    sc.eevee.taa_render_samples = 12
    sc.render.image_settings.file_format = 'PNG'
    test_times = [2.4, 13.8, 23.2, 33.8, 40.8, 46.8]
    out_dir = os.path.join(PROJ_DIR, '.preview_frames')
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    for i, ts in enumerate(test_times):
        fr = max(1, min(total_frames, int(ts * FPS) + 1))
        sc.frame_set(fr)
        sc.render.filepath = f"{out_dir}/preview_{i}.png"
        t_f = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"Rendered preview {i} (t={ts}s, frame={fr}) in {time.time()-t_f:.2f}s")
    print(f"All 6 previews done in {time.time()-t0:.2f}s")
else:
    try:
        print("Active GPU Renderer:", gpu.platform.backend_type_get(), gpu.platform.renderer_get())
    except Exception as e:
        print("GPU info:", e)
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    sc.eevee.taa_render_samples = 4
    frames_dir = '/tmp/piso3_1080p_frames'
    os.makedirs(frames_dir, exist_ok=True)
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 94
    sc.render.use_file_extension = True
    sc.render.filepath = f"{frames_dir}/frame_####"
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(PROJ_DIR, 'recorrido-tercer-piso.blend'))
    t0 = time.time()
    bpy.ops.render.render(animation=True)
    print(f"Full {total_frames}-frame 1080p animation rendered in {time.time()-t0:.1f}s")

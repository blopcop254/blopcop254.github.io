"""
build_portfolio_scene.py
------------------------
Builds a stylized, low-poly, web-ready 3D cutaway studio house interior
in Blender 4.4 for Dickens Oduor's interactive Data Analytics & Data Science
portfolio (Three.js / React Three Fiber).

Outputs:
  - portfolio_house.blend
  - portfolio_house.glb
  - camera_markers.json (Blender Z-up & Three.js Y-up coordinates)
  - renders/*.png (establishing & per-zone verification renders)

Run headless:
  "C:\Program Files\Blender Foundation\Blender 4.4\blender.exe" --background --python build_portfolio_scene.py
"""

import os
import json
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

# =============================================================================
# PATHS & CONSTANTS
# =============================================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
RENDER_DIR = os.path.join(BASE_DIR, "renders")
os.makedirs(RENDER_DIR, exist_ok=True)

BLEND_OUT = os.path.join(BASE_DIR, "portfolio_house.blend")
GLB_OUT = os.path.join(BASE_DIR, "portfolio_house.glb")
MARKERS_OUT = os.path.join(BASE_DIR, "camera_markers.json")

# Room dimensions (meters). World origin (0,0,0) = center of interior floor top.
ROOM_W = 8.4          # X: -4.2 to +4.2
ROOM_D = 6.8          # Y: -3.4 to +3.4
HALF_W = ROOM_W / 2.0
HALF_D = ROOM_D / 2.0
WALL_T = 0.24
WALL_H = 3.35
FLOOR_T = 0.24

# =============================================================================
# SCENE RESET & COLLECTIONS
# =============================================================================
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col

def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)

# =============================================================================
# MATERIAL HELPERS (PURE glTF-FRIENDLY PRINCIPLED BSDF ONLY)
# =============================================================================
_mat_cache = {}

def hex_to_rgba(hex_str, alpha=1.0):
    h = hex_str.lstrip("#")
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0
    # Convert sRGB to linear
    def s2l(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (s2l(r), s2l(g), s2l(b), alpha)

def make_mat(name, color="#CCCCCC", roughness=0.65, metallic=0.0,
             emission=None, emission_strength=0.0, alpha=1.0):
    if name in _mat_cache:
        return _mat_cache[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hex_to_rgba(color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "blend_method"):
            try:
                mat.blend_method = "BLEND"
            except Exception:
                pass
    if emission is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = hex_to_rgba(emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    _mat_cache[name] = mat
    return mat

def make_image_mat(name, tex_filename, roughness=0.35, emission_strength=0.0):
    if name in _mat_cache:
        return _mat_cache[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0

    tex_path = os.path.join(TEX_DIR, tex_filename)
    img = bpy.data.images.load(tex_path, check_existing=True)
    img.pack()

    tex_node = nt.nodes.new("ShaderNodeTexImage")
    tex_node.image = img
    tex_node.extension = "CLIP"
    tex_node.location = (-320, 260)

    nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])
    if emission_strength > 0.0:
        nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    _mat_cache[name] = mat
    return mat

# =============================================================================
# GEOMETRY BUILDERS (CLEAN LOW-POLY BEVELED PRIMITIVES)
# =============================================================================
def create_beveled_box(name, size, center, col, mat, bevel=0.012, segments=2, rot=(0, 0, 0)):
    sx, sy, sz = size
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)))
    if bevel > 0.0:
        max_b = min(sx, sy, sz) * 0.42
        b = min(bevel, max_b)
        bmesh.ops.bevel(
            bm, geom=list(bm.edges), offset=b, segments=segments,
            affect="EDGES", clamp_overlap=True, profile=0.5
        )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.rotation_euler = Euler(rot, "XYZ")
    obj.data.materials.append(mat)
    # Smooth shading only for rounder bevels; keep low-poly flat where bevel==0
    if bevel > 0.0 and segments >= 2:
        for poly in obj.data.polygons:
            poly.use_smooth = False
    link_obj(obj, col)
    return obj

def create_cylinder(name, radius, depth, center, col, mat, verts=20, bevel=0.0, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=verts,
        radius1=radius, radius2=radius, depth=depth
    )
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm, geom=list(bm.edges), offset=bevel, segments=2,
            affect="EDGES", clamp_overlap=True
        )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.rotation_euler = Euler(rot, "XYZ")
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    link_obj(obj, col)
    return obj

def create_cone(name, r1, r2, depth, center, col, mat, verts=20, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=verts,
        radius1=r1, radius2=r2, depth=depth
    )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.rotation_euler = Euler(rot, "XYZ")
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    link_obj(obj, col)
    return obj

def create_uv_plane(name, width, height, center, col, mat, rot=(0, 0, 0)):
    """Plane in local XZ facing -Y (front normal = (0, -1, 0)) with upright 0..1 UVs."""
    hw, hh = width / 2.0, height / 2.0
    bm = bmesh.new()
    v0 = bm.verts.new((-hw, 0.0, -hh))
    v1 = bm.verts.new(( hw, 0.0, -hh))
    v2 = bm.verts.new(( hw, 0.0,  hh))
    v3 = bm.verts.new((-hw, 0.0,  hh))
    face = bm.faces.new((v0, v1, v2, v3))
    uv_layer = bm.loops.layers.uv.new("UVMap")
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(face.loops, uvs):
        loop[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # Ensure normal faces -Y (toward viewer in front of the wall)
    face.normal_update()
    if face.normal.y > 0:
        bmesh.ops.reverse_faces(bm, faces=[face])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.rotation_euler = Euler(rot, "XYZ")
    obj.data.materials.append(mat)
    link_obj(obj, col)
    return obj

def join_objects(objs, final_name, col, origin_world=None):
    """Join a list of mesh objects into one single cleanly named mesh object."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = final_name
    joined.data.name = final_name
    link_obj(joined, col)
    if origin_world is not None:
        bpy.context.scene.cursor.location = Vector(origin_world)
        bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    bpy.ops.object.select_all(action="DESELECT")
    return joined

def apply_all_mesh_transforms():
    """Apply rotation and scale on all mesh objects for clean glTF export."""
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.data.objects:
        if obj.type == "MESH":
            obj.select_set(True)
    if bpy.context.selected_objects:
        bpy.context.view_layer.objects.active = bpy.context.selected_objects[0]
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.object.select_all(action="DESELECT")

def build_plant(prefix, base_pos, scale, col, pot_mat, soil_mat, leaf_mat, leaf_dark_mat, count=7):
    bx, by, bz = base_pos
    objs = []
    pot_h = 0.34 * scale
    pot_r1 = 0.14 * scale
    pot_r2 = 0.19 * scale
    objs.append(create_cone(f"{prefix}_pot", pot_r1, pot_r2, pot_h,
                            (bx, by, bz + pot_h / 2.0), col, pot_mat, verts=16))
    objs.append(create_cylinder(f"{prefix}_rim", pot_r2 * 1.05, 0.045 * scale,
                                (bx, by, bz + pot_h - 0.02 * scale), col, pot_mat, verts=16))
    objs.append(create_cylinder(f"{prefix}_soil", pot_r2 * 0.88, 0.02 * scale,
                                (bx, by, bz + pot_h - 0.015 * scale), col, soil_mat, verts=14))

    for i in range(count):
        ang = (2.0 * math.pi * i) / count + 0.3
        tier = 0 if i % 2 == 0 else 1
        stem_h = (0.28 + tier * 0.16) * scale
        tilt = (0.58 if tier == 0 else 0.36)
        dx = math.cos(ang) * (0.09 + tier * 0.03) * scale
        dy = math.sin(ang) * (0.09 + tier * 0.03) * scale
        # Stem
        objs.append(create_cylinder(
            f"{prefix}_stem_{i}", 0.010 * scale, stem_h,
            (bx + dx * 0.55, by + dy * 0.55, bz + pot_h + stem_h * 0.42),
            col, leaf_dark_mat, verts=8,
            rot=(math.sin(ang) * tilt * 0.5, -math.cos(ang) * tilt * 0.5, 0.0)
        ))
        # Stylized broad low-poly leaf blade
        lx = bx + dx * 1.55
        ly = by + dy * 1.55
        lz = bz + pot_h + stem_h * 0.85
        leaf = create_beveled_box(
            f"{prefix}_leaf_{i}",
            (0.14 * scale, 0.28 * scale, 0.014 * scale),
            (lx, ly, lz), col, leaf_mat if tier == 0 else leaf_dark_mat,
            bevel=0.005 * scale, segments=1,
            rot=(tilt + 0.22, 0.0, ang - math.pi / 2.0)
        )
        objs.append(leaf)
    return join_objects(objs, prefix, col, origin_world=(bx, by, bz))

# =============================================================================
# MAIN BUILD
# =============================================================================
def build_scene():
    clear_scene()

    # Scene units & render settings
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    # Collections (exact names requested)
    col_arch = get_or_create_collection("Architecture")
    col_furn = get_or_create_collection("Furniture_Static")
    col_inter = get_or_create_collection("Interactive_Objects")
    col_light = get_or_create_collection("Lighting")
    col_cam = get_or_create_collection("Cameras_Markers")

    # -------------------------------------------------------------------------
    # PALETTE (Warm Minimalist Architectural Studio — matching uploaded mood)
    # -------------------------------------------------------------------------
    m_plaster      = make_mat("MAT_Plaster_Warm",     "#F1ECE3", roughness=0.88)
    m_plaster_ext  = make_mat("MAT_Plaster_Exterior", "#DFD9CE", roughness=0.85)
    m_oak          = make_mat("MAT_Oak_Warm",         "#BD8E5E", roughness=0.58)
    m_oak_light    = make_mat("MAT_Oak_Floor",        "#C49A6E", roughness=0.60)
    m_walnut       = make_mat("MAT_Walnut_Dark",      "#6E4B2E", roughness=0.55)
    m_charcoal     = make_mat("MAT_Charcoal_Trim",    "#222A33", roughness=0.45, metallic=0.18)
    m_metal_black  = make_mat("MAT_Metal_Black",      "#181D24", roughness=0.38, metallic=0.65)
    m_silver       = make_mat("MAT_Aluminum_Silver",  "#C4CBD3", roughness=0.30, metallic=0.82)
    m_brass        = make_mat("MAT_Brass_Gold",       "#D9A842", roughness=0.26, metallic=0.90)
    m_glass        = make_mat("MAT_Glass_Window",     "#CBE8F5", roughness=0.06, metallic=0.05, alpha=0.20)
    m_glass_dark   = make_mat("MAT_Glass_Server",     "#132230", roughness=0.10, metallic=0.15, alpha=0.55)
    m_grass        = make_mat("MAT_Grass_Stylized",   "#6E8E5A", roughness=0.92)
    m_stone        = make_mat("MAT_Stone_Step",       "#CFCAC2", roughness=0.82)
    m_rug          = make_mat("MAT_Rug_Cream",        "#E6DFD3", roughness=0.94)
    m_sofa         = make_mat("MAT_Sofa_Taupe",       "#8A857C", roughness=0.88)
    m_pillow_teal  = make_mat("MAT_Pillow_Teal",      "#0E8A96", roughness=0.82)
    m_pillow_amber = make_mat("MAT_Pillow_Amber",     "#D49A3A", roughness=0.82)
    m_pillow_cream = make_mat("MAT_Pillow_Cream",     "#EFEAE1", roughness=0.86)
    m_pot_cream    = make_mat("MAT_Pot_Ceramic",      "#E7E0D5", roughness=0.52)
    m_pot_terra    = make_mat("MAT_Pot_Terracotta",   "#B76E4F", roughness=0.72)
    m_soil         = make_mat("MAT_Soil",             "#493529", roughness=0.95)
    m_leaf         = make_mat("MAT_Leaf_Green",       "#4A7C4A", roughness=0.62)
    m_leaf_dark    = make_mat("MAT_Leaf_Dark",        "#2F5B35", roughness=0.66)
    m_chair_fab    = make_mat("MAT_Chair_Fabric",     "#394452", roughness=0.82)
    m_desk_mat     = make_mat("MAT_Desk_Mat",         "#242E3A", roughness=0.78)
    m_white_mat    = make_mat("MAT_Frame_Mat",        "#F7F4EF", roughness=0.80)
    m_mug          = make_mat("MAT_Ceramic_Teal",     "#1D7A85", roughness=0.35)
    m_book_navy    = make_mat("MAT_Book_Navy",        "#1D3557", roughness=0.75)
    m_book_teal    = make_mat("MAT_Book_Teal",        "#2A9D8F", roughness=0.75)
    m_book_amber   = make_mat("MAT_Book_Amber",       "#E09F3E", roughness=0.75)
    m_book_cream   = make_mat("MAT_Book_Cream",       "#E9E1D3", roughness=0.78)
    m_lamp_glow    = make_mat("MAT_Lamp_Glow",        "#FFE8B8", roughness=0.25, emission="#FFD27D", emission_strength=6.0)
    m_led_cyan     = make_mat("MAT_LED_Cyan",         "#38BDF8", roughness=0.18, emission="#38BDF8", emission_strength=6.5)
    m_led_teal     = make_mat("MAT_LED_Teal",         "#14B8A6", roughness=0.18, emission="#14B8A6", emission_strength=5.2)

    # Image Materials (packed into .blend & embedded in .glb!)
    m_img_welcome  = make_image_mat("MAT_Screen_Welcome",  "welcome_poster.png",  roughness=0.55, emission_strength=0.18)
    m_img_cv       = make_image_mat("MAT_Screen_CV",       "cv_tablet.png",       roughness=0.22, emission_strength=0.55)
    m_img_github   = make_image_mat("MAT_Screen_GitHub",   "github_sign.png",     roughness=0.35, emission_strength=0.38)
    m_img_powerbi  = make_image_mat("MAT_Screen_PowerBI",  "monitor_powerbi.png", roughness=0.18, emission_strength=0.72)
    m_img_sql      = make_image_mat("MAT_Screen_SQL",      "monitor_sql.png",     roughness=0.18, emission_strength=0.80)
    m_img_excel    = make_image_mat("MAT_Screen_Excel",    "laptop_excel.png",    roughness=0.18, emission_strength=0.68)
    m_img_wb       = make_image_mat("MAT_Screen_MLBoard",  "whiteboard_ml.png",   roughness=0.28, emission_strength=0.20)
    m_img_cert     = make_image_mat("MAT_Screen_CertALX",  "cert_alx.png",        roughness=0.45, emission_strength=0.22)

    # =========================================================================
    # 1. ARCHITECTURE
    # =========================================================================
    # Subtle stylized diorama lawn base under house plinth
    create_beveled_box("ARCH_Lawn_Base", (ROOM_W + 1.5, ROOM_D + 1.6, 0.14),
                       (-0.12, -0.05, -0.37), col_arch, m_grass, bevel=0.03)
    # Architectural foundation plinth
    create_beveled_box("ARCH_Plinth", (ROOM_W + 0.56, ROOM_D + 0.56, 0.16),
                       (-0.08, 0.06, -0.24), col_arch, m_charcoal, bevel=0.015)
    # Main interior oak floor (TOP SURFACE = EXACT Z = 0.0!)
    create_beveled_box("ARCH_Floor_Oak", (ROOM_W, ROOM_D, FLOOR_T),
                       (0.0, 0.0, -FLOOR_T / 2.0), col_arch, m_oak_light, bevel=0.008)
    # Subtle plank divider grooves (low visual weight flush strips along X)
    plank_objs = []
    for i in range(1, 12):
        py = -HALF_D + i * (ROOM_D / 12.0)
        plank_objs.append(create_beveled_box(
            f"plank_{i}", (ROOM_W - 0.04, 0.012, 0.004), (0.0, py, 0.001), col_arch, m_oak, bevel=0.0
        ))
    join_objects(plank_objs, "ARCH_Floor_PlankLines", col_arch, origin_world=(0, 0, 0))

    # Front architectural stone entry lip (echoing modern patio step in reference image)
    create_beveled_box("ARCH_Entry_Step", (2.6, 0.56, 0.14),
                       (-2.65, -HALF_D - 0.30, -0.22), col_arch, m_stone, bevel=0.015)
    create_beveled_box("ARCH_Stepping_Stone_1", (0.85, 0.42, 0.05),
                       (-2.65, -HALF_D - 0.72, -0.28), col_arch, m_stone, bevel=0.01)

    # Low crisp cutaway edge curbs along OPEN walls (front -Y, right +X)
    create_beveled_box("ARCH_Curb_Front", (ROOM_W + 0.10, 0.10, 0.10),
                       (0.0, -HALF_D - 0.03, -0.02), col_arch, m_charcoal, bevel=0.01)
    create_beveled_box("ARCH_Curb_Right", (0.10, ROOM_D + 0.10, 0.10),
                       (HALF_W + 0.03, 0.0, -0.02), col_arch, m_charcoal, bevel=0.01)

    # Back Wall (+Y) built cleanly around large window opening:
    # Window hole: X in [-1.20, 1.15], Z in [0.76, 2.74]
    win_x0, win_x1 = -1.20, 1.15
    win_z0, win_z1 = 0.76, 2.74
    back_y = HALF_D + WALL_T / 2.0

    # Left segment of back wall (covers X: -4.44 to -1.20)
    lw_x0, lw_x1 = -HALF_W - WALL_T, win_x0
    create_beveled_box("ARCH_BackWall_Left", (lw_x1 - lw_x0, WALL_T, WALL_H),
                       ((lw_x0 + lw_x1) / 2.0, back_y, WALL_H / 2.0), col_arch, m_plaster, bevel=0.01)
    # Right segment of back wall (covers X: 1.15 to 4.20)
    rw_x0, rw_x1 = win_x1, HALF_W + 0.08
    create_beveled_box("ARCH_BackWall_Right", (rw_x1 - rw_x0, WALL_T, WALL_H),
                       ((rw_x0 + rw_x1) / 2.0, back_y, WALL_H / 2.0), col_arch, m_plaster, bevel=0.01)
    # Under-window wall sill segment
    create_beveled_box("ARCH_BackWall_WinBottom", (win_x1 - win_x0, WALL_T, win_z0),
                       ((win_x0 + win_x1) / 2.0, back_y, win_z0 / 2.0), col_arch, m_plaster, bevel=0.01)
    # Above-window header segment
    create_beveled_box("ARCH_BackWall_WinTop", (win_x1 - win_x0, WALL_T, WALL_H - win_z1),
                       ((win_x0 + win_x1) / 2.0, back_y, (win_z1 + WALL_H) / 2.0), col_arch, m_plaster, bevel=0.01)

    # Left Wall (-X, covers Y: -3.48 to +3.64)
    left_x = -HALF_W - WALL_T / 2.0
    create_beveled_box("ARCH_LeftWall", (WALL_T, ROOM_D + WALL_T + 0.08, WALL_H),
                       (left_x, WALL_T / 2.0 - 0.04, WALL_H / 2.0), col_arch, m_plaster, bevel=0.01)

    # Modern charcoal top fascia / roof-edge beam capping both standing walls
    create_beveled_box("ARCH_Fascia_Back", (ROOM_W + WALL_T + 0.42, WALL_T + 0.34, 0.22),
                       (-0.08, back_y, WALL_H + 0.11), col_arch, m_charcoal, bevel=0.016)
    create_beveled_box("ARCH_Fascia_Left", (WALL_T + 0.34, ROOM_D + WALL_T + 0.38, 0.22),
                       (left_x, WALL_T / 2.0 + 0.02, WALL_H + 0.11), col_arch, m_charcoal, bevel=0.016)

    # Baseboards (charcoal crisp trim)
    create_beveled_box("ARCH_Baseboard_Back", (ROOM_W, 0.035, 0.10),
                       (0.0, HALF_D - 0.0175, 0.05), col_arch, m_charcoal, bevel=0.004)
    create_beveled_box("ARCH_Baseboard_Left", (0.035, ROOM_D, 0.10),
                       (-HALF_W + 0.0175, 0.0, 0.05), col_arch, m_charcoal, bevel=0.004)

    # Large Window Frame, Mullions, Oak Sill, & Transparent Glass
    win_cx = (win_x0 + win_x1) / 2.0
    win_cz = (win_z0 + win_z1) / 2.0
    win_w = win_x1 - win_x0
    win_h = win_z1 - win_z0
    wframe = []
    ft = 0.06
    wframe.append(create_beveled_box("wf_top", (win_w, WALL_T + 0.02, ft), (win_cx, back_y, win_z1 - ft/2), col_arch, m_charcoal, bevel=0.005))
    wframe.append(create_beveled_box("wf_bot", (win_w, WALL_T + 0.02, ft), (win_cx, back_y, win_z0 + ft/2), col_arch, m_charcoal, bevel=0.005))
    wframe.append(create_beveled_box("wf_l",   (ft, WALL_T + 0.02, win_h), (win_x0 + ft/2, back_y, win_cz), col_arch, m_charcoal, bevel=0.005))
    wframe.append(create_beveled_box("wf_r",   (ft, WALL_T + 0.02, win_h), (win_x1 - ft/2, back_y, win_cz), col_arch, m_charcoal, bevel=0.005))
    # 2 vertical mullions dividing window into 3 modern bays
    for frac in (1/3, 2/3):
        mx = win_x0 + win_w * frac
        wframe.append(create_beveled_box(f"wf_m_{frac:.2f}", (0.045, 0.09, win_h - ft), (mx, back_y, win_cz), col_arch, m_charcoal, bevel=0.004))
    # Horizontal subtle transom bar
    wframe.append(create_beveled_box("wf_transom", (win_w - ft, 0.07, 0.04), (win_cx, back_y, win_z1 - 0.56), col_arch, m_charcoal, bevel=0.004))
    join_objects(wframe, "ARCH_Window_Frame", col_arch, origin_world=(win_cx, back_y, win_cz))

    create_beveled_box("ARCH_Window_Sill", (win_w + 0.14, WALL_T + 0.12, 0.048),
                       (win_cx, back_y - 0.04, win_z0 + 0.024), col_arch, m_oak, bevel=0.008)
    create_beveled_box("ARCH_Window_Glass", (win_w - 0.10, 0.018, win_h - 0.10),
                       (win_cx, back_y + 0.02, win_cz), col_arch, m_glass, bevel=0.0)

    # Signature Warm Oak Vertical Slat Panels (echoing uploaded reference image!)
    def build_slat_panel(name, axis, start, end, fixed_pos, z0, z1, count):
        slats = []
        span = end - start
        step = span / count
        slat_w = step * 0.54
        h = z1 - z0
        zc = (z0 + z1) / 2.0
        for i in range(count):
            p = start + (i + 0.5) * step
            if axis == "X":
                slats.append(create_beveled_box(f"{name}_{i}", (slat_w, 0.036, h), (p, fixed_pos, zc), col_arch, m_oak, bevel=0.004, segments=1))
            else:
                slats.append(create_beveled_box(f"{name}_{i}", (0.036, slat_w, h), (fixed_pos, p, zc), col_arch, m_oak, bevel=0.004, segments=1))
        return join_objects(slats, name, col_arch)

    build_slat_panel("ARCH_WoodSlats_Welcome", "X", -4.02, -1.48, HALF_D - 0.018, 0.10, WALL_H - 0.04, 22)
    build_slat_panel("ARCH_WoodSlats_Desk",    "X",  1.38,  4.06, HALF_D - 0.018, 0.10, WALL_H - 0.04, 23)
    build_slat_panel("ARCH_WoodSlats_GitHub",  "Y",  0.18,  2.36, -HALF_W + 0.018, 0.10, WALL_H - 0.04, 19)

    # Exterior stylized shrubs/planters behind the lawn edge (framing the window)
    build_plant("ARCH_ExtPlant_1", (-0.65, HALF_D + 0.62, -0.30), 1.45, col_arch, m_stone, m_soil, m_leaf, m_leaf_dark, count=8)
    build_plant("ARCH_ExtPlant_2", ( 0.68, HALF_D + 0.62, -0.30), 1.25, col_arch, m_stone, m_soil, m_leaf, m_leaf_dark, count=7)
    build_plant("ARCH_ExtPlant_Entry", (-3.85, -HALF_D - 0.42, -0.30), 1.05, col_arch, m_pot_terra, m_soil, m_leaf, m_leaf_dark, count=7)

    # =========================================================================
    # 2. FURNITURE_STATIC (Zones 1, 2, 3, 4)
    # =========================================================================
    # --- Zone 1: Living / Welcome Area ---
    create_beveled_box("FURN_Rug", (3.25, 2.35, 0.024),
                       (-2.35, 0.95, 0.012), col_furn, m_rug, bevel=0.008)

    # Low modern sofa (centered X=-2.70, Y=2.48, facing -Y)
    sofa = []
    sx, sy = -2.70, 2.48
    # Legs
    for lx in (-0.98, 0.98):
        for ly in (-0.34, 0.34):
            sofa.append(create_cylinder(f"sf_leg_{lx}_{ly}", 0.026, 0.14, (sx + lx, sy + ly, 0.07), col_furn, m_walnut, verts=12))
    # Base plinth
    sofa.append(create_beveled_box("sf_base", (2.22, 0.88, 0.15), (sx, sy, 0.215), col_furn, m_sofa, bevel=0.025))
    # Backrest
    sofa.append(create_beveled_box("sf_back", (2.22, 0.22, 0.56), (sx, sy + 0.33, 0.52), col_furn, m_sofa, bevel=0.04))
    # Armrests
    sofa.append(create_beveled_box("sf_arm_l", (0.20, 0.88, 0.38), (sx - 1.01, sy, 0.46), col_furn, m_sofa, bevel=0.035))
    sofa.append(create_beveled_box("sf_arm_r", (0.20, 0.88, 0.38), (sx + 1.01, sy, 0.46), col_furn, m_sofa, bevel=0.035))
    # 3 plush seat cushions
    for ci, cx_off in enumerate((-0.60, 0.0, 0.60)):
        sofa.append(create_beveled_box(f"sf_seat_{ci}", (0.58, 0.66, 0.15), (sx + cx_off, sy - 0.09, 0.365), col_furn, m_sofa, bevel=0.042))
    # Back cushions & accent throw pillows
    sofa.append(create_beveled_box("sf_pil_1", (0.38, 0.13, 0.34), (sx - 0.72, sy + 0.14, 0.58), col_furn, m_pillow_teal, bevel=0.04, rot=(0.24, 0.08, 0.18)))
    sofa.append(create_beveled_box("sf_pil_2", (0.34, 0.12, 0.30), (sx - 0.40, sy + 0.17, 0.56), col_furn, m_pillow_cream, bevel=0.038, rot=(0.22, -0.04, -0.06)))
    sofa.append(create_beveled_box("sf_pil_3", (0.36, 0.13, 0.32), (sx + 0.70, sy + 0.14, 0.57), col_furn, m_pillow_amber, bevel=0.04, rot=(0.25, -0.09, -0.20)))
    join_objects(sofa, "FURN_Sofa", col_furn, origin_world=(sx, sy, 0.0))

    # Coffee Table (centered X=-2.55, Y=0.95, top at Z=0.42)
    ct = []
    ctx, cty = -2.55, 0.95
    ct.append(create_beveled_box("ct_top", (1.28, 0.68, 0.045), (ctx, cty, 0.3975), col_furn, m_oak, bevel=0.015))
    ct.append(create_beveled_box("ct_shelf", (1.06, 0.48, 0.028), (ctx, cty, 0.16), col_furn, m_charcoal, bevel=0.008))
    for lx in (-0.52, 0.52):
        for ly in (-0.24, 0.24):
            ct.append(create_cylinder(f"ct_leg_{lx}_{ly}", 0.022, 0.38, (ctx + lx, cty + ly, 0.19), col_furn, m_metal_black, verts=12))
    # Small ceramic coffee mug + stacked art book
    ct.append(create_beveled_box("ct_book", (0.28, 0.21, 0.032), (ctx - 0.36, cty + 0.06, 0.436), col_furn, m_book_navy, bevel=0.005, rot=(0, 0, 0.12)))
    ct.append(create_cylinder("ct_mug", 0.044, 0.092, (ctx + 0.38, cty - 0.12, 0.466), col_furn, m_mug, verts=16, bevel=0.004))
    join_objects(ct, "FURN_CoffeeTable", col_furn, origin_world=(ctx, cty, 0.0))

    # Left-wall sleek low console / mini bookshelf (X=-3.88, Y=-0.95)
    con = []
    cx0, cy0 = -3.86, -0.95
    con.append(create_beveled_box("con_body", (0.44, 1.56, 0.48), (cx0, cy0, 0.36), col_furn, m_oak, bevel=0.012))
    con.append(create_beveled_box("con_niche", (0.40, 1.44, 0.18), (cx0 + 0.03, cy0, 0.38), col_furn, m_walnut, bevel=0.006))
    for ly in (-0.64, 0.64):
        for lx in (-0.14, 0.14):
            con.append(create_cylinder(f"con_leg_{lx}_{ly}", 0.02, 0.14, (cx0 + lx, cy0 + ly, 0.07), col_furn, m_metal_black, verts=10))
    # Small books on top
    for bi, (by_off, bh, bm) in enumerate([(-0.42, 0.24, m_book_teal), (-0.36, 0.21, m_book_navy), (-0.30, 0.23, m_book_cream), (-0.24, 0.19, m_book_amber)]):
        con.append(create_beveled_box(f"con_bk_{bi}", (0.18, 0.045, bh), (cx0, cy0 + by_off, 0.60 + bh/2), col_furn, bm, bevel=0.004))
    join_objects(con, "FURN_SideConsole", col_furn, origin_world=(cx0, cy0, 0.0))

    # Indoor potted plants
    build_plant("FURN_Plant_Corner", (-1.00, 2.86, 0.0), 1.18, col_furn, m_pot_cream, m_soil, m_leaf, m_leaf_dark, count=8)
    build_plant("FURN_Plant_FrontLeft", (-3.72, -2.35, 0.0), 1.32, col_furn, m_pot_terra, m_soil, m_leaf, m_leaf_dark, count=9)
    build_plant("FURN_Plant_DeskSide", (0.98, 2.88, 0.0), 0.78, col_furn, m_pot_cream, m_soil, m_leaf, m_leaf_dark, count=6)

    # --- Zone 2: Analytics Study / Home Office (Back-Right) ---
    desk = []
    dx, dy = 2.68, 2.74
    desk_top_z = 0.76
    desk.append(create_beveled_box("dk_top", (2.48, 0.82, 0.048), (dx, dy, desk_top_z - 0.024), col_furn, m_oak, bevel=0.012))
    # Matte charcoal desk mat
    desk.append(create_beveled_box("dk_mat", (1.36, 0.44, 0.008), (dx - 0.18, dy - 0.12, desk_top_z + 0.004), col_furn, m_desk_mat, bevel=0.003))
    # Sleek left frame legs + crossbar
    desk.append(create_beveled_box("dk_leg_l1", (0.045, 0.045, 0.72), (dx - 1.14, dy - 0.30, 0.36), col_furn, m_metal_black, bevel=0.005))
    desk.append(create_beveled_box("dk_leg_l2", (0.045, 0.045, 0.72), (dx - 1.14, dy + 0.30, 0.36), col_furn, m_metal_black, bevel=0.005))
    desk.append(create_beveled_box("dk_leg_l_bot", (0.045, 0.64, 0.045), (dx - 1.14, dy, 0.08), col_furn, m_metal_black, bevel=0.004))
    # Right side modern drawer cabinet
    desk.append(create_beveled_box("dk_cab", (0.48, 0.68, 0.68), (dx + 0.92, dy, 0.34), col_furn, m_charcoal, bevel=0.01))
    for dr_z in (0.18, 0.38, 0.56):
        desk.append(create_beveled_box(f"dk_dr_{dr_z}", (0.40, 0.025, 0.14), (dx + 0.92, dy - 0.345, dr_z), col_furn, m_oak, bevel=0.005))
        desk.append(create_beveled_box(f"dk_hd_{dr_z}", (0.12, 0.02, 0.016), (dx + 0.92, dy - 0.365, dr_z), col_furn, m_brass, bevel=0.003))
    # Rear modesty / cable bar
    desk.append(create_beveled_box("dk_modesty", (1.88, 0.03, 0.24), (dx - 0.18, dy + 0.32, 0.54), col_furn, m_charcoal, bevel=0.004))
    # Keyboard & Mouse
    desk.append(create_beveled_box("dk_kb", (0.42, 0.14, 0.02), (dx - 0.18, dy - 0.16, desk_top_z + 0.018), col_furn, m_silver, bevel=0.004))
    desk.append(create_beveled_box("dk_mouse", (0.065, 0.105, 0.028), (dx + 0.18, dy - 0.16, desk_top_z + 0.022), col_furn, m_charcoal, bevel=0.012))
    # Coffee mug
    desk.append(create_cylinder("dk_mug", 0.04, 0.088, (dx + 0.44, dy - 0.19, desk_top_z + 0.044), col_furn, m_mug, verts=16, bevel=0.003))
    join_objects(desk, "FURN_AnalyticsDesk", col_furn, origin_world=(dx, dy, 0.0))

    # Articulated Desk Lamp (warm brass + matte black — clear left of Power BI monitor!)
    lamp = []
    lx, ly = 1.50, 2.86
    lamp.append(create_cylinder("lp_base", 0.088, 0.026, (lx, ly, desk_top_z + 0.013), col_furn, m_metal_black, verts=20, bevel=0.004))
    lamp.append(create_cylinder("lp_arm1", 0.012, 0.36, (lx - 0.04, ly, desk_top_z + 0.19), col_furn, m_metal_black, verts=10, rot=(0.0, -0.22, 0.0)))
    lamp.append(create_cylinder("lp_arm2", 0.011, 0.24, (lx + 0.01, ly - 0.08, desk_top_z + 0.43), col_furn, m_brass, verts=10, rot=(0.55, 0.35, 0.0)))
    lamp.append(create_cone("lp_shade", 0.086, 0.038, 0.10, (lx + 0.05, ly - 0.17, desk_top_z + 0.45), col_furn, m_metal_black, verts=20, rot=(0.45, 0.25, 0.0)))
    lamp.append(create_cylinder("lp_bulb", 0.040, 0.028, (lx + 0.05, ly - 0.16, desk_top_z + 0.405), col_furn, m_lamp_glow, verts=16))
    join_objects(lamp, "FURN_DeskLamp", col_furn, origin_world=(lx, ly, desk_top_z))

    # Ergonomic Office Chair (slightly rotated naturally so monitors stay clear)
    chair = []
    chx, chy = 2.48, 1.88
    # Central column + 5-star base
    chair.append(create_cylinder("ch_col", 0.03, 0.38, (chx, chy, 0.27), col_furn, m_metal_black, verts=12))
    for i in range(5):
        ang = (2.0 * math.pi * i) / 5.0
        bx = chx + math.cos(ang) * 0.16
        by = chy + math.sin(ang) * 0.16
        chair.append(create_beveled_box(f"ch_spoke_{i}", (0.30, 0.042, 0.032), (bx, by, 0.095), col_furn, m_metal_black, bevel=0.006, rot=(0, 0, ang)))
        wx = chx + math.cos(ang) * 0.29
        wy = chy + math.sin(ang) * 0.29
        chair.append(create_cylinder(f"ch_whl_{i}", 0.032, 0.032, (wx, wy, 0.032), col_furn, m_charcoal, verts=12, rot=(math.pi/2, 0, ang)))
    # Seat cushion
    chair.append(create_beveled_box("ch_seat", (0.50, 0.48, 0.075), (chx, chy, 0.48), col_furn, m_chair_fab, bevel=0.025))
    # Contoured backrest (slightly angled back, facing +Y toward desk)
    chair.append(create_beveled_box("ch_spine", (0.07, 0.04, 0.34), (chx, chy - 0.24, 0.58), col_furn, m_metal_black, bevel=0.006, rot=(-0.15, 0, 0)))
    chair.append(create_beveled_box("ch_back", (0.46, 0.065, 0.52), (chx, chy - 0.25, 0.80), col_furn, m_chair_fab, bevel=0.025, rot=(-0.12, 0, 0)))
    # Armrests
    for side in (-0.27, 0.27):
        chair.append(create_beveled_box(f"ch_arm_v_{side}", (0.035, 0.04, 0.22), (chx + side, chy - 0.04, 0.58), col_furn, m_metal_black, bevel=0.005))
        chair.append(create_beveled_box(f"ch_arm_t_{side}", (0.06, 0.28, 0.028), (chx + side, chy + 0.02, 0.69), col_furn, m_charcoal, bevel=0.008))
    chair_obj = join_objects(chair, "FURN_OfficeChair", col_furn, origin_world=(chx, chy, 0.0))
    chair_obj.rotation_euler = Euler((0.0, 0.0, -0.36), "XYZ")  # turned slightly right toward front-right view

    # --- Zone 3: Python & ML Corner / Workbench (Front-Right) ---
    wb_x, wb_y = 2.68, -1.72
    wb_top_z = 0.74
    wb = []
    wb.append(create_beveled_box("wb_top", (1.62, 0.62, 0.044), (wb_x, wb_y, wb_top_z - 0.022), col_furn, m_oak, bevel=0.012))
    for lx in (-0.70, 0.70):
        for ly in (-0.24, 0.24):
            wb.append(create_beveled_box(f"wb_leg_{lx}_{ly}", (0.04, 0.04, wb_top_z - 0.04), (wb_x + lx, wb_y + ly, (wb_top_z - 0.04)/2), col_furn, m_metal_black, bevel=0.004))
    wb.append(create_beveled_box("wb_shelf", (1.36, 0.44, 0.024), (wb_x, wb_y, 0.22), col_furn, m_charcoal, bevel=0.005))
    # Stacked data science notebooks on workbench
    wb.append(create_beveled_box("wb_nb1", (0.28, 0.21, 0.030), (wb_x - 0.46, wb_y + 0.04, wb_top_z + 0.015), col_furn, m_book_navy, bevel=0.004, rot=(0, 0, 0.08)))
    wb.append(create_beveled_box("wb_nb2", (0.26, 0.19, 0.028), (wb_x - 0.45, wb_y + 0.05, wb_top_z + 0.044), col_furn, m_book_teal, bevel=0.004, rot=(0, 0, -0.10)))
    wb.append(create_beveled_box("wb_nb3", (0.24, 0.18, 0.024), (wb_x - 0.47, wb_y + 0.03, wb_top_z + 0.070), col_furn, m_book_amber, bevel=0.004, rot=(0, 0, 0.18)))
    # Minimalist pen cup
    wb.append(create_cylinder("wb_cup", 0.04, 0.10, (wb_x + 0.56, wb_y + 0.14, wb_top_z + 0.05), col_furn, m_charcoal, verts=14))
    # Compact keyboard / controller
    wb.append(create_beveled_box("wb_pad", (0.36, 0.13, 0.018), (wb_x + 0.08, wb_y - 0.10, wb_top_z + 0.009), col_furn, m_silver, bevel=0.004))
    join_objects(wb, "FURN_MLWorkbench", col_furn, origin_world=(wb_x, wb_y, 0.0))

    # Minimalist studio stool near ML workbench
    stool = []
    stx, sty = 2.48, -2.28
    stool.append(create_cylinder("st_seat", 0.19, 0.05, (stx, sty, 0.49), col_furn, m_oak, verts=20, bevel=0.012))
    for i in range(4):
        ang = math.pi / 4 + i * math.pi / 2
        stool.append(create_cylinder(f"st_leg_{i}", 0.016, 0.48, (stx + math.cos(ang)*0.11, sty + math.sin(ang)*0.11, 0.24),
                                     col_furn, m_metal_black, verts=10, rot=(math.sin(ang)*0.12, -math.cos(ang)*0.12, 0)))
    join_objects(stool, "FURN_MLStool", col_furn, origin_world=(stx, sty, 0.0))

    # Small succulent pot on ML workbench
    build_plant("FURN_Plant_Workbench", (wb_x + 0.36, wb_y + 0.14, wb_top_z), 0.44, col_furn, m_pot_cream, m_soil, m_leaf, m_leaf_dark, count=5)

    # --- Zone 4: Achievements Floating Wooden Shelves (Back Wall above Desk) ---
    # Lower full shelf for trophy + ALX certificate
    create_beveled_box("FURN_Shelf_Lower", (2.34, 0.28, 0.048),
                       (2.68, HALF_D - 0.14, 1.66), col_furn, m_oak, bevel=0.008)
    # Upper offset shelf on right side for books & mini plant (keeps space above Certificate clear!)
    create_beveled_box("FURN_Shelf_Upper", (0.94, 0.24, 0.042),
                       (3.40, HALF_D - 0.12, 2.30), col_furn, m_oak, bevel=0.008)
    # Decorative books on upper shelf
    ub = []
    for bi, (bx_off, bh, bm) in enumerate([(3.12, 0.24, m_book_navy), (3.18, 0.21, m_book_teal), (3.24, 0.25, m_book_cream), (3.30, 0.20, m_book_amber)]):
        ub.append(create_beveled_box(f"ub_{bi}", (0.048, 0.17, bh), (bx_off, HALF_D - 0.13, 2.321 + bh/2), col_furn, bm, bevel=0.004))
    join_objects(ub, "FURN_ShelfBooks", col_furn)
    build_plant("FURN_Plant_Shelf", (3.66, HALF_D - 0.13, 2.321), 0.46, col_furn, m_pot_terra, m_soil, m_leaf, m_leaf_dark, count=5)

    # =========================================================================
    # 3. INTERACTIVE OBJECTS (EXACT REQUIRED NAMES — SINGLE MESH EACH)
    # =========================================================================

    # --- Zone 1: INTERACTIVE_Welcome_Frame (Back wall above sofa) ---
    wf_x, wf_y, wf_z = -2.74, HALF_D - 0.07, 1.94
    wf_objs = [
        create_beveled_box("wf_back", (1.76, 0.055, 1.12), (wf_x, wf_y, wf_z), col_inter, m_charcoal, bevel=0.012),
        create_beveled_box("wf_mat",  (1.66, 0.025, 1.02), (wf_x, wf_y - 0.026, wf_z), col_inter, m_white_mat, bevel=0.004),
        create_uv_plane("wf_art", 1.56, 0.96, (wf_x, wf_y - 0.042, wf_z), col_inter, m_img_welcome)
    ]
    join_objects(wf_objs, "INTERACTIVE_Welcome_Frame", col_inter, origin_world=(wf_x, wf_y, wf_z))

    # --- Zone 1: INTERACTIVE_CV_Tablet (On coffee table, tilted toward viewer) ---
    cv_x, cv_y, cv_z = -2.42, 0.96, 0.42
    cv_stand = create_beveled_box("cv_stand", (0.18, 0.16, 0.018), (0.0, 0.0, 0.009), col_inter, m_charcoal, bevel=0.004)
    cv_prop  = create_beveled_box("cv_prop",  (0.06, 0.02, 0.14), (0.0, 0.045, 0.075), col_inter, m_charcoal, bevel=0.004, rot=(0.45, 0, 0))
    tilt_ang = -0.34  # upright-enough so full CV & Download button read clearly
    cv_body  = create_beveled_box("cv_body",  (0.32, 0.018, 0.43), (0.0, -0.01, 0.225), col_inter, m_metal_black, bevel=0.007, rot=(tilt_ang, 0, 0))
    cv_scr   = create_uv_plane("cv_scr", 0.295, 0.398, (0.0, -0.01 - 0.011 * math.cos(tilt_ang), 0.225 + 0.011 * math.sin(-tilt_ang)),
                               col_inter, m_img_cv, rot=(tilt_ang, 0, 0))
    cv_obj = join_objects([cv_stand, cv_prop, cv_body, cv_scr], "INTERACTIVE_CV_Tablet", col_inter, origin_world=(0, 0, 0))
    cv_obj.location = Vector((cv_x, cv_y, cv_z))
    cv_obj.rotation_euler = Euler((0.0, 0.0, 0.34), "XYZ")

    # --- Zone 1: INTERACTIVE_GitHub_Sign (Left wall facing +X) ---
    gh_x, gh_y, gh_z = -HALF_W + 0.075, 1.26, 1.78
    # Build locally facing -Y, then rotate -90 deg around Z so it faces +X!
    gh_shelf = create_beveled_box("gh_shelf", (1.28, 0.18, 0.042), (0.0, -0.06, -0.34), col_inter, m_oak, bevel=0.008)
    gh_frame = create_beveled_box("gh_frame", (1.16, 0.05, 0.62), (0.0, 0.0, 0.0), col_inter, m_charcoal, bevel=0.012)
    gh_face  = create_uv_plane("gh_face", 1.10, 0.575, (0.0, -0.028, 0.0), col_inter, m_img_github)
    gh_obj = join_objects([gh_shelf, gh_frame, gh_face], "INTERACTIVE_GitHub_Sign", col_inter, origin_world=(0, 0, 0))
    gh_obj.location = Vector((gh_x, gh_y, gh_z))
    gh_obj.rotation_euler = Euler((0.0, 0.0, math.pi / 2.0), "XYZ")  # normal (0,-1,0) -> (+1,0,0)

    # --- Zone 2: INTERACTIVE_Monitor_PowerBI (Left monitor angled slightly inward) ---
    def build_monitor(name, pos, yaw_rad, tex_mat):
        parts = []
        # Base & stand
        parts.append(create_beveled_box("m_base", (0.24, 0.18, 0.018), (0.0, 0.0, 0.009), col_inter, m_metal_black, bevel=0.005))
        parts.append(create_beveled_box("m_stem", (0.05, 0.032, 0.19), (0.0, 0.04, 0.105), col_inter, m_metal_black, bevel=0.004))
        # Panel body (screen center at Z=0.36 above desk)
        parts.append(create_beveled_box("m_panel", (0.72, 0.032, 0.43), (0.0, 0.0, 0.36), col_inter, m_metal_black, bevel=0.008))
        parts.append(create_uv_plane("m_screen", 0.685, 0.398, (0.0, -0.018, 0.36), col_inter, tex_mat))
        m_obj = join_objects(parts, name, col_inter, origin_world=(0, 0, 0))
        m_obj.location = Vector(pos)
        m_obj.rotation_euler = Euler((0.0, 0.0, yaw_rad), "XYZ")
        return m_obj

    build_monitor("INTERACTIVE_Monitor_PowerBI", (2.06, 2.86, desk_top_z),  0.22, m_img_powerbi)
    build_monitor("INTERACTIVE_Monitor_SQL",     (2.86, 2.88, desk_top_z), -0.14, m_img_sql)

    # --- Zone 2: INTERACTIVE_Laptop_Excel (Right side of desk) ---
    lap = []
    lap.append(create_beveled_box("lp_base", (0.38, 0.26, 0.018), (0.0, 0.0, 0.009), col_inter, m_silver, bevel=0.005))
    lap.append(create_beveled_box("lp_kbd",  (0.32, 0.13, 0.005), (0.0, 0.03, 0.020), col_inter, m_charcoal, bevel=0.002))
    lap.append(create_beveled_box("lp_tpad", (0.11, 0.075, 0.004), (0.0, -0.072, 0.019), col_inter, m_desk_mat, bevel=0.001))
    # Lid hinged open at rear edge Y=+0.125
    lid_ang = -0.26
    lid_h = 0.245
    lid_cy = 0.125 + (lid_h / 2.0) * math.sin(-lid_ang)
    lid_cz = 0.018 + (lid_h / 2.0) * math.cos(lid_ang)
    lap.append(create_beveled_box("lp_lid", (0.38, 0.014, lid_h), (0.0, lid_cy, lid_cz), col_inter, m_silver, bevel=0.004, rot=(lid_ang, 0, 0)))
    lap.append(create_uv_plane("lp_scr", 0.355, 0.220, (0.0, lid_cy - 0.009 * math.cos(lid_ang), lid_cz + 0.009 * math.sin(-lid_ang)),
                               col_inter, m_img_excel, rot=(lid_ang, 0, 0)))
    lap_obj = join_objects(lap, "INTERACTIVE_Laptop_Excel", col_inter, origin_world=(0, 0, 0))
    lap_obj.location = Vector((3.56, 2.66, desk_top_z))
    lap_obj.rotation_euler = Euler((0.0, 0.0, -0.42), "XYZ")

    # --- Zone 3: INTERACTIVE_Whiteboard_ML (Sleek freestanding studio board) ---
    wbm = []
    # Minimalist rolling frame legs
    wbm.append(create_beveled_box("wb_bar_l", (0.045, 0.50, 0.038), (-0.62, 0.0, 0.055), col_inter, m_metal_black, bevel=0.005))
    wbm.append(create_beveled_box("wb_bar_r", (0.045, 0.50, 0.038), ( 0.62, 0.0, 0.055), col_inter, m_metal_black, bevel=0.005))
    for fx in (-0.62, 0.62):
        for fy in (-0.21, 0.21):
            wbm.append(create_cylinder(f"wb_w_{fx}_{fy}", 0.025, 0.032, (fx, fy, 0.025), col_inter, m_charcoal, verts=12, rot=(0, math.pi/2, 0)))
        wbm.append(create_beveled_box(f"wb_post_{fx}", (0.042, 0.042, 1.88), (fx, 0.0, 0.99), col_inter, m_metal_black, bevel=0.005))
    # Board frame, marker tray & crisp graphic face (Z center = 1.48)
    wbm.append(create_beveled_box("wb_frame", (1.32, 0.05, 0.92), (0.0, 0.0, 1.48), col_inter, m_oak, bevel=0.01))
    wbm.append(create_beveled_box("wb_tray",  (1.20, 0.08, 0.025), (0.0, -0.055, 1.01), col_inter, m_charcoal, bevel=0.004))
    wbm.append(create_uv_plane("wb_face", 1.24, 0.84, (0.0, -0.028, 1.48), col_inter, m_img_wb))
    wbm_obj = join_objects(wbm, "INTERACTIVE_Whiteboard_ML", col_inter, origin_world=(0, 0, 0))
    wbm_obj.location = Vector((2.58, -0.84, 0.0))
    wbm_obj.rotation_euler = Euler((0.0, 0.0, -0.22), "XYZ")  # angles slightly toward front-right camera

    # --- Zone 3: INTERACTIVE_Server_Tower (Sleek stylized PC/ML Tower with cyan LEDs) ---
    srv = []
    # Low oak riser pad
    srv.append(create_beveled_box("srv_pad", (0.34, 0.62, 0.036), (0.0, 0.0, 0.018), col_inter, m_oak, bevel=0.008))
    # Main tower chassis
    srv.append(create_beveled_box("srv_body", (0.26, 0.54, 0.58), (0.0, 0.0, 0.326), col_inter, m_metal_black, bevel=0.016))
    # Subtle side glass panel inset (facing -X and +X tint)
    srv.append(create_beveled_box("srv_glass", (0.012, 0.44, 0.46), (-0.132, 0.0, 0.335), col_inter, m_glass_dark, bevel=0.002))
    # Front ventilation slats + glowing cyan/teal LED strips (facing -Y!)
    srv.append(create_beveled_box("srv_led_l", (0.014, 0.016, 0.48), (-0.095, -0.272, 0.326), col_inter, m_led_cyan, bevel=0.003))
    srv.append(create_beveled_box("srv_led_r", (0.014, 0.016, 0.48), ( 0.095, -0.272, 0.326), col_inter, m_led_teal, bevel=0.003))
    for i in range(6):
        sz = 0.14 + i * 0.068
        srv.append(create_beveled_box(f"srv_vent_{i}", (0.14, 0.014, 0.018), (0.0, -0.270, sz), col_inter, m_charcoal, bevel=0.002))
    # Glowing internal ring / fan accents visible on top
    srv.append(create_cylinder("srv_fan_top", 0.065, 0.012, (0.0, -0.10, 0.618), col_inter, m_led_cyan, verts=18))
    srv.append(create_cylinder("srv_fan_mid", 0.045, 0.014, (0.0, -0.10, 0.620), col_inter, m_charcoal, verts=16))
    # Tiny power button glow
    srv.append(create_cylinder("srv_pwr", 0.012, 0.010, (0.0, -0.21, 0.618), col_inter, m_led_teal, verts=12))
    srv_obj = join_objects(srv, "INTERACTIVE_Server_Tower", col_inter, origin_world=(0, 0, 0))
    srv_obj.location = Vector((3.72, -1.62, 0.0))
    srv_obj.rotation_euler = Euler((0.0, 0.0, -0.28), "XYZ")

    # --- Zone 4: INTERACTIVE_Trophy_Hackathon (Golden cup on lower floating shelf) ---
    tr_x, tr_y, tr_z = 3.38, HALF_D - 0.15, 1.684
    tr = []
    tr.append(create_beveled_box("tr_base1", (0.18, 0.18, 0.055), (0.0, 0.0, 0.0275), col_inter, m_walnut, bevel=0.006))
    tr.append(create_beveled_box("tr_base2", (0.14, 0.14, 0.025), (0.0, 0.0, 0.0675), col_inter, m_charcoal, bevel=0.004))
    tr.append(create_beveled_box("tr_plaque", (0.11, 0.008, 0.028), (0.0, -0.091, 0.028), col_inter, m_brass, bevel=0.001))
    tr.append(create_cone("tr_stem", 0.046, 0.020, 0.11, (0.0, 0.0, 0.135), col_inter, m_brass, verts=18))
    tr.append(create_cylinder("tr_collar", 0.034, 0.024, (0.0, 0.0, 0.185), col_inter, m_brass, verts=18, bevel=0.005))
    tr.append(create_cone("tr_cup_low", 0.032, 0.105, 0.13, (0.0, 0.0, 0.255), col_inter, m_brass, verts=22))
    tr.append(create_cylinder("tr_cup_top", 0.105, 0.09, (0.0, 0.0, 0.365), col_inter, m_brass, verts=22, bevel=0.006))
    tr.append(create_cylinder("tr_lip", 0.114, 0.020, (0.0, 0.0, 0.415), col_inter, m_brass, verts=22, bevel=0.005))
    # Twin stylized geometric handles
    for s in (-1, 1):
        tr.append(create_beveled_box(f"tr_h_top_{s}", (0.065, 0.018, 0.020), (s * 0.125, 0.0, 0.385), col_inter, m_brass, bevel=0.005))
        tr.append(create_beveled_box(f"tr_h_bot_{s}", (0.055, 0.018, 0.020), (s * 0.108, 0.0, 0.285), col_inter, m_brass, bevel=0.005))
        tr.append(create_beveled_box(f"tr_h_mid_{s}", (0.020, 0.018, 0.120), (s * 0.148, 0.0, 0.335), col_inter, m_brass, bevel=0.005))
    tr_obj = join_objects(tr, "INTERACTIVE_Trophy_Hackathon", col_inter, origin_world=(0, 0, 0))
    tr_obj.location = Vector((tr_x, tr_y, tr_z))

    # --- Zone 4: INTERACTIVE_Cert_Frame_ALX (Framed certificate on back wall / lower shelf) ---
    cf_x, cf_y, cf_z = 2.28, HALF_D - 0.09, 2.02
    cf_objs = [
        create_beveled_box("cf_outer", (0.86, 0.045, 0.63), (cf_x, cf_y, cf_z), col_inter, m_charcoal, bevel=0.01),
        create_beveled_box("cf_gold",  (0.81, 0.022, 0.58), (cf_x, cf_y - 0.016, cf_z), col_inter, m_brass, bevel=0.004),
        create_uv_plane("cf_art", 0.77, 0.545, (cf_x, cf_y - 0.030, cf_z), col_inter, m_img_cert)
    ]
    join_objects(cf_objs, "INTERACTIVE_Cert_Frame_ALX", col_inter, origin_world=(cf_x, cf_y, cf_z))

    # Apply scale & rotation on ALL meshes (requirement!)
    apply_all_mesh_transforms()

    # =========================================================================
    # 4. LIGHTING (Soft warm daylight from back window + cozy accents)
    # =========================================================================
    # Soft warm-sky World background (for Blender previews; ignored by glTF)
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = hex_to_rgba("#DDE8F0")
    bg.inputs["Strength"].default_value = 0.65

    def add_light(name, ltype, loc, target=None, energy=100, color="#FFFFFF", size=1.0, spot_size=1.0):
        ldata = bpy.data.lights.new(name=name, type=ltype)
        ldata.energy = energy
        ldata.color = hex_to_rgba(color)[:3]
        if ltype == "AREA":
            ldata.size = size
        elif ltype == "SUN":
            ldata.angle = math.radians(3.5)
        elif ltype == "POINT":
            ldata.shadow_soft_size = size
        elif ltype == "SPOT":
            ldata.spot_size = spot_size
            ldata.spot_blend = 0.45
            ldata.shadow_soft_size = size
        lobj = bpy.data.objects.new(name=name, object_data=ldata)
        lobj.location = Vector(loc)
        if target is not None:
            direction = Vector(target) - Vector(loc)
            lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        link_obj(lobj, col_light)
        return lobj

    # Primary warm daylight sun pouring IN through back window (+Y -> -Y)
    add_light("LIGHT_Sun_Daylight", "SUN", (2.5, 6.5, 7.2), target=(-0.5, -0.5, 0.0), energy=3.6, color="#FFF3DC")
    # Window bounce fill light streaming into interior (SPOT exports cleanly to glTF!)
    add_light("LIGHT_Window_Bounce", "SPOT", (0.0, 3.05, 1.95), target=(-0.2, -1.2, 0.7), energy=180.0, color="#E8F4FF", size=0.8, spot_size=math.radians(105))
    # Soft front-right studio fill so open cutaway never looks crushed/dark
    add_light("LIGHT_Key_Fill", "POINT", (5.8, -5.6, 5.2), energy=260.0, color="#FFF6E8", size=2.4)
    # Desk lamp warm accent
    add_light("LIGHT_DeskLamp_Warm", "POINT", (1.55, 2.72, 1.12), energy=26.0, color="#FFD28A", size=0.14)
    # Subtle cool monitor glow accent
    add_light("LIGHT_Monitors_Glow", "POINT", (2.48, 2.58, 1.12), energy=16.0, color="#7DD3FC", size=0.35)
    # Subtle server tower cyan accent
    add_light("LIGHT_Server_LED_Glow", "POINT", (3.62, -1.98, 0.38), energy=18.0, color="#38BDF8", size=0.16)

    # =========================================================================
    # 5. CAMERA MARKERS (EMPY OBJECTS + EXACT ORIENTATION & JSON EXPORT)
    # =========================================================================
    marker_defs = {
        "CAM_Exterior_Overview": {"pos": (11.80, -11.20, 7.60), "target": (0.00, 0.25, 0.95), "fov_deg": 36},
        "CAM_LivingRoom":        {"pos": (0.55, -2.55, 1.86),   "target": (-2.78, 1.98, 1.24), "fov_deg": 48},
        "CAM_AnalyticsDesk":     {"pos": (2.25, -0.05, 1.56),   "target": (2.68, 2.85, 1.08), "fov_deg": 42},
        "CAM_MLCorner":          {"pos": (1.05, -4.45, 1.72),   "target": (2.92, -1.25, 1.05), "fov_deg": 46},
        "CAM_TrophyShelf":       {"pos": (2.76,  0.42, 2.02),   "target": (2.82, 3.22, 1.98), "fov_deg": 38},
    }

    markers_json = {"blender_up": "Z", "threejs_up": "Y", "cameras": {}, "interactive_objects": {}}

    def b2t(v):
        """Convert Blender (X, Y, Z) Z-up -> Three.js (X, Z, -Y) Y-up."""
        return [round(v[0], 4), round(v[2], 4), round(-v[1], 4)]

    for mname, spec in marker_defs.items():
        emp = bpy.data.objects.new(mname, None)
        emp.empty_display_type = "ARROWS"
        emp.empty_display_size = 0.45
        emp.location = Vector(spec["pos"])
        direction = Vector(spec["target"]) - Vector(spec["pos"])
        emp.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        link_obj(emp, col_cam)
        markers_json["cameras"][mname] = {
            "blender_position": list(spec["pos"]),
            "blender_target": list(spec["target"]),
            "threejs_position": b2t(spec["pos"]),
            "threejs_target": b2t(spec["target"]),
            "fov_deg": spec["fov_deg"],
        }

    # Record bounding-box centers of all INTERACTIVE_* objects for R3F reference
    bpy.context.view_layer.update()
    for obj in col_inter.objects:
        if obj.type == "MESH":
            corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
            center = sum(corners, Vector()) / 8.0
            dims = [
                round(max(c.x for c in corners) - min(c.x for c in corners), 4),
                round(max(c.y for c in corners) - min(c.y for c in corners), 4),
                round(max(c.z for c in corners) - min(c.z for c in corners), 4),
            ]
            markers_json["interactive_objects"][obj.name] = {
                "blender_center": [round(center.x, 4), round(center.y, 4), round(center.z, 4)],
                "threejs_center": b2t(center),
                "size_xyz_blender": dims,
                "faces": len(obj.data.polygons),
                "verts": len(obj.data.vertices),
            }

    # Active Render Camera for previews
    cam_data = bpy.data.cameras.new("RenderCamera")
    cam_data.lens_unit = "FOV"
    cam_data.angle = math.radians(38)
    cam_obj = bpy.data.objects.new("RenderCamera", cam_data)
    link_obj(cam_obj, col_cam)
    scene.camera = cam_obj

    # =========================================================================
    # STATS & SAVE .BLEND + EXPORT .GLB + JSON
    # =========================================================================
    total_verts = sum(len(o.data.vertices) for o in bpy.data.objects if o.type == "MESH")
    total_faces = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    total_tris  = sum(sum(max(0, len(p.vertices) - 2) for p in o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    print(f"SCENE_STATS: meshes={sum(1 for o in bpy.data.objects if o.type=='MESH')} verts={total_verts} faces={total_faces} tris={total_tris}")
    markers_json["stats"] = {"verts": total_verts, "faces": total_faces, "tris": total_tris}

    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print(f"SAVED_BLEND: {BLEND_OUT}")

    with open(MARKERS_OUT, "w", encoding="utf-8") as f:
        json.dump(markers_json, f, indent=2)
    print(f"SAVED_MARKERS: {MARKERS_OUT}")

    # Export clean GLB (exclude RenderCamera so only clean scene + lights + empty markers export)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.data.objects:
        if obj.name != "RenderCamera":
            obj.select_set(True)

    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_lights=True,
        export_cameras=False,
    )
    print(f"EXPORTED_GLB: {GLB_OUT} ({os.path.getsize(GLB_OUT)} bytes)")

    # =========================================================================
    # RENDER PREVIEW IMAGES (EEVEE Next — fast & crisp)
    # =========================================================================
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.eevee.taa_render_samples = 16

    shots = [
        ("overview.png",     "CAM_Exterior_Overview"),
        ("zone1_living.png", "CAM_LivingRoom"),
        ("zone2_desk.png",   "CAM_AnalyticsDesk"),
        ("zone3_ml.png",     "CAM_MLCorner"),
        ("zone4_shelf.png",  "CAM_TrophyShelf"),
    ]
    for fname, mname in shots:
        spec = marker_defs[mname]
        cam_obj.location = Vector(spec["pos"])
        cam_obj.rotation_euler = (Vector(spec["target"]) - Vector(spec["pos"])).to_track_quat("-Z", "Y").to_euler()
        cam_data.angle = math.radians(spec["fov_deg"])
        scene.render.filepath = os.path.join(RENDER_DIR, fname)
        bpy.ops.render.render(write_still=True)
        print(f"RENDERED: {fname}")

if __name__ == "__main__":
    build_scene()

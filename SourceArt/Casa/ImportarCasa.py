import csv, os
import unreal

ROOT = os.path.dirname(os.path.abspath(__file__))
DEST = "/Game/Casa/Meshes"
DESPLAZAMIENTO_X = 2000

with open(os.path.join(ROOT, "medidas.txt"), encoding="utf-8") as fh:
    rows = [r for r in csv.DictReader(fh, delimiter=";") if r["pieza"] != "TOTAL"]

tasks = []
for r in rows:
    t = unreal.AssetImportTask()
    t.filename = os.path.join(ROOT, "FBX", r["pieza"] + ".fbx")
    t.destination_path = DEST
    t.destination_name = r["pieza"]
    t.automated = True
    t.replace_existing = True
    t.save = True
    tasks.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)

lib = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()

def material(name):
    path = "/Game/Casa/Materials/" + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.load_asset(path), False
    return tools.create_asset(name, "/Game/Casa/Materials", unreal.Material, unreal.MaterialFactoryNew()), True

def constant(mat, value, prop):
    node = lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 0)
    node.set_editor_property("r", value)
    lib.connect_material_property(node, "", prop)

glass, new = material("M_CasaGlass")
if new:
    glass.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    glass.set_editor_property("two_sided", True)
    color = lib.create_material_expression(glass, unreal.MaterialExpressionConstant3Vector, -300, -200)
    color.set_editor_property("constant", unreal.LinearColor(0.1, 0.22, 0.26, 1.0))
    lib.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
    constant(glass, 0.2, unreal.MaterialProperty.MP_OPACITY)
    lib.recompile_material(glass)
    unreal.EditorAssetLibrary.save_loaded_asset(glass)

neon, new = material("M_CasaNeon")
if new:
    neon.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    neon.set_editor_property("two_sided", True)
    tex = lib.create_material_expression(neon, unreal.MaterialExpressionTextureSample, -500, 0)
    tex.set_editor_property("texture", unreal.load_asset(DEST + "/T_Palette"))
    mul = lib.create_material_expression(neon, unreal.MaterialExpressionMultiply, -200, 0)
    mul.set_editor_property("const_b", 3.0)
    lib.connect_material_expressions(tex, "RGB", mul, "A")
    lib.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    lib.recompile_material(neon)
    unreal.EditorAssetLibrary.save_loaded_asset(neon)

texturas = {}
for base in ("Palette", "Siding", "Batten", "Shake", "Shingle", "Stone", "Floor", "Tile"):
    mat, new = material("M_Casa" + base)
    if new:
        tex = lib.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -400, 0)
        tex.set_editor_property("texture", unreal.load_asset(DEST + "/T_" + base))
        lib.connect_material_property(tex, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
        constant(mat, 0.85, unreal.MaterialProperty.MP_ROUGHNESS)
        lib.recompile_material(mat)
        unreal.EditorAssetLibrary.save_loaded_asset(mat)
    texturas["M_" + base] = mat

meshes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
for r in rows:
    mesh = unreal.load_asset("%s/%s" % (DEST, r["pieza"]))
    if not mesh:
        continue
    nanite = mesh.get_editor_property("nanite_settings")
    nanite.enabled = False
    meshes.set_nanite_settings(mesh, nanite, True)
    if int(r["colisiones"]) == 0:
        meshes.remove_collisions(mesh)
    for i, slot in enumerate(mesh.get_editor_property("static_materials")):
        name = str(slot.get_editor_property("material_slot_name"))
        if name in texturas:
            mesh.set_material(i, texturas[name])
        elif name == "M_Glass":
            mesh.set_material(i, glass)
        elif name == "M_Neon":
            mesh.set_material(i, neon)
    unreal.EditorAssetLibrary.save_loaded_asset(mesh)

actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for r in rows:
    mesh = unreal.load_asset("%s/%s" % (DEST, r["pieza"]))
    if not mesh:
        unreal.log_error("No se ha importado " + r["pieza"])
        continue
    pos = unreal.Vector(float(r["pivote_x_m"]) * 100 + DESPLAZAMIENTO_X, -float(r["pivote_y_m"]) * 100, float(r["pivote_z_m"]) * 100)
    actor = actors.spawn_actor_from_object(mesh, pos)
    if actor:
        actor.set_actor_label(r["pieza"])
        actor.set_folder_path("Casa")

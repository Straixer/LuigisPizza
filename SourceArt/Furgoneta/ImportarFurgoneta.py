import csv, os
import unreal

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = "/Game/Furgoneta"
POSICION = unreal.Vector(350, 750, 0)

def table(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as fh:
        return list(csv.DictReader(fh, delimiter=";"))

pieces = [r for r in table("medidas.txt") if r["pieza"] != "TOTAL"]
materials = table("materiales.txt")
assets = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
lib = unreal.MaterialEditingLibrary

def import_file(path, dest):
    t = unreal.AssetImportTask()
    t.filename = path
    t.destination_path = dest
    t.automated = True
    t.replace_existing = True
    t.save = True
    tools.import_asset_tasks([t])

for m in materials:
    if m["textura"]:
        import_file(os.path.join(ROOT, "Textures", m["textura"] + ".png"), BASE + "/Textures")

def node(mat, cls, prop, output="", **values):
    n = lib.create_material_expression(mat, cls, -400, 0)
    for k, v in values.items():
        n.set_editor_property(k, v)
    lib.connect_material_property(n, output, prop)

made = {}
for m in materials:
    name = m["nombre"]
    path = BASE + "/Materials/" + name
    if assets.does_asset_exist(path):
        made[name] = unreal.load_asset(path)
        continue
    mat = tools.create_asset(name, BASE + "/Materials", unreal.Material, unreal.MaterialFactoryNew())
    color = unreal.LinearColor(float(m["r"]), float(m["g"]), float(m["b"]), 1)
    if m["textura"]:
        node(mat, unreal.MaterialExpressionTextureSample, unreal.MaterialProperty.MP_BASE_COLOR, "RGB",
             texture=unreal.load_asset(BASE + "/Textures/" + m["textura"]))
    else:
        node(mat, unreal.MaterialExpressionConstant3Vector, unreal.MaterialProperty.MP_BASE_COLOR, constant=color)
    node(mat, unreal.MaterialExpressionConstant, unreal.MaterialProperty.MP_METALLIC, r=float(m["metalico"]))
    node(mat, unreal.MaterialExpressionConstant, unreal.MaterialProperty.MP_ROUGHNESS, r=float(m["rugosidad"]))
    emit = float(m["emision"])
    if emit:
        node(mat, unreal.MaterialExpressionConstant3Vector, unreal.MaterialProperty.MP_EMISSIVE_COLOR,
             constant=unreal.LinearColor(color.r * emit, color.g * emit, color.b * emit, 1))
    lib.recompile_material(mat)
    assets.save_loaded_asset(mat)
    made[name] = mat

meshes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
for r in pieces:
    import_file(os.path.join(ROOT, "FBX", r["pieza"] + ".fbx"), BASE + "/Meshes")
for r in pieces:
    mesh = unreal.load_asset("%s/Meshes/%s" % (BASE, r["pieza"]))
    nanite = mesh.get_editor_property("nanite_settings")
    nanite.enabled = False
    meshes.set_nanite_settings(mesh, nanite, True)
    if int(r["colisiones"]) == 0:
        meshes.remove_collisions(mesh)
    for i, slot in enumerate(mesh.get_editor_property("static_materials")):
        name = str(slot.get_editor_property("material_slot_name"))
        if name in made:
            mesh.set_material(i, made[name])
    assets.save_loaded_asset(mesh)

actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

chassis = None
pieces.sort(key=lambda r: r["pieza"] != "SM_Van_Body")
for r in pieces:
    pivot = unreal.Vector(float(r["pivote_x_m"]) * 100, -float(r["pivote_y_m"]) * 100, float(r["pivote_z_m"]) * 100)
    mesh = unreal.load_asset("%s/Meshes/%s" % (BASE, r["pieza"]))
    actor = actors.spawn_actor_from_object(mesh, POSICION + pivot)
    actor.set_actor_label(r["pieza"])
    actor.set_folder_path("Furgoneta")
    actor.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    if chassis is None:
        chassis = actor
    else:
        actor.attach_to_actor(chassis, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD,
                              unreal.AttachmentRule.KEEP_WORLD, False)

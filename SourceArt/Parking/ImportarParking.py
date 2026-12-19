import csv, os
import unreal

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = "/Game/Parking"
PONER_EJEMPLO = True
CON_CALLES = True
CON_PIZZERIA = True
POSICION = unreal.Vector(-4400, -4950, 1)
PIZZERIA = unreal.Vector(-1390, -600, 15)

def table(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as fh:
        return list(csv.DictReader(fh, delimiter=";"))

pieces = table("medidas.txt")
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

for name in ("Asphalt", "Paving", "Curb", "White", "Concrete"):
    path = "/Game/Carretera/Materials/M_Road_" + name
    if assets.does_asset_exist(path):
        made["M_Road_" + name] = unreal.load_asset(path)
    else:
        unreal.log_warning("Falta %s: ejecuta antes ImportarCarretera.py" % path)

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

if PONER_EJEMPLO:
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

    def spawn(path, location, yaw=0, folder="Parking"):
        actor = actors.spawn_actor_from_object(unreal.load_asset(path), location, unreal.Rotator(0, 0, yaw))
        actor.set_folder_path(folder)
        return actor

    spawn(BASE + "/Meshes/SM_Parking_Completo", POSICION)

    if CON_PIZZERIA and assets.does_asset_exist("/Game/Pizzeria/Meshes/SM_Pizzeria_Walls"):
        with open(os.path.join(ROOT, "..", "Pizzeria", "medidas.txt"), encoding="utf-8") as fh:
            for r in csv.DictReader(fh, delimiter=";"):
                path = "/Game/Pizzeria/Meshes/" + r["pieza"]
                if r["pieza"] == "TOTAL" or not assets.does_asset_exist(path):
                    continue
                x, y, z = float(r["pivote_x_m"]) * 100, -float(r["pivote_y_m"]) * 100, float(r["pivote_z_m"]) * 100
                spawn(path, POSICION + PIZZERIA + unreal.Vector(-y, x, z), 90, "Parking/Pizzeria")

    if CON_CALLES:
        spawn(BASE + "/Meshes/SM_Road_VadoAncho", POSICION + unreal.Vector(1100, 1650, 0))
        spawn(BASE + "/Meshes/SM_Road_VadoLateral", POSICION + unreal.Vector(-2200, 550, 0), 90)
        for name, offset, yaw in (("SM_Road_Straight", unreal.Vector(-1100, 1650, 0), 0), ("SM_Road_Straight", unreal.Vector(0, 1650, 0), 0),
                                  ("SM_Road_Straight", unreal.Vector(-2200, -550, 0), -90), ("SM_Road_Curve", unreal.Vector(-2200, 1650, 0), -180)):
            if assets.does_asset_exist("/Game/Carretera/Meshes/" + name):
                spawn("/Game/Carretera/Meshes/" + name, POSICION + offset, yaw)

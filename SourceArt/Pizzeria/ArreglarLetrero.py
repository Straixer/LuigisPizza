import unreal

meshes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
for path in unreal.EditorAssetLibrary.list_assets("/Game/Pizzeria/Meshes"):
    mesh = unreal.load_asset(path)
    if not isinstance(mesh, unreal.StaticMesh):
        continue
    settings = mesh.get_editor_property("nanite_settings")
    if settings.enabled:
        settings.enabled = False
        meshes.set_nanite_settings(mesh, settings, True)
        unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    unreal.log("%s: %d triangulos" % (mesh.get_name(), mesh.get_num_triangles(0)))

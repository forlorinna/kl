extends SceneTree

func _initialize() -> void:
	call_deferred("_capture")

func _capture() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 3:
		quit(2)
		return
	if ResourceLoader.exists("res://art/sultan_abdul_samad.glb"):
		push_error("The artwork was expected to be absent from the base game pack.")
		quit(1)
		return
	var importer: RefCounted = load("res://dataran_pack.gd").new()
	var result: Error = importer.import_pack(args[0])
	if result != OK:
		push_error("The Dataran volume could not be installed: " + error_string(result))
		quit(1)
		return

	var stage: Node3D = load("res://driving/corridor.tscn").instantiate()
	root.add_child(stage)
	stage.set_physics_process(false)
	stage.controls.hide()
	var placement: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[1]))
	var east_north: Array = placement["origin_east_north_m"]
	var datum := Vector3(east_north[0],placement["road_relative_height_m"],-east_north[1])
	var anchor := stage.find_child("*801337963*",true,false) as Node3D
	if anchor == null:
		print(stage.get_tree_string_pretty())
		push_error("The driving runtime did not instantiate the optional landmark.")
		quit(1)
		return
	stage.view.position = datum + Vector3(-180,15,0)
	stage.view.look_at(datum + Vector3(7,16,0))
	stage.view.fov = 73
	for i in 12:
		await RenderingServer.frame_post_draw
	var code := root.get_texture().get_image().save_png(args[2])
	print("Dataran volume loaded into the exported base game: ",anchor.name)
	quit(0 if code == OK else 1)

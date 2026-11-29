extends SceneTree

func _initialize() -> void:
	call_deferred("_capture")

func _capture() -> void:
	var args := OS.get_cmdline_user_args()
	if args.is_empty():
		quit(2)
		return
	for arg in args:
		if arg.begins_with("--locale="):
			TranslationServer.set_locale(arg.get_slice("=",1))
	var stage: Node3D = load("res://driving/corridor.tscn").instantiate()
	root.add_child(stage)
	stage.set_physics_process(false)
	for arg in args:
		if arg.begins_with("--checkpoint="):
			for point in stage.checkpoints:
				if point["id"] == arg.get_slice("=",1):
					stage.distance = float(point["distance_m"]) - 6.0
					stage._step(0.0,false,false,0.0)
					stage._place_camera()
					stage._update_hud()
	for i in 8:
		await RenderingServer.frame_post_draw
	var error := root.get_texture().get_image().save_png(args[0])
	quit(0 if error == OK else 1)

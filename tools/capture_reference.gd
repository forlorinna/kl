extends SceneTree

func _initialize() -> void:
	call_deferred("_capture")

func _capture() -> void:
	var world: Node3D = load("res://main.tscn").instantiate()
	root.add_child(world)
	world._change_state("walk")
	world.set_physics_process(false)
	world.viewport_ui.hide()
	var point: Array = world.feature_data["geotag_camera"]
	var towers: Array = world.feature_data["tower_center"]
	world.player.position = Vector3(point[0],0,-point[1])
	world.player.rotation.y = -atan2(towers[0]-point[0], towers[1]-point[1])
	world.camera.rotation_degrees.x = 28
	world.camera.fov = 111
	for i in 10:
		await RenderingServer.frame_post_draw
	var output := OS.get_cmdline_user_args()[0]
	var code := root.get_texture().get_image().save_png(output)
	quit(0 if code == OK else 1)

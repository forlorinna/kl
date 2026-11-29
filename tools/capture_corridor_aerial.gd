extends SceneTree

const FRAMES_PER_HEIGHT := 144

func _initialize() -> void:
	call_deferred("_record")

func _record() -> void:
	var world: Node3D = load("res://driving/corridor.tscn").instantiate()
	root.add_child(world)
	world.set_physics_process(false)
	var focal_point: Vector3 = world._sample(float(world.checkpoints[1]["distance_m"]))
	for altitude in [500.0,1000.0]:
		world.aerial_height = altitude
		world._build_hud()
		world._update_hud()
		for i in range(FRAMES_PER_HEIGHT):
			var angle := lerpf(.22,1.82,float(i)/float(FRAMES_PER_HEIGHT-1))
			var orbit := Vector3(cos(angle)*500.0,altitude,sin(angle)*500.0)
			world.view.position = focal_point + orbit
			world.view.look_at(focal_point + Vector3.UP*75.0)
			await RenderingServer.frame_post_draw
	quit()

extends SceneTree

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var stage: Node3D = load("res://driving/corridor.tscn").instantiate()
	root.add_child(stage)
	stage.set_physics_process(false)
	var failures := 0
	var expected := ["setapak","klcc","trx","pavilion","merdeka118","dataran"]
	for i in expected.size():
		if stage.checkpoints[i].id != expected[i]:
			failures += 1
	var tick := 0
	var max_step := 0.0
	var last_distance := 0.0
	var last_checkpoint := 1
	while stage.distance < stage.course_length and tick < 90000:
		stage._step(1.0/60.0,true,false,0.0)
		var step: float = stage.distance-last_distance
		max_step = maxf(max_step,step)
		if step < 0.0 or step > .501:
			failures += 1
			break
		if stage.checkpoint != last_checkpoint:
			print("Reached ",stage.checkpoints[last_checkpoint].id," at ",stage.distance," m")
			last_checkpoint = stage.checkpoint
		if tick % 300 == 0:
			stage._place_camera()
			if !stage.view.position.is_finite():
				failures += 1
				break
		last_distance = stage.distance
		tick += 1
	if stage.distance != stage.course_length:
		failures += 1
	print("OSM route driven to ",stage.distance," m; steps=",tick,"; largest physics step=",max_step," m")
	quit(1 if failures else 0)

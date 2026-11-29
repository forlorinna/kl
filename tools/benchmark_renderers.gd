extends SceneTree

const WARM_UP_FRAMES := 12
const MEASURED_FRAMES := 30

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2 or args[0] not in ["klcc", "splat", "occlusion"]:
		push_error("Expected scene (klcc, splat, occlusion) and absolute output stem")
		quit(2)
		return
	var scene_name := args[0]
	if scene_name == "klcc":
		var world: Node3D = load("res://main.tscn").instantiate()
		root.add_child(world)
		world.viewport_ui.hide()
	else:
		var lab: Node3D = load("res://benchmark/benchmark.tscn").instantiate()
		root.add_child(lab)
		lab.shield.visible = scene_name == "occlusion"

	for i in WARM_UP_FRAMES:
		await RenderingServer.frame_post_draw
	var frame_times: Array[float] = []
	var last_tick := Time.get_ticks_usec()
	for i in MEASURED_FRAMES:
		await RenderingServer.frame_post_draw
		var tick := Time.get_ticks_usec()
		frame_times.append((tick - last_tick) / 1000.0)
		last_tick = tick

	var sorted_times := frame_times.duplicate()
	sorted_times.sort()
	var total := 0.0
	for elapsed in frame_times:
		total += elapsed
	var metrics := {
		"scene": scene_name,
		"width": root.get_texture().get_width(), "height": root.get_texture().get_height(),
		"sample_frames": MEASURED_FRAMES, "warm_up_frames": WARM_UP_FRAMES,
		"adapter": RenderingServer.get_video_adapter_name(),
		"frame_interval_ms_p50": sorted_times[int(floor((sorted_times.size() - 1) * .5))],
		"frame_interval_ms_p95": sorted_times[int(ceil((sorted_times.size() - 1) * .95))],
		"frames_per_second_mean": 1000.0 * frame_times.size() / total,
		"engine_static_memory_bytes": OS.get_static_memory_usage(),
		"process_rss_kib": _rss_kib(),
		"frame_interval_ms": frame_times
	}
	var file := FileAccess.open(args[1] + ".json", FileAccess.WRITE)
	if file == null:
		quit(1)
		return
	file.store_string(JSON.stringify(metrics, "\t") + "\n")
	file.close()
	var code := root.get_texture().get_image().save_png(args[1] + ".png")
	quit(0 if code == OK else 1)

func _rss_kib() -> int:
	for line in FileAccess.get_file_as_string("/proc/self/status").split("\n"):
		if line.begins_with("VmRSS:"):
			return int(line.trim_prefix("VmRSS:").strip_edges().get_slice(" ", 0))
	return -1

extends SceneTree

const RailPack = preload("res://rail_pack.gd")
var failures := 0

func _initialize() -> void:
	call_deferred("_run")

func _check(condition: bool, description: String) -> void:
	print(("PASS " if condition else "FAIL ") + description)
	if !condition:
		failures += 1

func _run() -> void:
	var instance: Node3D = load("res://main.tscn").instantiate()
	root.add_child(instance)
	_check(instance.state == "title", "main scene starts at title")
	instance._change_state("walk")
	for tick in 30:
		await physics_frame
	_check(instance.player.is_on_floor(), "walker lands on the world datum")
	var original: Vector3 = instance.player.position
	Input.action_press("walk_forward")
	for tick in 45:
		await physics_frame
	Input.action_release("walk_forward")
	_check(instance.player.position.distance_to(original) > .55, "input drives a continuous world-space walk")
	instance._change_state("map")
	_check(is_instance_valid(instance.active_map) and instance.active_map.features.size() > 0, "map uses geographic vector data")
	instance._go_back()
	_check(instance.state == "walk", "back returns to the walking camera")
	TranslationServer.set_locale("zh_CN")
	_check(TranslationServer.translate("EXPLORE") == "探索 KLCC", "Chinese translation resource")
	TranslationServer.set_locale("ms")
	_check(TranslationServer.translate("EXPLORE") == "Jelajah KLCC", "Malay translation resource")

	var args := OS.get_cmdline_user_args()
	if args.size() == 1:
		var pack := RailPack.new()
		var data := FileAccess.get_file_as_bytes(args[0])
		var bad := "user://rail-damaged.pck"
		var out := FileAccess.open(bad, FileAccess.WRITE)
		data[data.size()/2] = data[data.size()/2] ^ 0x01
		out.store_buffer(data)
		out.close()
		_check(pack.import_pack(bad) == ERR_FILE_CORRUPT, "same-length corrupted PCK rejected by SHA-256")
		_check(pack.import_pack(args[0]) == OK and pack.route_count() == 6, "verified PCK mounts and exposes six route records")
		_check(RailPack.new().mount_saved(), "saved PCK loads through a fresh resource manager")
		_check(pack.import_pack(bad) == ERR_FILE_CORRUPT and pack.route_count() == 6,
			"damaged import preserves the installed resource")
	instance.queue_free()
	await process_frame
	quit(1 if failures else 0)

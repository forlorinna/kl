extends SceneTree

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2:
		quit(2)
		return
	var pack := PCKPacker.new()
	var result := pack.pck_start(args[1], 32)
	if result == OK:
		result = pack.add_file("res://packs/rail-reference/transit_graph.json", args[0])
	if result == OK:
		result = pack.flush()
	quit(0 if result == OK else 1)

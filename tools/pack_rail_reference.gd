extends SceneTree

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() not in [2,3]:
		quit(2)
		return
	var pack := PCKPacker.new()
	var result := pack.pck_start(args[1], 32)
	if result == OK:
		var entry := args[2] if args.size() == 3 else "res://packs/rail-reference/transit_graph.json"
		result = pack.add_file(entry, args[0])
	if result == OK:
		result = pack.flush()
	quit(0 if result == OK else 1)

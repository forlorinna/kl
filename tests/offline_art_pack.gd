extends SceneTree

const DataranPack = preload("res://dataran_pack.gd")

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 1:
		quit(2)
		return
	var source := FileAccess.open(args[0],FileAccess.READ)
	if source == null:
		quit(2)
		return
	var pack := DataranPack.new()
	var count := 512 * 1024
	var partial := FileAccess.open(pack.installed + ".tmp",FileAccess.WRITE)
	partial.store_buffer(source.get_buffer(count))
	partial.close()
	source.close()
	var status := pack.import_pack(args[0])
	if status != OK or FileAccess.file_exists(pack.installed + ".tmp"):
		push_error("Could not resume and verify Dataran artwork: %s" % error_string(status))
		quit(1)
		return
	var geometry := pack.instantiate_landmark()
	if geometry == null or geometry.get_child_count() == 0:
		push_error("Verified PCK could not instantiate landmark geometry")
		quit(1)
		return
	print("Resumed from ",count," actual bytes; SHA-256 verified; Godot instantiated ",geometry.get_child_count()," root children")
	geometry.free()
	quit()

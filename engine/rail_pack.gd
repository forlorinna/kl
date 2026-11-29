extends RefCounted

const MANIFEST = "res://data/rail_reference_manifest.json"
const INSTALLED = "user://rail-reference-v1.pck"
const PACKED_DATA = "res://packs/rail-reference/transit_graph.json"

var expected: Dictionary
var mounted := false

func _init() -> void:
	expected = JSON.parse_string(FileAccess.get_file_as_string(MANIFEST))

func mount_saved() -> bool:
	if mounted:
		return true
	if !FileAccess.file_exists(INSTALLED) or FileAccess.get_sha256(INSTALLED) != expected["sha256"]:
		return false
	mounted = ProjectSettings.load_resource_pack(INSTALLED, false) and FileAccess.file_exists(PACKED_DATA)
	return mounted

func import_pack(source_path: String) -> Error:
	var source := FileAccess.open(source_path, FileAccess.READ)
	if source == null:
		return FileAccess.get_open_error()
	if source.get_length() != int(expected["bytes"]):
		return ERR_FILE_CORRUPT
	var temp_path := INSTALLED + ".tmp"
	var temp := FileAccess.open(temp_path, FileAccess.WRITE)
	if temp == null:
		return FileAccess.get_open_error()
	while source.get_position() < source.get_length():
		var remaining := source.get_length() - source.get_position()
		var bytes := source.get_buffer(mini(remaining, 65536))
		if bytes.is_empty() or !temp.store_buffer(bytes):
			temp.close()
			DirAccess.remove_absolute(temp_path)
			return ERR_CANT_CREATE
	temp.close()
	if FileAccess.get_sha256(temp_path) != expected["sha256"]:
		DirAccess.remove_absolute(temp_path)
		return ERR_FILE_CORRUPT
	var error := DirAccess.rename_absolute(temp_path, INSTALLED)
	if error != OK:
		DirAccess.remove_absolute(temp_path)
		return error
	return OK if mount_saved() else ERR_FILE_CANT_OPEN

func route_count() -> int:
	if !mounted:
		return 0
	var graph: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(PACKED_DATA))
	return graph["routes"].size()

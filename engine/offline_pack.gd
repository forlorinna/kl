extends RefCounted

const BUFFER_BYTES := 256 * 1024

var expected: Dictionary
var mounted := false
var installed: String
var primary_entry: String

func _init(manifest_path: String, installed_path: String, entry_path: String) -> void:
	expected = JSON.parse_string(FileAccess.get_file_as_string(manifest_path))
	installed = installed_path
	primary_entry = entry_path

func mount_saved() -> bool:
	if mounted:
		return true
	if !FileAccess.file_exists(installed) or FileAccess.get_sha256(installed) != expected["sha256"]:
		return false
	mounted = ProjectSettings.load_resource_pack(installed, false) and FileAccess.file_exists(primary_entry)
	return mounted

func import_pack(source_path: String) -> Error:
	var source := FileAccess.open(source_path, FileAccess.READ)
	if source == null:
		return FileAccess.get_open_error()
	if source.get_length() != int(expected["bytes"]):
		return ERR_FILE_CORRUPT
	if mount_saved():
		# Validate a requested reimport without changing a currently mounted pack.
		return OK if FileAccess.get_sha256(source_path) == expected["sha256"] else ERR_FILE_CORRUPT
	var temp_path := installed + ".tmp"
	var partial_bytes := FileAccess.get_size(temp_path) if FileAccess.file_exists(temp_path) else 0
	if partial_bytes < 0 or partial_bytes > source.get_length():
		DirAccess.remove_absolute(temp_path)
		partial_bytes = 0
	var directory := DirAccess.open("user://")
	if directory == null or directory.get_space_left() < source.get_length() - partial_bytes:
		return ERR_CANT_CREATE
	var temp := FileAccess.open(temp_path, FileAccess.READ_WRITE if partial_bytes > 0 else FileAccess.WRITE)
	if temp == null:
		return FileAccess.get_open_error()
	source.seek(partial_bytes)
	temp.seek(partial_bytes)
	while source.get_position() < source.get_length():
		var remaining := source.get_length() - source.get_position()
		var chunk := source.get_buffer(mini(remaining,BUFFER_BYTES))
		if chunk.is_empty() or !temp.store_buffer(chunk):
			temp.close()
			return ERR_CANT_CREATE
	temp.close()
	if FileAccess.get_sha256(temp_path) != expected["sha256"]:
		DirAccess.remove_absolute(temp_path)
		return ERR_FILE_CORRUPT
	var error := DirAccess.rename_absolute(temp_path,installed)
	if error != OK:
		return error
	return OK if mount_saved() else ERR_FILE_CANT_OPEN

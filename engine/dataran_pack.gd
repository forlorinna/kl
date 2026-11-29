extends "res://offline_pack.gd"

const ENTRY := "res://packs/dataran/sultan_abdul_samad.glb"

func _init() -> void:
	super("res://data/dataran_art_manifest.json","user://dataran-art-v1.pck",ENTRY)

func instantiate_landmark() -> Node:
	if !mount_saved():
		return null
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	var code := document.append_from_buffer(FileAccess.get_file_as_bytes(ENTRY),"",state)
	return document.generate_scene(state) if code == OK else null

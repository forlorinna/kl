extends "res://offline_pack.gd"

const MANIFEST = "res://data/rail_reference_manifest.json"
const INSTALLED = "user://rail-reference-v1.pck"
const PACKED_DATA = "res://packs/rail-reference/transit_graph.json"

func _init() -> void:
	super(MANIFEST,INSTALLED,PACKED_DATA)

func route_count() -> int:
	if !mounted:
		return 0
	var graph: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(PACKED_DATA))
	return graph["routes"].size()

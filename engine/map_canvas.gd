extends Control

const ROAD = Color("#54717E")
const PATH = Color("#9CB6AE")
const WATER = Color("#24575C")
const PARK = Color("#233F39")
const PLAYER = Color("#E5B76A")

var features: Array
var player: Node3D
var is_detail := false
var zoom := 1.0
var pan := Vector2.ZERO
var map_center := Vector2.ZERO
var dragging := false
var last_position := Vector3.INF
var last_heading := INF

func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color("#10222A"))
	for feature in features:
		var points := PackedVector2Array()
		for vertex in feature.points:
			points.append(_project(Vector2(vertex[0], -vertex[1])))
		match feature.kind:
			"park", "water":
				if points.size() > 3 and points[0].is_equal_approx(points[-1]):
					points.remove_at(points.size() - 1)
					draw_colored_polygon(points, PARK if feature.kind == "park" else WATER)
			"road", "path":
				if points.size() > 1:
					draw_polyline(points, ROAD if feature.kind == "road" else PATH, 2.2 if is_detail else 1.0, true)
	if is_instance_valid(player):
		var center := _project(Vector2(player.position.x, player.position.z))
		var heading := -player.rotation.y
		var marker := PackedVector2Array([Vector2(0,-12), Vector2(8,8), Vector2(0,4), Vector2(-8,8)])
		for i in marker.size():
			marker[i] = center + marker[i].rotated(heading) * (1.0 if is_detail else .72)
		draw_colored_polygon(marker, PLAYER)
	draw_string(ThemeDB.fallback_font, Vector2(size.x - 30, 30), "N", HORIZONTAL_ALIGNMENT_LEFT, -1, 19, Color.WHITE)

func _project(coordinate: Vector2) -> Vector2:
	var center := map_center
	if !is_detail and is_instance_valid(player):
		center = Vector2(player.position.x, player.position.z)
	var span := 660.0 if is_detail else 265.0
	return size * .5 + (coordinate - center) * (minf(size.x, size.y) / span * zoom) + pan

func _process(_delta: float) -> void:
	if visible and is_instance_valid(player) and (last_position != player.position or last_heading != player.rotation.y):
		last_position = player.position
		last_heading = player.rotation.y
		queue_redraw()

func _gui_input(event: InputEvent) -> void:
	if !is_detail:
		return
	if event is InputEventScreenDrag:
		pan += event.relative
	elif event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT:
			dragging = event.pressed
		elif event.pressed and event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
			zoom = clampf(zoom * (1.15 if event.button_index == MOUSE_BUTTON_WHEEL_UP else 1.0/1.15), .6, 6.0)
	elif event is InputEventMouseMotion and dragging:
		pan += event.relative
	queue_redraw()

func recenter() -> void:
	map_center = Vector2(player.position.x, player.position.z)
	pan = Vector2.ZERO
	zoom = 1.0
	queue_redraw()

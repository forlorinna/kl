extends Node3D

const MapCanvas = preload("res://map_canvas.gd")
const RailPack = preload("res://rail_pack.gd")
const DataranPack = preload("res://dataran_pack.gd")
const TOWER = preload("res://art/petronas.glb")
const PARK = preload("res://art/klcc_terrain.glb")

var state := ""
var locale := "en"
var rail_pack: RefCounted
var dataran_pack: RefCounted
var import_error: int = OK
var colors: Dictionary
var feature_data: Dictionary
var player: CharacterBody3D
var camera: Camera3D
var preview: Camera3D
var viewport_ui: Control
var move_id := -1
var look_id := -1
var stick := Vector2.ZERO
var stick_origin := Vector2.ZERO
var stick_knob: Panel
var stick_zone: Rect2
var layout_scale := 1.0
var active_map: Control

func _ready() -> void:
	colors = _json("res://data/design_tokens.json")["colors"]
	locale = TranslationServer.get_locale()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--locale="):
			TranslationServer.set_locale(arg.get_slice("=", 1))
			locale = TranslationServer.get_locale()
	feature_data = _json("res://data/klcc_map.json")
	rail_pack = RailPack.new()
	rail_pack.mount_saved()
	dataran_pack = DataranPack.new()
	dataran_pack.mount_saved()
	_setup_world()
	var layer := CanvasLayer.new()
	add_child(layer)
	viewport_ui = Control.new()
	viewport_ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(viewport_ui)
	get_viewport().size_changed.connect(_layout)
	_change_state("title")
	for arg in OS.get_cmdline_user_args():
		if arg == "--walk":
			_change_state("walk")
		elif arg == "--map":
			_change_state("map")
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture="):
			_capture(arg.get_slice("=", 1))

func _json(path: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(path))

func _setup_world() -> void:
	add_child(TOWER.instantiate())
	add_child(PARK.instantiate())
	_add_fountains()
	var body := StaticBody3D.new()
	var ground := CollisionShape3D.new()
	var floor_shape := BoxShape3D.new()
	floor_shape.size = Vector3(700, 1, 700)
	ground.position = Vector3(35,-.51,110)
	ground.shape = floor_shape
	body.add_child(ground)
	add_child(body)
	for ring in feature_data["lake_barriers"]:
		for i in range(ring.size() - 1):
			var a := Vector3(ring[i][0], .71, -ring[i][1])
			var b := Vector3(ring[i+1][0], .71, -ring[i+1][1])
			var shore := BoxShape3D.new()
			shore.size = Vector3(a.distance_to(b), 1.45, .30)
			var barrier := CollisionShape3D.new()
			barrier.shape = shore
			barrier.position = (a+b)/2
			barrier.rotation.y = -atan2(b.z-a.z,b.x-a.x)
			body.add_child(barrier)
	player = CharacterBody3D.new()
	var collider := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = .28
	capsule.height = 1.72
	collider.position.y = .86
	collider.shape = capsule
	player.add_child(collider)
	set_spawn()
	camera = Camera3D.new()
	camera.position.y = 1.65
	camera.rotation_degrees.x = 28
	camera.fov = 76
	camera.near = .06
	camera.far = 1700
	player.add_child(camera)
	add_child(player)
	preview = Camera3D.new()
	preview.fov = 54
	preview.near = .75
	preview.far = 2100
	add_child(preview)
	var midpoint: Array = feature_data["tower_center"]
	preview.position = Vector3(midpoint[0]+236, 47, -midpoint[1]+384)
	preview.look_at(Vector3(midpoint[0]-71, 202, -midpoint[1]))
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-51, 38, 0)
	sun.light_color = Color("#FFF2DA")
	sun.light_energy = .88
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 420
	add_child(sun)
	var sky_material := PanoramaSkyMaterial.new()
	sky_material.panorama = preload("res://art/partly_cloudy.hdr")
	sky_material.energy_multiplier = 1.05
	var sky := Sky.new()
	sky.sky_material = sky_material
	var environment := Environment.new()
	environment.background_mode = Environment.BG_SKY
	environment.sky = sky
	environment.sky_rotation.y = 2.1
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color("#DBE8F0")
	environment.ambient_light_energy = .68
	var world := WorldEnvironment.new()
	world.environment = environment
	add_child(world)

func set_spawn() -> void:
	var spawn: Array = feature_data["spawn"]
	var towers: Array = feature_data["tower_center"]
	player.position = Vector3(spawn[0], .06, -spawn[1])
	var direction := Vector2(towers[0]-spawn[0], towers[1]-spawn[1])
	player.rotation.y = -atan2(direction.x, direction.y)

func _change_state(next: String) -> void:
	state = next
	move_id = -1
	look_id = -1
	stick = Vector2.ZERO
	if state in ["title","resources"]:
		preview.make_current()
	else:
		camera.make_current()
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if state == "walk" and !OS.has_feature("mobile") else Input.MOUSE_MODE_VISIBLE
	_layout()

func _layout() -> void:
	var available := get_viewport().get_visible_rect().size
	var area := Rect2(Vector2.ZERO, available)
	if OS.has_feature("mobile"):
		var safe := DisplayServer.get_display_safe_area()
		if safe.size.x > 0 and safe.size.y > 0 and safe.size.x <= available.x and safe.size.y <= available.y:
			area = Rect2(safe)
	layout_scale = area.size.y / 1080.0
	if layout_scale <= 0.0:
		return
	viewport_ui.position = area.position
	viewport_ui.scale = Vector2.ONE * layout_scale
	viewport_ui.size = area.size / layout_scale
	for child in viewport_ui.get_children():
		viewport_ui.remove_child(child)
		child.queue_free()
	var width := viewport_ui.size.x
	match state:
		"title":
			_title(width)
		"walk":
			_walk_hud(width)
		"map":
			_map(width)
		"pause":
			_pause(width)
		"resources":
			_resources(width)

func _panel(parent: Control, area: Rect2, color: Color, radius := 16) -> Panel:
	var panel := Panel.new()
	panel.position = area.position
	panel.size = area.size
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.add_theme_stylebox_override("panel", _style(color, radius))
	parent.add_child(panel)
	return panel

func _style(color: Color, radius := 16) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = color
	style.set_corner_radius_all(radius)
	return style

func _label(parent: Control, value: String, area: Rect2, px: int, tinted := false) -> Label:
	var label := Label.new()
	label.position = area.position
	label.size = area.size
	label.text = value
	label.add_theme_font_override("font", preload("res://ui/NotoSansSC.ttf"))
	label.add_theme_font_size_override("font_size", px)
	label.add_theme_color_override("font_color", Color(colors["accent"] if tinted else colors["text"]))
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(label)
	return label

func _button(parent: Control, key: String, area: Rect2, callback: Callable, primary := false) -> Button:
	var button := Button.new()
	button.position = area.position
	button.custom_minimum_size = area.size
	button.size = area.size
	button.text = tr(key)
	button.add_theme_font_override("font", preload("res://ui/NotoSansSC.ttf"))
	button.add_theme_font_size_override("font_size", 28)
	button.add_theme_color_override("font_color", Color(colors["background"] if primary else colors["text"]))
	button.add_theme_color_override("font_hover_color", Color(colors["background"] if primary else colors["text"]))
	button.add_theme_color_override("font_pressed_color", Color(colors["background"] if primary else colors["text"]))
	button.add_theme_stylebox_override("normal", _style(Color(colors["accent"] if primary else colors["surface"])))
	button.add_theme_stylebox_override("hover", _style(Color("#F4C785" if primary else colors["elevated"])))
	button.add_theme_stylebox_override("pressed", _style(Color("#C09254" if primary else "#264353")))
	var focus := _style(Color.TRANSPARENT)
	focus.set_border_width_all(3)
	focus.border_color = Color(colors["focus"])
	button.add_theme_stylebox_override("focus", focus)
	button.pressed.connect(callback)
	parent.add_child(button)
	return button

func _title(width: float) -> void:
	_panel(viewport_ui, Rect2(80,200,560,732), Color("#0B1118DD"))
	_label(viewport_ui, "Project Real KL", Rect2(96,224,516,86), 64)
	_label(viewport_ui, tr("AREA_TITLE"), Rect2(96,312,480,58), 26)
	_button(viewport_ui, "EXPLORE", Rect2(96,390,480,84), func(): _change_state("walk"), true)
	var lang := _button(viewport_ui, "LANGUAGE", Rect2(96,490,480,84), _change_language)
	lang.text = tr("LANGUAGE") + "  /  " + tr("LANG_NAME")
	_button(viewport_ui, "BENCHMARK", Rect2(96,590,480,84), func(): get_tree().change_scene_to_file("res://benchmark/benchmark.tscn"))
	_button(viewport_ui, "RESOURCES", Rect2(96,690,480,84), func(): _change_state("resources"))
	_button(viewport_ui, "DRIVE_OPEN", Rect2(96,790,480,84), func(): get_tree().change_scene_to_file("res://driving/corridor.tscn"))
	var note := _label(viewport_ui, tr("CANDIDATE"), Rect2(width-520,1000,484,42), 22)
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT

func _change_language() -> void:
	var languages := ["en", "zh_CN", "ms"]
	locale = languages[(languages.find(locale) + 1) % languages.size()]
	TranslationServer.set_locale(locale)
	_layout()

func _walk_hud(width: float) -> void:
	var map := _draw_map(Rect2(36,36,236,236), false)
	var opener := _button(viewport_ui, "MAP", Rect2(36,36,236,236), func(): _change_state("map"))
	opener.modulate.a = 0.0
	opener.focus_mode = Control.FOCUS_NONE
	map.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_panel(viewport_ui, Rect2(292,36,400,84), Color("#0B1118DD"))
	_label(viewport_ui, "KLCC Park", Rect2(308,40,360,40), 30)
	_label(viewport_ui, tr("AREA_STATUS"), Rect2(308,77,360,32), 22, true)
	var button_size := maxf(72, 48.0 * maxf(1.0, DisplayServer.screen_get_dpi() / 160.0) / layout_scale if OS.has_feature("mobile") else 72.0)
	var pause_button := _button(viewport_ui, "PAUSE", Rect2(width-36-button_size,36,button_size,button_size), func(): _change_state("pause"))
	pause_button.text = ""
	pause_button.tooltip_text = tr("PAUSE")
	var icon := TextureRect.new()
	icon.texture = preload("res://ui/pause.svg")
	icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pause_button.add_child(icon)
	icon.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	icon.position = Vector2.ONE * ((button_size-36.0)/2.0)
	icon.size = Vector2(36,36)
	stick_zone = Rect2(24,704,340,340)
	if OS.has_feature("mobile") or "--touch-ui" in OS.get_cmdline_user_args():
		var outer := _panel(viewport_ui, Rect2(64,766,236,236), Color("#141F2980"), 118)
		var ring := _style(Color("#141F2980"), 118)
		ring.set_border_width_all(3)
		ring.border_color = Color("#A5EAF077")
		outer.add_theme_stylebox_override("panel", ring)
		stick_knob = _panel(viewport_ui, Rect2(138,840,88,88), Color("#D6E6EA99"), 44)

func _draw_map(area: Rect2, full: bool) -> Control:
	var map := MapCanvas.new()
	map.features = feature_data["features"]
	map.player = player
	map.is_detail = full
	if full:
		map.recenter()
	map.clip_contents = true
	map.position = area.position
	map.size = area.size
	viewport_ui.add_child(map)
	return map

func _map(width: float) -> void:
	_panel(viewport_ui, Rect2(0,0,width,1080), Color("#0B1118F8"), 0)
	_label(viewport_ui, tr("MAP_TITLE"), Rect2(36,32,460,65), 36)
	_button(viewport_ui, "CLOSE", Rect2(width-216,36,180,60), func(): _change_state("walk"))
	active_map = _draw_map(Rect2(36,108,width-72,876), true)
	_button(viewport_ui, "CENTER", Rect2(width-224,884,160,72), func():
		active_map.recenter())
	_label(viewport_ui, "© OpenStreetMap contributors  ·  ODbL 1.0", Rect2(36,992,800,44), 22)

func _pause(width: float) -> void:
	var x := width / 2.0 - 300.0
	_panel(viewport_ui, Rect2(x,266,600,490), Color("#0B1118EF"))
	_label(viewport_ui, tr("PAUSE"), Rect2(x+32,298,530,74), 44)
	_button(viewport_ui, "RESUME", Rect2(x+32,417,536,80), func(): _change_state("walk"), true)
	_button(viewport_ui, "MAP", Rect2(x+32,509,536,80), func(): _change_state("map"))
	_button(viewport_ui, "TITLE", Rect2(x+32,601,536,80), func(): _change_state("title"))

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and !event.echo:
		if event.keycode == KEY_ESCAPE:
			_go_back()
		if event.keycode == KEY_M and state == "walk":
			_change_state("map")
	if state != "walk":
		return
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		_look(event.relative)
	elif event is InputEventScreenTouch:
		if event.pressed:
			var point: Vector2 = (event.position - viewport_ui.position) / layout_scale
			if move_id == -1 and stick_zone.has_point(point):
				move_id = event.index
				stick_origin = point
			elif look_id == -1:
				look_id = event.index
		elif event.index == move_id:
			move_id = -1
			_set_stick(Vector2.ZERO)
		elif event.index == look_id:
			look_id = -1
	elif event is InputEventScreenDrag:
		if event.index == move_id:
			var point: Vector2 = (event.position - viewport_ui.position) / layout_scale
			_set_stick((point - stick_origin).limit_length(92.0) / 92.0)
		elif event.index == look_id:
			_look(event.relative / layout_scale)

func _go_back() -> void:
	if state == "resources":
		_change_state("title")
	elif state == "walk":
		_change_state("pause")
	elif state != "title":
		_change_state("walk")

func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_GO_BACK_REQUEST and viewport_ui:
		_go_back()

func _set_stick(vector: Vector2) -> void:
	var magnitude := vector.length()
	stick = vector.normalized() * maxf(0.0, (magnitude - .12) / .88)
	if is_instance_valid(stick_knob):
		stick_knob.position = Vector2(138,840) + vector * 72.0

func _look(delta: Vector2) -> void:
	player.rotate_y(-delta.x*.0023)
	camera.rotation.x = clampf(camera.rotation.x - delta.y*.0023, -1.42, 1.42)

func _physics_process(delta: float) -> void:
	if state != "walk":
		return
	var direction := Input.get_vector("walk_left", "walk_right", "walk_forward", "walk_backward")
	direction = (direction + stick).limit_length(1.0)
	var movement := player.transform.basis * Vector3(direction.x,0,direction.y)
	var speed := 4.5 if Input.is_action_pressed("walk_run") else 1.5
	player.velocity.x = movement.x * speed
	player.velocity.z = movement.z * speed
	player.velocity.y -= 9.81 * delta
	player.move_and_slide()
	var center: Array = feature_data["spawn"]
	player.position.x = clampf(player.position.x, center[0]-90, center[0]+75)
	player.position.z = clampf(player.position.z, -center[1]-32, -center[1]+88)

func _capture(path: String) -> void:
	for i in 6:
		await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	var error := image.save_png(path)
	get_tree().quit(0 if error == OK else 1)

func _resources(width: float) -> void:
	var panel_width := minf(1360.0, width - 72.0)
	var x := (width - panel_width) * .5
	_panel(viewport_ui, Rect2(x,100,panel_width,670), Color("#0B1118F3"))
	_label(viewport_ui, tr("RESOURCES"), Rect2(x+32,126,panel_width-64,72), 44)
	_label(viewport_ui, tr("RAIL_PACK"), Rect2(x+32,228,panel_width-380,54), 35)
	var info := tr("PACK_READY") % rail_pack.route_count() if rail_pack.mounted else tr("PACK_MISSING")
	_label(viewport_ui, info, Rect2(x+32,289,panel_width-380,44), 26)
	_label(viewport_ui, tr("DATARAN_PACK"), Rect2(x+32,382,panel_width-380,54), 35)
	var artwork := tr("DATARAN_READY") if dataran_pack.mounted else tr("DATARAN_OPTIONAL")
	_label(viewport_ui, artwork, Rect2(x+32,444,panel_width-380,44), 26)
	var supported := !OS.has_feature("mobile") or DisplayServer.has_feature(DisplayServer.FEATURE_NATIVE_DIALOG_FILE)
	var rail_import := _button(viewport_ui,"IMPORT",Rect2(x+panel_width-292,247,260,72),
		func(): _pick_pack("RAIL_PACK",rail_pack),true)
	var art_import := _button(viewport_ui,"IMPORT",Rect2(x+panel_width-292,401,260,72),
		func(): _pick_pack("DATARAN_PACK",dataran_pack),true)
	rail_import.disabled = !supported
	art_import.disabled = !supported
	if import_error != OK:
		_label(viewport_ui,tr("PACK_ERROR") % error_string(import_error),Rect2(x+32,522,panel_width-64,42),23,true)
	elif !supported:
		_label(viewport_ui,tr("NO_PICKER"),Rect2(x+32,522,panel_width-64,42),24)
	_button(viewport_ui,"BACK",Rect2(x+32,639,190,72),func(): _change_state("title"))

func _pick_pack(label: String, pack: RefCounted) -> void:
	var picker := FileDialog.new()
	picker.title = tr(label)
	picker.file_mode = FileDialog.FILE_MODE_OPEN_FILE
	picker.access = FileDialog.ACCESS_FILESYSTEM
	picker.use_native_dialog = DisplayServer.has_feature(DisplayServer.FEATURE_NATIVE_DIALOG_FILE)
	picker.add_filter("*.pck","RealKL PCK")
	picker.file_selected.connect(func(path: String):
		import_error = pack.import_pack(path)
		picker.queue_free()
		_layout())
	picker.canceled.connect(picker.queue_free)
	add_child(picker)
	picker.popup_centered_ratio(.75)

func _add_fountains() -> void:
	var droplet := SphereMesh.new()
	droplet.radius = .043
	droplet.height = .11
	droplet.radial_segments = 5
	droplet.rings = 2
	var water := StandardMaterial3D.new()
	water.albedo_color = Color("#C6E8E7B3")
	water.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	water.roughness = .22
	droplet.material = water
	for spring in feature_data.get("fountains", []):
		var spray := CPUParticles3D.new()
		spray.position = Vector3(spring.xy[0], .05, -spring.xy[1])
		spray.amount = 110
		spray.lifetime = 1.35
		spray.preprocess = 1.35
		spray.mesh = droplet
		spray.direction = Vector3.UP
		spray.spread = 10
		spray.initial_velocity_min = 5.2
		spray.initial_velocity_max = 7.1
		add_child(spray)

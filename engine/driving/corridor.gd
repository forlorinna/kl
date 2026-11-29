extends Node3D

const FONT = preload("res://ui/NotoSansSC.ttf")
const DATARAN_PACK = preload("res://dataran_pack.gd")
const ROAD = preload("res://art/stage2_corridor.glb")
const TOWERS = preload("res://art/petronas.glb")
const ROUTE_FILE := "res://data/stage2_corridor.json"

var points := PackedVector3Array()
var chainage := PackedFloat32Array()
var widths := PackedFloat32Array()
var checkpoints: Array
var course_length := 0.0
var distance := 0.0
var speed := 0.0
var steer := 0.0
var segment := 0
var checkpoint := 1
var gas_held := false
var brake_held := false
var replay_seconds := 0.0
var aerial_height := 0.0
var controls: Control
var pace_label: Label
var course_label: Label
var route_progress: ProgressBar
var view: Camera3D
var palette: Dictionary

func _ready() -> void:
	var route: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ROUTE_FILE))
	palette = JSON.parse_string(FileAccess.get_file_as_string("res://data/design_tokens.json"))["colors"]
	for row in route["points"]:
		points.append(Vector3(row[0], row[2], -row[1]))
		chainage.append(row[3])
		widths.append(row[4])
	checkpoints = route["checkpoints"]
	course_length = route["total_distance_m"]
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--route-replay-seconds="):
			replay_seconds = maxf(5.0, float(arg.get_slice("=", 1)))
		elif arg.begins_with("--aerial-height="):
			aerial_height = maxf(0.0, float(arg.get_slice("=", 1)))
	add_child(ROAD.instantiate())
	_add_landmark("res://art/stage2_context.glb",false)
	add_child(TOWERS.instantiate())
	_add_landmark("res://art/sultan_abdul_samad.glb",true)
	_add_environment()
	view = Camera3D.new()
	view.fov = 70
	view.near = .15
	view.far = 12000
	add_child(view)
	view.make_current()
	_place_camera()
	var layer := CanvasLayer.new()
	add_child(layer)
	controls = Control.new()
	controls.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(controls)
	_build_hud()
	get_viewport().size_changed.connect(_build_hud)
	_update_hud()
	print("REALKL_CORRIDOR_READY ",points.size()," samples")

func _add_landmark(path: String, from_pack: bool) -> void:
	if ResourceLoader.exists(path):
		add_child(load(path).instantiate())
		return
	if !from_pack:
		return
	var pack := DATARAN_PACK.new()
	var landmark := pack.instantiate_landmark()
	if landmark != null:
		add_child(landmark)

func _add_environment() -> void:
	var env := Environment.new()
	var background := PanoramaSkyMaterial.new()
	background.panorama = preload("res://art/partly_cloudy.hdr")
	background.energy_multiplier = 1.05
	var sky := Sky.new()
	sky.sky_material = background
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.sky_rotation.y = 2.1
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#DBE8F0")
	env.ambient_light_energy = .62
	env.fog_enabled = true
	env.fog_density = .00032
	env.fog_sky_affect = 0.0
	env.fog_light_color = Color("#ABBAC7")
	var world := WorldEnvironment.new()
	world.environment = env
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-51, 38, 0)
	sun.light_color = Color("#FFF2DA")
	sun.light_energy = .88
	sun.shadow_enabled = true
	add_child(sun)

func _sample(at: float) -> Vector3:
	var lo := 0
	var hi := chainage.size() - 1
	while hi-lo > 1:
		var mid := (lo+hi)/2
		if chainage[mid] <= at:
			lo = mid
		else:
			hi = mid
	var factor := clampf(inverse_lerp(chainage[lo], chainage[hi], at),0.0,1.0)
	return points[lo].lerp(points[hi],factor)

func _place_camera() -> void:
	if aerial_height > 0.0:
		var site := _sample(float(checkpoints[1]["distance_m"]))
		view.position = site + Vector3(300,aerial_height,565)
		view.look_at(site + Vector3(0.0, 35.0, 0.0))
		return
	var line := _sample(distance)
	var ahead := _sample(minf(course_length,distance+15.0))
	var behind := _sample(maxf(0.0,distance-5.0))
	var direction := (ahead-behind).normalized()
	var left := Vector3(direction.z,0,-direction.x).normalized()
	var lane := clampf(widths[segment]*.23+steer*.55,.42,widths[segment]*.39)
	view.position = line + left*lane + Vector3.UP*1.62
	view.look_at(view.position+Vector3(direction.x,direction.y*.55-.10,direction.z)*14.0)

func _step(delta: float, throttle: bool, brake: bool, steering: float) -> void:
	if throttle and !brake:
		speed = minf(30.0,speed+3.1*delta)
	elif brake:
		speed = maxf(0.0,speed-7.5*delta)
	else:
		speed = maxf(0.0,speed-.68*delta)
	steer = move_toward(steer,steering,delta*2.2)
	var progress := speed*delta if replay_seconds <= 0.0 else course_length*delta/replay_seconds
	var before := distance
	distance = minf(course_length,distance+progress)
	if before < 5.0 and distance >= 5.0:
		print("REALKL_CORRIDOR_MOVED ",distance," m")
	while segment+1 < chainage.size() and chainage[segment+1] < distance:
		segment += 1
	while checkpoint+1 < checkpoints.size() and distance >= float(checkpoints[checkpoint]["distance_m"]):
		checkpoint += 1
	if distance >= course_length:
		speed = 0.0

func _physics_process(delta: float) -> void:
	if aerial_height == 0.0:
		var steering := float(Input.is_action_pressed("walk_right")) - float(Input.is_action_pressed("walk_left"))
		_step(delta, gas_held or Input.is_action_pressed("walk_forward"), brake_held or Input.is_action_pressed("walk_backward"), steering)
		_place_camera()
	_update_hud()
	if replay_seconds > 0.0 and distance >= course_length:
		get_tree().quit()

func _go_back() -> void:
	get_tree().change_scene_to_file("res://main.tscn")

func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_GO_BACK_REQUEST and is_inside_tree():
		_go_back()

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
		_go_back()

func _build_hud() -> void:
	for node in controls.get_children():
		controls.remove_child(node)
		node.queue_free()
	var viewport := get_viewport().get_visible_rect().size
	var area := Rect2(Vector2.ZERO,viewport)
	if OS.has_feature("mobile"):
		var safe := DisplayServer.get_display_safe_area()
		if safe.size.x > 0 and safe.size.y > 0 and safe.size.x <= viewport.x and safe.size.y <= viewport.y:
			area = Rect2(safe)
	var scale := area.size.y / 1080.0
	if scale <= 0.0:
		return
	controls.position = area.position
	controls.scale = Vector2.ONE*scale
	controls.size = area.size/scale
	var width := controls.size.x
	var card_width := minf(610.0,width-255.0)
	_panel(Rect2(36,36,card_width,154))
	var name := _label(tr("DRIVE_SCOPE"),Rect2(58,48,card_width-44,37),23,true)
	if replay_seconds > 0.0:
		name.text = tr("DRIVE_REPLAY")
	if aerial_height > 0.0:
		name.text = tr("DRIVE_AERIAL") % int(aerial_height)
	course_label = _label("",Rect2(58,91,card_width-44,47),30)
	route_progress = ProgressBar.new()
	route_progress.position = Vector2(58,151)
	route_progress.size = Vector2(card_width-44,8)
	route_progress.show_percentage = false
	route_progress.max_value = course_length
	route_progress.mouse_filter = Control.MOUSE_FILTER_IGNORE
	route_progress.add_theme_stylebox_override("background",_style(Color(palette["elevated"]),4))
	route_progress.add_theme_stylebox_override("fill",_style(Color(palette["route"]),4))
	controls.add_child(route_progress)
	var back := _button(tr("BACK"),Rect2(width-198,36,162,78),false)
	back.pressed.connect(_go_back)
	if aerial_height > 0.0 or replay_seconds > 0.0:
		return
	_panel(Rect2(width*.5-146,893,292,150))
	pace_label = _label("",Rect2(width*.5-120,909,240,69),52)
	pace_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var traffic := _label(tr("DRIVE_KEEP_LEFT"),Rect2(width*.5-132,980,264,42),24,true)
	traffic.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	if OS.has_feature("mobile") or "--touch-ui" in OS.get_cmdline_user_args():
		var minimum := maxf(140.0,56.0*DisplayServer.screen_get_dpi()/160.0/scale)
		var brake := _button(tr("DRIVE_BRAKE"),Rect2(width-52-minimum*2,1044-minimum,minimum,minimum),false)
		var pedal := _button(tr("DRIVE_GO"),Rect2(width-36-minimum,1044-minimum,minimum,minimum),true)
		brake.button_down.connect(func(): brake_held = true)
		brake.button_up.connect(func(): brake_held = false)
		pedal.button_down.connect(func(): gas_held = true)
		pedal.button_up.connect(func(): gas_held = false)
	else:
		_panel(Rect2(36,971,440,72))
		_label(tr("DRIVE_KEYS"),Rect2(58,984,402,46),22)

func _update_hud() -> void:
	if !is_instance_valid(course_label):
		return
	var next: Dictionary = checkpoints[checkpoint]
	var remaining := maxf(0.0,float(next["distance_m"])-distance)/1000.0
	course_label.text = "%s   %.1f km" % [next["name"],remaining]
	if distance >= course_length:
		course_label.text = tr("DRIVE_END")
	route_progress.value = distance
	if is_instance_valid(pace_label):
		pace_label.text = "%02d km/h" % int(round(speed*3.6))

func _style(color: Color, corner := 16) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = color
	style.set_corner_radius_all(corner)
	return style

func _panel(area: Rect2) -> void:
	var panel := Panel.new()
	panel.position = area.position
	panel.size = area.size
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.add_theme_stylebox_override("panel",_style(Color("#0B1118EA")))
	controls.add_child(panel)

func _label(value: String, area: Rect2, size_px: int, accented := false) -> Label:
	var label := Label.new()
	label.text = value
	label.position = area.position
	label.size = area.size
	label.add_theme_font_override("font", FONT)
	label.add_theme_font_size_override("font_size",size_px)
	label.add_theme_color_override("font_color",Color(palette["accent"] if accented else palette["text"]))
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	controls.add_child(label)
	return label

func _button(value: String, area: Rect2, primary: bool) -> Button:
	var button := Button.new()
	button.text = value
	button.position = area.position
	button.size = area.size
	button.add_theme_font_override("font", FONT)
	button.add_theme_font_size_override("font_size",28)
	button.add_theme_color_override("font_color",Color(palette["background"] if primary else palette["text"]))
	button.add_theme_color_override("font_hover_color",Color(palette["background"] if primary else palette["text"]))
	button.add_theme_color_override("font_pressed_color",Color(palette["background"] if primary else palette["text"]))
	button.add_theme_stylebox_override("normal",_style(Color(palette["accent"] if primary else palette["surface"])))
	button.add_theme_stylebox_override("hover",_style(Color("#F4C785" if primary else palette["elevated"])))
	button.add_theme_stylebox_override("pressed",_style(Color("#C09254" if primary else "#264353")))
	var focus := _style(Color.TRANSPARENT)
	focus.set_border_width_all(3)
	focus.border_color = Color(palette["focus"])
	button.add_theme_stylebox_override("focus",focus)
	controls.add_child(button)
	return button

extends Node3D

const SAMPLE = preload("res://benchmark/plant.splat")
const SplatNode = preload("res://addons/gdgs/runtime/nodes/gaussian_splat_node.gd")
const FONT = preload("res://ui/NotoSansSC.ttf")

var view: Camera3D
var shield: MeshInstance3D
var angle := 0.0
var drag := false

func _ready() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("#151E26")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color.WHITE
	env.ambient_light_energy = .85
	var world := WorldEnvironment.new()
	world.environment = env
	add_child(world)
	var sample := SplatNode.new()
	sample.name = "CC_BY_4_Marcel_Padilla_Houseplant"
	sample.gaussian = SAMPLE
	add_child(sample)
	shield = MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = Vector3(.30,.74,.075)
	shield.mesh = mesh
	shield.position = Vector3(.11,-.13,.43)
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color("#BB9568")
	shield.material_override = mat
	shield.visible = false
	add_child(shield)
	view = Camera3D.new()
	view.fov = 42
	add_child(view)
	_set_camera()
	view.make_current()
	var overlay := CanvasLayer.new()
	add_child(overlay)
	var label := Label.new()
	label.text = "Real 3DGS · Houseplant  |  Marcel Padilla · CC BY 4.0"
	label.position = Vector2(28,24)
	label.add_theme_font_override("font", FONT)
	label.add_theme_font_size_override("font_size", 23)
	overlay.add_child(label)
	var back := Button.new()
	back.text = tr("BACK")
	back.position = Vector2(28,76)
	back.custom_minimum_size = Vector2(140,56)
	back.pressed.connect(_back)
	overlay.add_child(back)
	var occlusion := Button.new()
	occlusion.text = tr("OCCLUSION")
	occlusion.position = Vector2(183,76)
	occlusion.custom_minimum_size = Vector2(195,56)
	occlusion.toggle_mode = true
	occlusion.toggled.connect(func(value: bool): shield.visible = value)
	overlay.add_child(occlusion)
	for arg in OS.get_cmdline_user_args():
		if arg == "--occluder":
			occlusion.button_pressed = true
		elif arg == "--orbit":
			angle = .68
			_set_camera()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture="):
			_capture(arg.get_slice("=",1))

func _set_camera() -> void:
	view.position = Vector3(sin(angle)*2.0,.18,cos(angle)*2.0)
	view.look_at(Vector3.ZERO)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
		_back()
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		drag = event.pressed
	if event is InputEventScreenDrag or (event is InputEventMouseMotion and drag):
		angle -= event.relative.x*.007
		_set_camera()

func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_GO_BACK_REQUEST and is_inside_tree():
		_back()

func _back() -> void:
	get_tree().change_scene_to_file("res://main.tscn")

func _capture(path: String) -> void:
	for i in 40:
		await RenderingServer.frame_post_draw
	var code := get_viewport().get_texture().get_image().save_png(path)
	get_tree().quit(0 if code == OK else 1)

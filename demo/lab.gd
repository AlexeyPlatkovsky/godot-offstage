extends Node3D

const LabSet = preload("res://demo/lab_set.gd")
const DRIVE_SPEED := 2.65
const DRIVE_LIMIT := 3.83
const REST_HEADING := 0.24
const INK := Color("e5efef")
const SUBTLE := Color("91a9bf")
const ACCENT := Color("94e7e1")
const AMBER := Color("ffab67")

@export var ticks: int = 0
@export var activated: bool = false:
	set(value):
		activated = value
		if is_node_ready():
			_update_beacon()

@onready var _rover: Node3D = $Rover
@onready var _left_leg: Node3D = $Rover/LeftLeg
@onready var _right_leg: Node3D = $Rover/RightLeg
@onready var _lab_set: LabSet = $Set
@onready var _wide_camera: Camera3D = $Camera
@onready var _detail_camera: Camera3D = $DetailCamera
@onready var _animation: AnimationPlayer = $Rover/AnimationPlayer

var _accept_was_down := false
var _stride := 0.0
var _status: Label
var _status_lamp: ColorRect


func _ready() -> void:
	_wide_camera.look_at(Vector3(0, 0.77, 0.05))
	_detail_camera.look_at(Vector3(0.22, 0.91, 0.28))
	_animation.play("idle")
	_build_hud()
	_update_beacon()


func _physics_process(delta: float) -> void:
	ticks += 1
	var direction := Input.get_axis("ui_left", "ui_right")
	var old_x := _rover.position.x
	_rover.position.x = clampf(old_x + direction * DRIVE_SPEED * delta, -DRIVE_LIMIT, DRIVE_LIMIT)
	var driving := not is_equal_approx(old_x, _rover.position.x)
	_update_rover_pose(direction, driving, delta)
	var accept_down := Input.is_action_pressed("ui_accept")
	if accept_down and not _accept_was_down:
		activated = not activated
	_accept_was_down = accept_down


func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_C:
		if _wide_camera.current:
			_detail_camera.make_current()
		else:
			_wide_camera.make_current()
		get_viewport().set_input_as_handled()


func _update_rover_pose(direction: float, driving: bool, delta: float) -> void:
	var target_yaw := REST_HEADING
	var left_lift := 0.0
	var right_lift := 0.0
	var left_slide := 0.0
	if driving:
		target_yaw += direction * 0.68
		_stride = fmod(_stride + delta * 13.0, TAU)
		left_lift = maxf(sin(_stride), 0.0) * 0.091
		right_lift = maxf(-sin(_stride), 0.0) * 0.091
		left_slide = cos(_stride) * 0.132
	var blend := 1.0 - exp(-13.0 * delta)
	_rover.rotation.y = lerp_angle(_rover.rotation.y, target_yaw, blend)
	_left_leg.position.y = lerpf(_left_leg.position.y, left_lift, blend)
	_right_leg.position.y = lerpf(_right_leg.position.y, right_lift, blend)
	_left_leg.position.z = lerpf(_left_leg.position.z, left_slide, blend)
	_right_leg.position.z = lerpf(_right_leg.position.z, -left_slide, blend)


func _update_beacon() -> void:
	_lab_set.set_beacon_active(activated)
	_status.text = "ACTIVE" if activated else "STANDBY"
	_status.add_theme_color_override("font_color", AMBER if activated else ACCENT)
	_status_lamp.color = AMBER if activated else ACCENT


func _build_hud() -> void:
	var layer := CanvasLayer.new()
	layer.name = "HUD"
	add_child(layer)
	var root := Control.new()
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(root)
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

	var title := _region(root, Vector2.ZERO, Rect2(52, 40, 380, 112))
	_block(title, Rect2(0, 9, 17, 3), ACCENT)
	_label(title, "GODOT AI BRIDGE", Vector2(26, 0), 15, ACCENT)
	_label(title, "Rover Lab", Vector2(0, 26), 48, INK)
	_label(title, "Robotics calibration bay", Vector2(2, 86), 16, SUBTLE)

	var monitor := _region(root, Vector2(1, 0), Rect2(-239, 48, 187, 67))
	var status_card := Panel.new()
	status_card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	status_card.size = monitor.size
	status_card.add_theme_stylebox_override("panel", _panel_style(Color("101f31"), Color("324d61"), 8))
	monitor.add_child(status_card)
	_label(monitor, "BEACON", Vector2(16, 10), 13, SUBTLE)
	_status_lamp = _block(monitor, Rect2(17, 40, 8, 8), ACCENT)
	_status = _label(monitor, "STANDBY", Vector2(36, 28), 23, ACCENT)

	var footer := _region(root, Vector2(0, 1), Rect2(52, -61, 582, 34))
	_keycap(footer, "←   →", Rect2(0, 0, 65, 31))
	_label(footer, "Drive", Vector2(78, 4), 16, INK)
	_keycap(footer, "ENTER", Rect2(156, 0, 68, 31))
	_label(footer, "Beacon", Vector2(237, 4), 16, INK)
	_keycap(footer, "C", Rect2(334, 0, 34, 31))
	_label(footer, "Switch camera", Vector2(381, 4), 16, INK)


func _region(parent: Control, anchor: Vector2, rectangle: Rect2) -> Control:
	var region := Control.new()
	region.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(region)
	region.anchor_left = anchor.x
	region.anchor_right = anchor.x
	region.anchor_top = anchor.y
	region.anchor_bottom = anchor.y
	region.offset_left = rectangle.position.x
	region.offset_top = rectangle.position.y
	region.offset_right = rectangle.end.x
	region.offset_bottom = rectangle.end.y
	return region


func _block(parent: Control, rectangle: Rect2, color: Color) -> ColorRect:
	var block := ColorRect.new()
	block.mouse_filter = Control.MOUSE_FILTER_IGNORE
	block.color = color
	block.position = rectangle.position
	block.size = rectangle.size
	parent.add_child(block)
	return block


func _label(parent: Control, text: String, position: Vector2, font_size: int, color: Color) -> Label:
	var label := Label.new()
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.text = text
	label.position = position
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	parent.add_child(label)
	return label


func _panel_style(fill: Color, border: Color, radius: int) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = fill
	style.border_color = border
	style.set_border_width_all(1)
	style.set_corner_radius_all(radius)
	return style


func _keycap(parent: Control, text: String, rectangle: Rect2) -> void:
	var panel := Panel.new()
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.position = rectangle.position
	panel.size = rectangle.size
	panel.add_theme_stylebox_override("panel", _panel_style(Color("162a3d"), Color("39566d"), 5))
	parent.add_child(panel)
	var label := _label(panel, text, Vector2.ZERO, 14, ACCENT)
	label.size = panel.size
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER

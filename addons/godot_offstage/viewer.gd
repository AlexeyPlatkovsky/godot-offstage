extends Node3D

const MODEL_FLAG := "--offstage-model"
const MODEL_EXTENSIONS := ["glb", "gltf", "tscn", "scn"]
const FRAME_FILL := 0.82
const DEFAULT_YAW := 35.0
const DEFAULT_PITCH := 24.0

@onready var _camera: Camera3D = $Camera3D
@onready var _floor: MeshInstance3D = $Floor
@onready var _key: DirectionalLight3D = $Key

var _model_path := ""
var _load_error := ""
var _bounds := AABB()
var _has_bounds := false
var _animation_players: Array[String] = []
var _yaw := DEFAULT_YAW
var _pitch := DEFAULT_PITCH
var _distance := 1.0


func _ready() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var flag_index: int = args.find(MODEL_FLAG)
	if flag_index < 0 or flag_index + 1 >= args.size():
		_load_error = "Pass a model path after %s." % MODEL_FLAG
		return
	var path: String = args[flag_index + 1]
	if not _is_model_path(path):
		_load_error = "Expected a project-relative res:// path to a .glb, .gltf, .tscn, or .scn."
		return
	if not ResourceLoader.exists(path, "PackedScene"):
		_load_error = "Model scene is unavailable. Import it in the project first."
		return
	var scene: PackedScene = ResourceLoader.load(path, "PackedScene") as PackedScene
	if scene == null:
		_load_error = "Could not load model scene."
		return
	var model: Node = scene.instantiate()
	if not model is Node3D:
		if model != null:
			model.free()
		_load_error = "The model scene must have a Node3D root."
		return
	model.name = "Model"
	add_child(model)
	_collect_model_data(model)
	if not _has_bounds:
		_load_error = "The model scene has no visible 3D geometry with usable bounds."
		return

	_model_path = path
	var model_span: float = _model_span()
	_floor.global_position = Vector3(
		_bounds.get_center().x,
		_bounds.position.y - model_span * 0.001,
		_bounds.get_center().z
	)
	_floor.scale = Vector3(model_span * 60.0, 1.0, model_span * 60.0)
	_camera.make_current()
	get_viewport().size_changed.connect(_frame_model)
	_frame_model()


func viewer_info() -> Dictionary:
	if not _load_error.is_empty():
		return {"error": _load_error}
	if _model_path.is_empty():
		return {"error": "The viewer has not loaded a model."}
	return {
		"model_path": _model_path,
		"bounds": {
			"position": _vector_values(_bounds.position),
			"size": _vector_values(_bounds.size),
			"center": _vector_values(_bounds.get_center()),
		},
		"animation_players": _animation_players.duplicate(),
	}


func orbit(yaw: float = DEFAULT_YAW, pitch: float = DEFAULT_PITCH, distance: float = 1.0) -> Dictionary:
	var info: Dictionary = viewer_info()
	if info.has("error"):
		return info
	if not is_finite(yaw) or not is_finite(pitch) or not is_finite(distance) or distance <= 0.0:
		return {"error": "Orbit requires finite angles and a positive distance multiplier."}

	_yaw = wrapf(yaw, -180.0, 180.0)
	_pitch = clampf(pitch, -89.0, 89.0)
	_distance = distance
	_frame_model()
	info["yaw"] = _yaw
	info["pitch"] = _pitch
	info["distance"] = _distance
	info["camera_position"] = _vector_values(_camera.global_position)
	return info


func _is_model_path(path: String) -> bool:
	if not path.begins_with("res://") or path.get_extension().to_lower() not in MODEL_EXTENSIONS:
		return false
	var relative: String = path.trim_prefix("res://")
	if relative.contains("\\") or relative.contains(":"):
		return false
	for component: String in relative.split("/"):
		if component.is_empty() or component.ends_with(".") or component != component.strip_edges():
			return false
	return true


func _collect_model_data(node: Node) -> void:
	if node is AnimationPlayer:
		_animation_players.append(str(get_path_to(node)))
	var geometry: GeometryInstance3D = node as GeometryInstance3D
	if geometry != null and geometry.is_visible_in_tree():
		var local_bounds: AABB = geometry.get_aabb()
		if local_bounds.size.is_finite() and local_bounds.size != Vector3.ZERO:
			var world_bounds: AABB = geometry.global_transform * local_bounds
			if world_bounds.position.is_finite() and world_bounds.size.is_finite():
				if _has_bounds:
					_bounds = _bounds.merge(world_bounds)
				else:
					_bounds = world_bounds
					_has_bounds = true
	for child: Node in node.get_children():
		_collect_model_data(child)


func _frame_model() -> void:
	var yaw: float = deg_to_rad(_yaw)
	var pitch: float = deg_to_rad(_pitch)
	var outward := Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch))
	var camera_basis: Basis = Basis.looking_at(-outward)
	var center: Vector3 = _bounds.get_center()
	var viewport_size: Vector2 = get_viewport().get_visible_rect().size
	var slope_y: float = tan(deg_to_rad(_camera.fov) * 0.5)
	var slope_x: float = slope_y * maxf(viewport_size.x, 1.0) / maxf(viewport_size.y, 1.0)
	var model_span: float = _model_span()
	var fit_distance := 0.0
	var padded_distance := 0.0
	var max_depth := 0.0
	for index: int in range(8):
		var offset: Vector3 = _bounds.get_endpoint(index) - center
		var depth: float = offset.dot(camera_basis.z)
		var needed_x: float = absf(offset.dot(camera_basis.x)) / slope_x
		var needed_y: float = absf(offset.dot(camera_basis.y)) / slope_y
		var lateral: float = maxf(needed_x, needed_y)
		fit_distance = maxf(fit_distance, depth + lateral)
		padded_distance = maxf(padded_distance, depth + lateral / FRAME_FILL)
		max_depth = maxf(max_depth, depth)

	var framing_limit: float = maxf(fit_distance + model_span * 0.01, max_depth + model_span * 0.05)
	var camera_distance: float = maxf(framing_limit, padded_distance * _distance)
	_camera.global_transform = Transform3D(camera_basis, center + outward * camera_distance)
	_camera.near = maxf((camera_distance - max_depth) * 0.25, 0.000001)
	_camera.far = camera_distance + model_span * 80.0
	_key.directional_shadow_max_distance = camera_distance + model_span * 5.0


func _model_span() -> float:
	return maxf(_bounds.size.length(), 0.0001)


func _vector_values(value: Vector3) -> Array[float]:
	return [value.x, value.y, value.z]

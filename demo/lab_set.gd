@tool
extends Node3D

const BeveledBox = preload("res://demo/beveled_box.gd")

var _base: StandardMaterial3D
var _trim: StandardMaterial3D
var _dark: StandardMaterial3D
var _steel: StandardMaterial3D
var _silver: StandardMaterial3D
var _orange: StandardMaterial3D
var _paint: StandardMaterial3D
var _deep_teal: StandardMaterial3D
var _cyan: StandardMaterial3D
var _hot: StandardMaterial3D
var _beacon_light: OmniLight3D
var _beacon_lens: MeshInstance3D
var _beacon_halo: MeshInstance3D
var _dock_lights: Array[MeshInstance3D] = []


func _ready() -> void:
	_base = _material("23364f", 0.14)
	_trim = _material("455c75", 0.22)
	_dark = _material("132331", 0.12)
	_steel = _material("758b9d", 0.27)
	_silver = _material("a4b8be", 0.14)
	_orange = _material("dc763d", 0.08)
	_paint = _material("8da7b4")
	_deep_teal = _material("24454e")
	_cyan = _material("65e7e7", 0.0, 0.8)
	_hot = _material("ff9d4e", 0.0, 1.7)
	_build_deck()
	_build_dock()
	_build_console()
	_build_beacon()
	_build_cargo()
	_build_details()
	set_beacon_active(false)


func set_beacon_active(active: bool) -> void:
	var signal_material := _hot if active else _cyan
	_beacon_lens.material_override = signal_material
	_beacon_halo.material_override = signal_material
	_beacon_light.light_color = Color("ff8333") if active else Color("59e4ef")
	_beacon_light.light_energy = 1.7 if active else 0.24
	for light in _dock_lights:
		light.material_override = signal_material


func _build_deck() -> void:
	_box(Vector3(0, -0.93, 0), Vector3(120, 0.22, 120), _material("101c30"), 0.0)
	_box(Vector3(0, -0.406, 0), Vector3(10.54, 0.501, 6.83), _dark, 0.19)
	_box(Vector3(0, -0.243, 0), Vector3(10.67, 0.286, 6.94), _base, 0.105)
	_box(Vector3(0, -0.17, 0), Vector3(10.72, 0.06, 6.98), _trim, 0.025)
	_box(Vector3(0, -0.061, 0), Vector3(10.53, 0.214, 6.8), _base, 0.07)
	_box(Vector3(0, 0.046, 0), Vector3(10.22, 0.05, 6.48), _dark, 0.02)
	var tile_a := _material("3d5670", 0.1)
	var tile_b := _material("3a5067", 0.1)
	for row in range(3):
		for column in range(5):
			var paint := tile_a if (column + row) % 2 == 0 else tile_b
			var center := Vector3((column - 2) * 2.02, 0.061, (row - 1) * 2.134)
			_box(center, Vector3(1.997, 0.052, 2.108), paint, 0.014)
	for x in [-4.7, 4.7]:
		for z in [-2.84, 2.84]:
			_box(Vector3(x, -0.66, z), Vector3(0.87, 0.31, 0.73), _dark, 0.085)
			_box(Vector3(x, -0.703, z), Vector3(0.88, 0.041, 0.74), _trim, 0.013)
		_box(Vector3(x, -0.238, 3.475), Vector3(0.53, 0.085, 0.024), _orange, 0.009)
		_box(Vector3(x, -0.238, -3.475), Vector3(0.53, 0.085, 0.024), _orange, 0.009)
	for x in [-3.9, -3.71, -3.52, 3.52, 3.71, 3.9]:
		_box(Vector3(x, -0.42, 3.408), Vector3(0.117, 0.078, 0.016), _trim, 0.007)
	_box(Vector3(5.355, -0.238, 1.96), Vector3(0.021, 0.088, 0.57), _orange, 0.009)
	_box(Vector3(5.355, -0.238, -1.96), Vector3(0.021, 0.088, 0.57), _orange, 0.009)
	_box(Vector3(0, -0.365, 3.429), Vector3(2.37, 0.185, 0.04), _dark, 0.024)
	_label("ROVER SYSTEMS  /  TEST BAY", Vector3(0, -0.358, 3.455), 0.073, Color("a9c2cf"))
	_box(Vector3(-1.01, -0.364, 3.457), Vector3(0.071, 0.044, 0.027), _cyan, 0.008)


func _build_dock() -> void:
	var center := Vector3(0, 0.096, 0.58)
	_cylinder(center - Vector3(0, 0.007, 0), 1.39, 1.39, 0.018, _dark)
	_cylinder(center + Vector3(0, 0.001, 0), 1.31, 1.33, 0.013, _deep_teal)
	_arc(center + Vector3(0, 0.01, 0), 1.295, 0.017, 0.0, TAU, _trim)
	_arc(center + Vector3(0, 0.01, 0), 1.095, 0.024, 0.0, TAU, _paint)
	for turn in range(4):
		var angle := turn * PI / 2.0
		var lamp := _arc(center + Vector3(0, 0.012, 0), 1.17, 0.054,
			angle + 0.12, angle + 0.59, _cyan)
		_dock_lights.append(lamp)
		for offset in [-0.048, 0.048]:
			_arc(center + Vector3(0, 0.012, 0), 1.228, 0.082,
				angle + offset - 0.012, angle + offset + 0.012, _paint)
	for x in [-2.88, 2.88]:
		_mark(Vector2(x - 0.18, 0.42), Vector2(x + 0.18, 0.42), _paint)
		_mark(Vector2(x, 0.24), Vector2(x, 0.6), _paint)
		_arc(Vector3(x, 0.09, 0.42), 0.49, 0.017, 0.3, 2.86, _paint)
		_arc(Vector3(x, 0.09, 0.42), 0.49, 0.017, 3.43, 5.99, _paint)
		_mark(Vector2(x - 0.28, 1.04), Vector2(x + 0.28, 1.04), _paint, 0.017)
	for i in range(4):
		var x := 1.6 + i * 0.17
		_mark(Vector2(x, 0.42), Vector2(x + 0.075, 0.42), _paint)
		_mark(Vector2(-x, 0.42), Vector2(-x - 0.075, 0.42), _paint)
	_label("CALIBRATION", Vector3(0, 0.091, 2.32), 0.12, Color("90acb9"), -90)
	_mark(Vector2(-0.71, 2.31), Vector2(-0.52, 2.31), _paint, 0.018)
	_mark(Vector2(0.52, 2.31), Vector2(0.71, 2.31), _paint, 0.018)


func _build_console() -> void:
	var center := Vector3(-2.64, 0, -2.32)
	_box(center + Vector3(0, 0.149, 0), Vector3(3.22, 0.124, 1.14), _dark, 0.06)
	_box(center + Vector3(0, 0.218, 0), Vector3(3.08, 0.062, 1.01), _trim, 0.031)
	for x in [-1.25, 1.25]:
		_box(center + Vector3(x, 0.82, -0.1), Vector3(0.21, 1.27, 0.34), _silver, 0.06)
		_box(center + Vector3(x, 0.349, 0), Vector3(0.38, 0.20, 0.71), _base, 0.054)
		_box(center + Vector3(x, 0.371, 0.36), Vector3(0.25, 0.068, 0.045), _orange, 0.013)
	_box(center + Vector3(0, 1.113, -0.05), Vector3(3.0, 1.14, 0.41), _steel, 0.10)
	_box(center + Vector3(0, 1.132, 0.15), Vector3(2.78, 0.97, 0.11), _dark, 0.058)
	_box(center + Vector3(-0.38, 1.158, 0.215), Vector3(1.79, 0.725, 0.049),
		_material("133c49", 0.08, 0.12), 0.028)
	_label("SIGNAL MONITOR", center + Vector3(-0.76, 1.407, 0.243), 0.071, Color("a6d9d6"))
	var grid := _material("37767b", 0, 0.23)
	for index in range(3):
		var y := 0.91 + index * 0.118
		_box(center + Vector3(-0.388, y, 0.242), Vector3(1.57, 0.009, 0.005), grid, 0.0)
	for index in range(7):
		var x := -1.133 + index * 0.25
		_box(center + Vector3(x, 1.025, 0.242), Vector3(0.008, 0.24, 0.008), grid, 0.0)
	var readings := [1.02, 1.02, 1.06, 0.961, 1.211, 1.011, 1.031, 1.14, 1.056, 1.056, 1.075]
	for index in range(readings.size() - 1):
		var x := -1.17 + index * 0.152
		var a := center + Vector3(x, readings[index], 0.251)
		var b := center + Vector3(x + 0.153, readings[index + 1], 0.251)
		_panel_line(a, b, 0.015, _cyan)
	_box(center + Vector3(0.93, 1.303, 0.206), Vector3(0.52, 0.27, 0.055), _base, 0.031)
	_label("READY", center + Vector3(0.93, 1.304, 0.24), 0.086, Color("9eebd9"))
	for index in range(3):
		var x := 0.765 + index * 0.161
		_box(center + Vector3(x, 1.038, 0.231), Vector3(0.089, 0.087, 0.055), _trim, 0.022)
		_box(center + Vector3(x, 1.048, 0.262), Vector3(0.045, 0.028, 0.014),
			_cyan if index != 2 else _orange, 0.005)
	for index in range(5):
		_box(center + Vector3(0.72 + index * 0.088, 0.895, 0.212),
			Vector3(0.044, 0.023, 0.012), _steel, 0.004)
	_box(center + Vector3(0, 0.746, 0.33), Vector3(2.67, 0.088, 0.36), _base, 0.036)
	_box(center + Vector3(-0.65, 0.797, 0.389), Vector3(0.91, 0.052, 0.2), _dark, 0.028)
	for index in range(9):
		_box(center + Vector3(-1.014 + index * 0.089, 0.827, 0.395),
			Vector3(0.057, 0.024, 0.102), _steel, 0.008)
	_box(center + Vector3(0.86, 0.812, 0.39), Vector3(0.3, 0.075, 0.17), _orange, 0.04)
	_screw(center + Vector3(-1.33, 1.576, 0.174))
	_screw(center + Vector3(1.33, 1.576, 0.174))


func _build_beacon() -> void:
	var center := Vector3(3.49, 0, -1.94)
	_box(center + Vector3(0, 0.161, 0), Vector3(1.77, 0.18, 1.36), _dark, 0.078)
	_box(center + Vector3(0, 0.249, 0), Vector3(1.63, 0.12, 1.25), _trim, 0.048)
	_box(center + Vector3(0, 0.492, -0.038), Vector3(1.25, 0.445, 1.016), _base, 0.112)
	_box(center + Vector3(0, 0.725, -0.042), Vector3(1.24, 0.066, 1.03), _silver, 0.026)
	_box(center + Vector3(0, 0.497, 0.452), Vector3(0.984, 0.29, 0.065), _dark, 0.033)
	_label("BEACON", center + Vector3(-0.1, 0.497, 0.487), 0.122, Color("d2e5e4"))
	_box(center + Vector3(0.332, 0.496, 0.491), Vector3(0.074, 0.074, 0.021), _orange, 0.018)
	_cylinder(center + Vector3(0, 0.798, -0.042), 0.459, 0.502, 0.132, _dark)
	_cylinder(center + Vector3(0, 0.89, -0.042), 0.406, 0.432, 0.081, _orange)
	_cylinder(center + Vector3(0, 1.02, -0.042), 0.353, 0.36, 0.22, _dark)
	_beacon_halo = _cylinder(center + Vector3(0, 1.006, -0.042), 0.367, 0.368, 0.074, _cyan)
	_cylinder(center + Vector3(0, 1.172, -0.042), 0.37, 0.403, 0.158, _steel)
	_beacon_lens = _cylinder(center + Vector3(0, 1.365, -0.042), 0.262, 0.292, 0.26, _cyan)
	_cylinder(center + Vector3(0, 1.509, -0.042), 0.242, 0.267, 0.075, _dark)
	_cylinder(center + Vector3(0, 1.564, -0.042), 0.181, 0.207, 0.047, _orange)
	for index in range(6):
		var theta := TAU * index / 6.0
		var corner := center + Vector3(cos(theta) * 0.288, 1.37, sin(theta) * 0.288 - 0.042)
		var rib := _box(corner, Vector3(0.056, 0.31, 0.068), _steel, 0.017)
		rib.rotation.y = -theta
	_beacon_light = OmniLight3D.new()
	_beacon_light.position = center + Vector3(0, 1.44, 0.269)
	_beacon_light.omni_range = 2.15
	add_child(_beacon_light)
	for x in [-0.76, 0.76]:
		var bolt_pos := center + Vector3(x, 0.303, 0.468)
		_cylinder(bolt_pos, 0.052, 0.052, 0.04, _steel)
	for index in range(6):
		var x := 2.65 + 0.268 * index
		_mark(Vector2(x, -1.11), Vector2(x + 0.181, -0.94), _orange, 0.068)


func _build_cargo() -> void:
	_case(Vector3(-3.91, 0.086, 2.06), 1.22, 0.43, 0.86, _orange, -0.13)
	_case(Vector3(-4.01, 0.516, 2.1), 0.87, 0.385, 0.63, _steel, -0.13)
	_case(Vector3(-2.95, 0.086, 2.35), 0.62, 0.298, 0.57, _trim, 0.13)
	_case(Vector3(3.9, 0.086, 2.15), 1.12, 0.38, 0.68, _silver, 0.0)
	_box(Vector3(3.81, 0.509, 2.12), Vector3(0.639, 0.128, 0.40), _dark, 0.05)
	_box(Vector3(3.81, 0.585, 2.12), Vector3(0.523, 0.057, 0.314), _trim, 0.018)
	for index in range(3):
		_box(Vector3(3.65 + index * 0.113, 0.618, 2.13),
			Vector3(0.056, 0.025, 0.117), _orange, 0.007)


func _case(origin: Vector3, width: float, height: float, depth: float,
		material: StandardMaterial3D, yaw: float) -> void:
	var cluster := Node3D.new()
	cluster.position = origin
	cluster.rotation.y = yaw
	add_child(cluster)
	_box(Vector3(0, height * 0.44, 0), Vector3(width, height * 0.88, depth), material,
		0.065, cluster)
	_box(Vector3(0, height * 0.867, 0), Vector3(width * 1.04, height * 0.266, depth * 1.038),
		_dark, 0.038, cluster)
	_box(Vector3(0, height * 0.945, 0), Vector3(width * 0.91, height * 0.13, depth * 0.91),
		material, 0.025, cluster)
	_box(Vector3(0, height * 0.476, depth * 0.497), Vector3(width * 0.5, height * 0.227, 0.031),
		_dark, 0.015, cluster)
	for side in [-1.0, 1.0]:
		_box(Vector3(side * width * 0.333, height * 0.662, depth * 0.522),
			Vector3(width * 0.09, height * 0.31, 0.045), _silver, 0.014, cluster)


func _build_details() -> void:
	for x in [-4.82, 4.82]:
		var sign_x := signf(x)
		for z in [-2.85, 2.84]:
			var sign_z := signf(z)
			var corner := Vector2(x, z)
			_mark(corner, corner + Vector2(-sign_x * 0.48, 0), _paint, 0.033)
			_mark(corner, corner + Vector2(0, -sign_z * 0.38), _paint, 0.033)
			_cylinder(Vector3(x + sign_x * 0.137, 0.086, z + sign_z * 0.135),
				0.046, 0.046, 0.019, _silver)
		for z in [-0.83, 1.10]:
			_box(Vector3(x, 0.122, z), Vector3(0.24, 0.077, 0.492), _dark, 0.037)
			_box(Vector3(x, 0.164, z), Vector3(0.088, 0.025, 0.317), _cyan, 0.012)
	_box(Vector3(0.25, 0.124, -2.754), Vector3(2.71, 0.139, 0.201), _dark, 0.045)
	_box(Vector3(0.25, 0.201, -2.754), Vector3(2.66, 0.035, 0.122), _trim, 0.014)
	for x in [-0.84, -0.31, 0.25, 0.81, 1.34]:
		_box(Vector3(x, 0.195, -2.754), Vector3(0.09, 0.054, 0.218), _steel, 0.018)
	_box(Vector3(1.68, 0.192, -2.711), Vector3(0.45, 0.212, 0.46), _dark, 0.048)
	_box(Vector3(1.68, 0.309, -2.711), Vector3(0.32, 0.045, 0.34), _orange, 0.025)
	_box(Vector3(2.14, 0.129, -2.604), Vector3(0.53, 0.099, 0.212), _trim, 0.025)
	_label("01", Vector3(4.31, 0.09, -0.325), 0.27, Color("92afbe"), -90)


func _material(hex_color: String, metallic := 0.0, glow := 0.0) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(hex_color)
	material.metallic = metallic
	material.roughness = 0.58
	if glow > 0.0:
		material.emission_enabled = true
		material.emission = Color(hex_color)
		material.emission_energy_multiplier = glow
	return material


func _place(mesh: Mesh, position: Vector3, material: Material,
		parent: Node3D = null) -> MeshInstance3D:
	var instance := MeshInstance3D.new()
	instance.mesh = mesh
	instance.material_override = material
	instance.position = position
	var container := parent if parent != null else self
	container.add_child(instance)
	return instance


func _box(position: Vector3, size: Vector3, material: Material, radius := 0.045,
		parent: Node3D = null) -> MeshInstance3D:
	if radius <= 0.0:
		var cube := BoxMesh.new()
		cube.size = size
		return _place(cube, position, material, parent)
	var mesh := BeveledBox.new()
	mesh.size = size
	mesh.bevel = radius
	return _place(mesh, position, material, parent)


func _cylinder(position: Vector3, radius_top: float, radius_bottom: float,
		height: float, material: Material) -> MeshInstance3D:
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius_top
	mesh.bottom_radius = radius_bottom
	mesh.height = height
	mesh.radial_segments = 48
	mesh.rings = 0
	return _place(mesh, position, material)


func _screw(position: Vector3) -> void:
	var bolt := _cylinder(position, 0.029, 0.029, 0.027, _dark)
	bolt.rotation.x = PI / 2.0
	_box(position + Vector3(0, 0, 0.019), Vector3(0.034, 0.007, 0.008), _steel, 0.0)


func _mark(a: Vector2, b: Vector2, material: Material, width := 0.025) -> void:
	var center := (a + b) * 0.5
	var piece := _box(Vector3(center.x, 0.091, center.y),
		Vector3(a.distance_to(b), 0.006, width), material, 0.0)
	piece.rotation.y = -(b - a).angle()
	piece.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _panel_line(a: Vector3, b: Vector3, width: float, material: Material) -> void:
	var piece := _box((a + b) * 0.5, Vector3(a.distance_to(b) + 0.009, width, 0.008),
		material, 0.004)
	piece.rotation.z = atan2(b.y - a.y, b.x - a.x)
	piece.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _arc(center: Vector3, radius: float, width: float, start: float, end: float,
		material: Material) -> MeshInstance3D:
	var steps := maxi(2, ceili((end - start) / TAU * 96.0))
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	for index in range(steps + 1):
		var angle := lerpf(start, end, float(index) / float(steps))
		var outward := Vector3(cos(angle), 0.0, sin(angle))
		vertices.append(outward * (radius - width * 0.5))
		vertices.append(outward * (radius + width * 0.5))
		normals.append(Vector3.UP)
		normals.append(Vector3.UP)
	for index in range(steps):
		var a := index * 2
		indices.append_array(PackedInt32Array([a, a + 1, a + 2, a + 1, a + 3, a + 2]))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var instance := _place(mesh, center, material)
	instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return instance


func _label(text: String, position: Vector3, height: float, color: Color, tilt := 0.0) -> void:
	var label := Label3D.new()
	label.text = text
	label.font_size = 42
	label.pixel_size = height / 42.0
	label.modulate = color
	label.outline_size = 0
	label.position = position
	label.rotation_degrees.x = tilt
	add_child(label)

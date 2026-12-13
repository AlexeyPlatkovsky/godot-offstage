@tool
extends PrimitiveMesh

@export var size := Vector3.ONE:
	set(value):
		size = value
		request_update()
@export var bevel := 0.08:
	set(value):
		bevel = value
		request_update()


func _create_mesh_array() -> Array:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	var half_size := size * 0.5
	var radius := clampf(bevel, 0.0001, half_size[half_size.min_axis_index()] * 0.99)
	var core := half_size - Vector3.ONE * radius
	var directions: Array[Vector3] = [Vector3.RIGHT, Vector3.LEFT, Vector3.UP,
		Vector3.DOWN, Vector3.BACK, Vector3.FORWARD]
	for direction in directions:
		var u := Vector3.RIGHT if absf(direction.x) < 0.5 else Vector3.BACK
		var v := direction.cross(u)
		var start := vertices.size()
		var width_steps := _edge_steps(half_size.dot(u.abs()), radius)
		var height_steps := _edge_steps(half_size.dot(v.abs()), radius)
		for y in height_steps:
			for x in width_steps:
				var point := direction * half_size.dot(direction.abs()) + u * x + v * y
				var center := point.clamp(-core, core)
				var normal := (point - center).normalized()
				vertices.append(center + normal * radius)
				normals.append(normal)
		var stride := width_steps.size()
		for y in range(height_steps.size() - 1):
			for x in range(stride - 1):
				var a := start + y * stride + x
				var b := a + 1
				var c := a + stride
				var d := c + 1
				indices.append_array(PackedInt32Array([a, c, b, b, c, d]))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = indices
	return arrays


func _edge_steps(extent: float, radius: float) -> PackedFloat32Array:
	var core := extent - radius
	return PackedFloat32Array([-extent, -core - radius * 0.5, -core,
		core, core + radius * 0.5, extent])

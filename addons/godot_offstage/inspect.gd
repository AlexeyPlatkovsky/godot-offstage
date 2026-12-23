extends RefCounted

const LIMIT := 256


static func resolve(root: Node, path: String) -> Node:
	if path == "." or path.is_empty():
		return root
	if path.begins_with("/") or ":" in path or "%" in path or ".." in path.split("/"):
		return null
	var node := root.get_node_or_null(NodePath(path))
	if node != null and (node == root or root.is_ancestor_of(node)):
		return node
	return null


static func snapshot(root: Node, node: Node, depth: int) -> Dictionary:
	var rows: Array = []
	var queue: Array = [[node, 0]]
	var more := false
	while not queue.is_empty():
		var entry: Array = queue.pop_front()
		var current: Node = entry[0]
		var level: int = entry[1]
		var row := {"path": str(root.get_path_to(current)), "type": current.get_class(),
				"name": str(current.name), "children": current.get_child_count()}
		if current is AnimationPlayer:
			row["clips"] = current.get_animation_list()
		if current is Camera3D or current is Camera2D:
			row["active"] = current.is_current()
		rows.append(row)
		if level < depth:
			for i in current.get_child_count():
				if rows.size() + queue.size() >= LIMIT:
					more = true
					break
				queue.append([current.get_child(i), level + 1])
	return {"nodes": rows, "truncated": more}


static func properties(node: Node, names: Array) -> Dictionary:
	if names.is_empty() or names.size() > 32:
		return {"error": "Request 1 to 32 property names"}
	var allowed := {}
	for info in node.get_property_list():
		if info.usage & (PROPERTY_USAGE_CATEGORY | PROPERTY_USAGE_GROUP | PROPERTY_USAGE_SUBGROUP):
			continue
		if info.type in [TYPE_BOOL, TYPE_INT, TYPE_FLOAT, TYPE_STRING, TYPE_STRING_NAME,
				TYPE_VECTOR2, TYPE_VECTOR3, TYPE_VECTOR4, TYPE_VECTOR2I, TYPE_VECTOR3I,
				TYPE_RECT2, TYPE_COLOR, TYPE_NODE_PATH, TYPE_QUATERNION]:
			allowed[info.name] = true
	var out := {}
	for key in names:
		if not allowed.has(key):
			return {"error": "Unknown or unsupported scalar/vector property: " + str(key)}
		var value: Variant = node.get(key)
		match typeof(value):
			TYPE_VECTOR2, TYPE_VECTOR2I:
				value = [value.x, value.y]
			TYPE_VECTOR3, TYPE_VECTOR3I:
				value = [value.x, value.y, value.z]
			TYPE_VECTOR4, TYPE_QUATERNION:
				value = [value.x, value.y, value.z, value.w]
			TYPE_COLOR:
				value = [value.r, value.g, value.b, value.a]
			TYPE_RECT2:
				value = [value.position.x, value.position.y, value.size.x, value.size.y]
			TYPE_STRING, TYPE_STRING_NAME, TYPE_NODE_PATH:
				value = str(value).left(4096)
		out[key] = value
	return {"properties": out}


static func seek(node: Node, clip: String, seconds: float) -> Dictionary:
	if not node is AnimationPlayer or not node.has_animation(clip):
		return {"error": "Select an AnimationPlayer and a valid clip from scene_tree"}
	var player := node as AnimationPlayer
	var length := player.get_animation(clip).length
	if seconds < 0 or seconds > length:
		return {"error": "Seconds must be between 0 and " + str(length)}
	player.play(clip)
	player.seek(seconds, true, true)
	player.pause()
	return {"clip": clip, "seconds": seconds, "length": length}


static func camera(node: Node) -> Dictionary:
	if node is Camera3D or node is Camera2D:
		if node is Camera2D and not node.enabled:
			return {"error": "Camera2D is disabled"}
		node.make_current()
		return {"current": node.is_current()}
	return {"error": "Expected Camera2D or Camera3D"}

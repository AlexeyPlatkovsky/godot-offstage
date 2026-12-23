extends Node
## Local, one-command-at-a-time transport for a process launched by the Offstage server.

const Inspect := preload("res://addons/godot_offstage/inspect.gd")
const VIEWER := "res://addons/godot_offstage/viewer.tscn"
const PROTOCOL := 1
var _dir := ""
var _serial := 0
var _busy := false
var _ready_sent := false
var _headless := false


func _ready() -> void:
	# Godot auto-enables callbacks after _enter_tree. Disable them here on every ordinary run.
	set_process(false)
	if Engine.is_editor_hint() or not OS.has_feature("editor"):
		return
	var args := OS.get_cmdline_user_args()
	var index := args.find("--offstage-session")
	if index < 0 or index + 1 >= args.size():
		return
	_dir = args[index + 1].replace("\\", "/")
	if not _dir.is_absolute_path() or not FileAccess.file_exists(_dir.path_join("launch.json")):
		return
	process_mode = Node.PROCESS_MODE_ALWAYS
	_headless = DisplayServer.get_name() == "headless"
	get_tree().paused = args.has("--offstage-paused")
	set_process(true)


func _process(_delta: float) -> void:
	if _busy:
		return
	if not _ready_sent:
		if get_tree().current_scene == null:
			return
		_ready_sent = true
		_publish("ready.json", _status())
		return
	var path := _dir.path_join("request.json")
	if not FileAccess.file_exists(path):
		if _headless and get_tree().paused:
			OS.delay_msec(3)
		return
	# Windows can briefly refuse access to a file that was just renamed. Try again on the next frame.
	var stream := FileAccess.open(path, FileAccess.READ)
	if stream == null:
		return
	var text := stream.get_as_text()
	stream.close()
	if DirAccess.remove_absolute(path) != OK:
		return
	_busy = true
	var request: Variant = JSON.parse_string(text)
	if request is Dictionary and int(request.get("id", 0)) == _serial + 1:
		_serial += 1
		var result: Dictionary = await _dispatch(request.op, request.args)
		_publish("reply.json", {"id": _serial, "result": result})
	else:
		_publish("reply.json", {"id": -1, "result": {"error": "Invalid request"}})
	_busy = false


func _publish(file: String, data: Dictionary) -> void:
	var temp := _dir.path_join(file + ".tmp")
	var stream := FileAccess.open(temp, FileAccess.WRITE)
	if stream == null:
		get_tree().quit(2)
		return
	stream.store_string(JSON.stringify(data))
	stream.close()
	if DirAccess.rename_absolute(temp, _dir.path_join(file)) != OK:
		get_tree().quit(2)


func _status() -> Dictionary:
	var scene := get_tree().current_scene
	var result := {"protocol": PROTOCOL, "engine": Engine.get_version_info().string,
			"scene": scene.scene_file_path if scene else "", "headless": _headless,
			"paused": get_tree().paused, "time_scale": Engine.time_scale,
			"physics_hz": Engine.physics_ticks_per_second, "fps": Engine.get_frames_per_second(),
			"user_dir": OS.get_user_data_dir(), "nodes": get_tree().get_node_count(), "static_bytes": OS.get_static_memory_usage()}
	if scene != null and scene.scene_file_path == VIEWER:
		result["viewer"] = scene.viewer_info()
	return result


func _dispatch(op: String, args: Dictionary) -> Dictionary:
	var tree := get_tree()
	var root := tree.current_scene
	match op:
		"quit":
			tree.quit()
			return {"stopping": true}
		"status":
			return _status()
		"pause":
			tree.paused = args.paused
			return _status()
		"speed":
			Engine.time_scale = clampf(args.scale, 0.05, 8.0)
			return _status()
		"actions":
			return {"actions": InputMap.get_actions()}
		"step":
			return await _step(args)
		"capture":
			return await _capture()
	if root == null:
		return {"error": "No current scene"}
	if op == "orbit" and root.scene_file_path == VIEWER:
		return root.orbit(args.yaw, args.pitch, args.distance)
	var node := Inspect.resolve(root, args.get("path", "."))
	if node == null:
		return {"error": "Node not found. Use a path relative to the current scene"}
	match op:
		"tree":
			return Inspect.snapshot(root, node, clampi(args.depth, 0, 12))
		"read":
			return Inspect.properties(node, args.names)
		"camera":
			return Inspect.camera(node)
		"seek":
			return Inspect.seek(node, args.clip, args.seconds)
	return {"error": "Unsupported command for this scene: " + op}


func _step(args: Dictionary) -> Dictionary:
	if not get_tree().paused:
		return {"error": "Pause before stepping"}
	var ticks := int(args.ticks)
	if ticks < 1 or ticks > 600 or args.actions.size() > 16:
		return {"error": "Expected 1-600 ticks and up to 16 input actions"}
	for action in args.actions:
		if not InputMap.has_action(action) or Input.is_action_pressed(action):
			return {"error": "Unknown or already held action: " + str(action)}
	for action in args.actions:
		Input.action_press(action)
	var tree := get_tree()
	tree.paused = false
	# At the next tick boundary the physics server has integrated the preceding tick.
	# Pausing inside _physics_process would discard the last rigid body update.
	var interrupted := false
	for i in ticks + 1:
		await tree.physics_frame
		if tree.paused:
			interrupted = true
			break
	tree.paused = true
	for action in args.actions:
		Input.action_release(action)
	if interrupted:
		return {"error": "The game paused itself during the step. Inspect the current state."}
	return {"ticks": ticks, "paused": true}


func _capture() -> Dictionary:
	if _headless:
		return {"error": "Screenshots require private or windowed mode"}
	await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	if image == null or image.is_empty():
		return {"error": "The viewport did not produce an image"}
	var file := "frame_%d.png" % _serial
	if image.save_png(_dir.path_join(file)) != OK:
		return {"error": "Could not save frame"}
	return {"file": file, "width": image.get_width(), "height": image.get_height()}

@tool
extends EditorPlugin

const AUTOLOAD := "GodotAIBridge"
const RUNTIME := "res://addons/godot_ai_bridge/runtime.gd"


func _enable_plugin() -> void:
	var existing: String = ProjectSettings.get_setting("autoload/" + AUTOLOAD, "")
	if existing.is_empty():
		add_autoload_singleton(AUTOLOAD, RUNTIME)
	elif existing.trim_prefix("*") != RUNTIME:
		push_error("Godot AI Bridge: another autoload already uses " + AUTOLOAD)


func _disable_plugin() -> void:
	var existing: String = ProjectSettings.get_setting("autoload/" + AUTOLOAD, "")
	if existing.trim_prefix("*") == RUNTIME:
		remove_autoload_singleton(AUTOLOAD)

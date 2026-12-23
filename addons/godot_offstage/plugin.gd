@tool
extends EditorPlugin

const AUTOLOAD := "GodotOffstage"
const RUNTIME := "res://addons/godot_offstage/runtime.gd"


func _enable_plugin() -> void:
	var existing: String = ProjectSettings.get_setting("autoload/" + AUTOLOAD, "")
	if existing.is_empty():
		add_autoload_singleton(AUTOLOAD, RUNTIME)
	elif existing.trim_prefix("*") != RUNTIME:
		push_error("Godot Offstage: another autoload already uses " + AUTOLOAD)


func _disable_plugin() -> void:
	var existing: String = ProjectSettings.get_setting("autoload/" + AUTOLOAD, "")
	if existing.trim_prefix("*") == RUNTIME:
		remove_autoload_singleton(AUTOLOAD)

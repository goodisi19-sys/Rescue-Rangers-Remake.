@tool
extends EditorPlugin

class ClassicExport extends EditorExportPlugin:
	func _get_name() -> String:
		return "ClassicAndroid"
	func _supports_platform(platform: EditorExportPlatform) -> bool:
		return platform is EditorExportPlatformAndroid
	func _get_android_libraries(_platform: EditorExportPlatform, _debug: bool) -> PackedStringArray:
		if FileAccess.file_exists("res://addons/classic_android/classic.aar"):
			return PackedStringArray(["res://addons/classic_android/classic.aar"])
		return PackedStringArray()

var exporter: ClassicExport

func _enter_tree() -> void:
	exporter = ClassicExport.new()
	add_export_plugin(exporter)

func _exit_tree() -> void:
	if exporter != null:
		remove_export_plugin(exporter)
		exporter = null

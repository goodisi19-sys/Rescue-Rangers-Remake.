extends SceneTree
# Render the actual runtime scene, not a mockup. Requires a graphical renderer.
var g: Node2D
var output: String
var failed = false

func _initialize() -> void:
	call_deferred("run")

func capture(label: String) -> void:
	g.queue_redraw()
	await process_frame
	await RenderingServer.frame_post_draw
	var image = root.get_texture().get_image()
	if image == null or image.is_empty() or image.get_width() < 900 or image.get_height() < 500:
		push_error("Missing runtime image: " + label)
		failed = true
		return
	var colors = {}
	for y in range(10,image.get_height(),20):
		for x in range(10,image.get_width(),20):
			colors[image.get_pixel(x,y).to_rgba32()] = true
	if colors.size() < 80:
		push_error("Rendered frame blank or unexpectedly flat: " + label)
		failed = true
		return
	var err = image.save_png(output.path_join(label+".png"))
	if err != OK:
		push_error("PNG save failed: " + label)
		failed = true
	else:
		print("RENDERED ",label," ",image.get_size()," sampled colors=",colors.size())

func run() -> void:
	output = ProjectSettings.globalize_path("res://build/visual")
	DirAccess.make_dir_recursive_absolute(output)
	root.size = Vector2i(960,540)
	g = load("res://restaurant.tscn").instantiate()
	root.add_child(g)
	g.set_physics_process(false)
	for i in range(8):
		g._physics_process(1.0/60)
	await capture("01-chip-start")
	g.dale = true
	await capture("02-dale-start")
	g.fingers[0] = g.buttons[1]
	g.fingers[1] = g.buttons[2]
	for i in range(12):
		g._physics_process(1.0/60)
	await capture("03-dale-jump")
	g.fingers.clear()
	g.editing = true
	g.selected_control = 4
	await capture("04-touch-editor")
	g.free()
	if not failed:
		print("VISUAL CAPTURE PASSED")
	quit(1 if failed else 0)

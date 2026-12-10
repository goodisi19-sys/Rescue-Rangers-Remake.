extends SceneTree
# Render the actual runtime scene, not a mockup. Requires a graphical renderer.
var g: Node2D
var output: String
var failed = false
var frames: Dictionary = {}

func expect(ok: bool, label: String) -> void:
	if not ok:
		failed = true
		push_error(label)
	else:
		print("PASS: ",label)

# Compare only the expected changed region, not global HUD/background variation.
func compare_region(a: String, b: String, region: Rect2i, minimum: int) -> void:
	if not frames.has(a) or not frames.has(b):
		expect(false,"missing capture for "+a+" / "+b)
		return
	var before: Image = frames[a]
	var after: Image = frames[b]
	if before.get_size() != after.get_size():
		expect(false,"capture dimensions changed")
		return
	var scale = Vector2(before.get_size()) / Vector2(960,540)
	var start = Vector2i(Vector2(region.position)*scale)
	var end = Vector2i(Vector2(region.end)*scale)
	var changed = 0
	for y in range(start.y,mini(end.y,before.get_height()),2):
		for x in range(start.x,mini(end.x,before.get_width()),2):
			var c = before.get_pixel(x,y)
			var d = after.get_pixel(x,y)
			if absf(c.r-d.r)+absf(c.g-d.g)+absf(c.b-d.b)>0.12:
				changed += 1
	expect(changed >= minimum,"%s / %s region differs: %d samples (minimum %d)" % [a,b,changed,minimum])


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
	frames[label] = image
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
	g.layout_file_override = "user://visual_test_%s_%s.cfg" % [OS.get_process_id(), Time.get_ticks_usec()]
	root.add_child(g)
	g.set_physics_process(false)
	for i in range(8):
		g._physics_process(1.0/60)
	expect(not g.dale and g.grounded,"Chip grounded at start")
	var start_pos: Vector2 = g.pos
	await capture("01-chip-start")
	g.dale = true
	expect(g.dale and g.grounded and g.pos == start_pos,"Dale at identical spawn position")
	await capture("02-dale-start")
	compare_region("01-chip-start","02-dale-start",Rect2i(15,350,83,85),25)
	g.fingers[0] = g.buttons[1]
	g.fingers[1] = g.buttons[2]
	for i in range(12):
		g._physics_process(1.0/60)
	expect(g.dale and not g.grounded and g.pos.y < start_pos.y-20 and g.pos.x > start_pos.x,"Dale airborne after actual input")
	await capture("03-dale-jump")
	compare_region("02-dale-start","03-dale-jump",Rect2i(0,230,200,208),100)
	g.fingers.clear()
	g.editing = true
	g.selected_control = 4
	expect(g.editing and g.selected_control == 4,"UP selected in editor")
	await capture("04-touch-editor")
	compare_region("03-dale-jump","04-touch-editor",Rect2i(270,63,420,65),150)
	compare_region("03-dale-jump","04-touch-editor",Rect2i(705,385,70,70),20)
	g.free()
	if not failed:
		print("VISUAL CAPTURE PASSED")
	quit(1 if failed else 0)

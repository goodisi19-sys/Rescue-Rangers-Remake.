extends SceneTree
var failures = 0
func _initialize() -> void:
	call_deferred("run")
func check(ok: bool, label: String) -> void:
	if ok:
		print("PASS: ",label)
	else:
		failures += 1
		push_error(label)
func drive(g, ticks: int, right: bool, jump: bool) -> void:
	g.fingers.clear()
	if right:
		g.fingers[0] = g.buttons[1]
	if jump:
		g.fingers[1] = g.buttons[2]
	for i in range(ticks):
		g._physics_process(1.0/60)
func run() -> void:
	var g = load("res://restaurant.tscn").instantiate()
	var test_path = "user://test_restaurant_%s_%s.cfg" % [OS.get_process_id(), Time.get_ticks_usec()]
	g.layout_file_override = test_path
	root.add_child(g)
	g.set_physics_process(false)
	check(g.solids.size()==7 and g.crates.size()==8, "restaurant geometry and crates")
	for t in range(10):
		g._physics_process(1.0/60)
	check(g.grounded and g.pos.y==432,"restaurant spawn")
	var e = InputEventScreenTouch.new()
	e.position = Vector2(740,32)
	e.pressed = true
	g._input(e)
	check(g.dale,"Dale selection")
	g._input(e)
	check(not g.dale,"Chip selection")
	check(g.HERO.get_size()==Vector2(720,288),"HD atlas contains ten 144px cells")
	check(g.ROOM.get_size()==Vector2(1062,540),"HD room resource")
	g.enemies.clear()
	drive(g,38,true,true)
	drive(g,12,false,false)
	check(g.grounded and g.pos.y == 360,"jump from chair to table")
	drive(g,30,true,true)
	drive(g,12,false,false)
	check(g.grounded and g.pos.y == 253,"jump from table to sandwich")
	drive(g,38,true,true)
	drive(g,12,false,false)
	check(g.grounded and g.pos.y == 180,"jump from sandwich to shelf")
	drive(g,145,true,false)
	check(g.won,"restaurant observed section traversable from spawn to trial exit")
	check(is_equal_approx(g.cam,g.ROOM_WIDTH-g.W),"camera reaches right edge without revealing void")
	check(g.pos.x<=g.ROOM_WIDTH-18,"hero remains in observed map bounds")
	g.reset_level()
	check(is_zero_approx(g.cam),"camera resets at spawn")
	g.enemies.clear()
	g.carrying = true
	g.aim_up = true
	g.use_crate()
	check(not g.carrying and g.crates[-1]["v"].y < -700 and g.crates[-1]["v"].x == 0,"vertical crate throw")
	g.carrying = true
	g.cover = true
	g.hp = 3
	g.hurt(false)
	check(g.hp == 3,"crate cover blocks contact damage")
	g.cover = false
	g.hurt(false)
	check(g.hp == 2,"normal damage without cover")
	var touch = InputEventScreenTouch.new()
	touch.index = 9
	touch.pressed = true
	touch.position = g.up_control
	g._input(touch)
	check(g.directional(0),"up touch held")
	touch.pressed = false
	g._input(touch)
	check(not g.directional(0),"up touch released")
	g.reset_controls()
	g.editing = true
	var edit = InputEventScreenTouch.new()
	edit.index = 11
	edit.pressed = true
	edit.position = g.up_control
	g._input(edit)
	check(g.selected_control == 4,"select UP control in editor")
	var drag = InputEventScreenDrag.new()
	drag.index = 11
	drag.position = Vector2(640,380)
	g._input(drag)
	edit.pressed = false
	g._input(edit)
	check(g.up_control == Vector2(640,380),"move UP control independently")
	edit.index = 12
	edit.pressed = true
	edit.position = Vector2(380,95)
	g._input(edit)
	check(g.sizes[4] == 31.0 and g.sizes[0] == 37.0,"independent button size")
	edit.position = Vector2(460,95)
	g._input(edit)
	check(g.alphas[4] > 0.58 and is_equal_approx(g.alphas[0],0.65),"independent button opacity")
	g.save_layout()
	var saved_alpha = g.alphas[4]
	g.up_control = Vector2.ZERO
	g.sizes[4] = 22
	g.alphas[4] = 0.25
	g.load_layout()
	check(g.up_control == Vector2(640,380) and g.sizes[4] == 31.0 and is_equal_approx(g.alphas[4],saved_alpha),"restore directional layout and opacity from disk")
	g.reset_controls()
	check(g.up_control == g.DEFAULT_CENTERS[4] and g.sizes[4] == 27.0,"restore default controls")
	g.free()
	if FileAccess.file_exists(test_path):
		check(DirAccess.remove_absolute(ProjectSettings.globalize_path(test_path)) == OK,"remove isolated test settings")
	if failures==0:
		print("RESTAURANT TESTS PASSED")
		quit(0)
	else:
		quit(1)

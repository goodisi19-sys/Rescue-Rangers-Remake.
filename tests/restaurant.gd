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
	root.add_child(g)
	g.set_physics_process(false)
	check(g.solids.size()==5 and g.crates.size()==4, "restaurant geometry and crates")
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
	check(g.ROOM.get_size()==Vector2(960,540),"HD room resource")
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
	drive(g,115,true,false)
	check(g.won,"restaurant trial traversable from spawn to exit")
	g.free()
	if failures==0:
		print("RESTAURANT TESTS PASSED")
		quit(0)
	else:
		quit(1)

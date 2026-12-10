extends SceneTree

var failures = 0

func _initialize() -> void:
	call_deferred("run")

func check(ok: bool, label: String) -> void:
	if ok:
		print("PASS: ", label)
	else:
		failures += 1
		push_error("FAIL: " + label)

func run() -> void:
	var g = load("res://game.gd").new()
	root.add_child(g)
	g.set_physics_process(false)
	g.set_process_input(false)
	for i in range(60):
		g._physics_process(1.0/60)
	check(g.grounded and absf(g.pos.y-450)<0.1, "spawn lands safely")
	g.enemies.clear()
	for edge in [580,1185,1780]:
		g.pos = Vector2(edge-55,450)
		g.vel = Vector2(280,0)
		g.grounded = true
		g.prev_jump = false
		g.coyote = 0
		g.buffer = 0
		g.fingers = {0:g.buttons[1],1:g.buttons[2]}
		for tick in range(44):
			g._physics_process(1.0/60)
		check(g.pos.x > edge+85 and g.pos.y <= 450.1 and g.hp == 3, "jump crosses gap at "+str(edge))
		g.fingers.clear()
	g.reset_level()
	g.pos = Vector2(180,450)
	g.use_crate()
	check(g.carrying and g.crates.size()==3, "pick up crate")
	g.use_crate()
	check(not g.carrying and g.crates.size()==4 and g.crates[-1]["thrown"], "throw crate")
	g.enemies.clear()
	g.enemies.append({"p":Vector2(290,430),"home":290.0,"dir":-1})
	for i in range(20):
		g.update_objects(1.0/60)
	check(g.enemies.is_empty() and g.score>=100, "projectile defeats enemy")
	g.checkpoint = Vector2(1310,450)
	g.hp = 3
	g.hurt(true)
	check(g.pos == g.checkpoint and g.hp==2, "fall respawns at checkpoint")
	g.hurt(false)
	check(g.hp==2, "damage immunity")
	g.reset_level()
	g.enemies.clear()
	g.pos = Vector2(2401,450)
	g._physics_process(1.0/60)
	check(g.won, "finish triggers stage clear")
	g.fingers = {0:g.buttons[0],1:g.buttons[2]}
	check(g.pressed(0) and g.pressed(2) and not g.pressed(1), "multi-touch independent buttons")
	g._notification(NOTIFICATION_APPLICATION_PAUSED)
	check(g.fingers.is_empty(), "pause clears stuck inputs")
	g.free()
	if failures == 0:
		print("ALL GAMEPLAY TESTS PASSED")
		quit(0)
	else:
		print("FAILURES: ", failures)
		quit(1)

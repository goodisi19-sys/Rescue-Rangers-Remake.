extends SceneTree
# Executes the actual Godot campaign scene, not a separate geometry simulator.
const GAME = preload("res://pixel/campaign.tscn")
var failed = 0
var checks = 0

func check(condition: bool, label: String) -> void:
	checks += 1
	if not condition:
		failed += 1
		push_error("PIXEL FAIL: "+label)
	else:
		print("PIXEL PASS: "+label)

func _initialize() -> void:
	call_deferred("run")

func frames(g, n: int, controls: Array) -> void:
	for i in range(n):
		g.tick(1.0/60.0,controls)

func run() -> void:
	var g = GAME.instantiate()
	root.add_child(g)
	await process_frame
	g.set_physics_process(false)
	g.menu = false
	g.finished = false
	var neutral = [false,false,false,false,false,false]
	var right = [false,true,false,false,false,false]
	var jump = [false,false,true,false,false,false]
	check(g.data["levels"].size()==12,"12 levels")
	check(g.hero_texture!=null and g.hero_texture.get_size()==Vector2(160,64),"actual PAL hero atlas loaded")
	var total = 0
	var bosses = 0
	var secrets = 0
	for i in range(12):
		g.load_stage(i)
		g.hp = 3
		g.lives = 3
		check(not g.rooms.is_empty() and not g.exits.is_empty() and not g.blocks.is_empty(),"stage "+str(i+1)+" has authored geometry and exit")
		check(not g.mechanisms.is_empty(),"stage "+str(i+1)+" has mechanics")
		total += g.rooms.size()
		frames(g,20,neutral)
		var x = g.pos.x
		frames(g,12,right)
		check(g.pos.x>x+3,"stage "+str(i+1)+" accepts horizontal input")
		if not g.boss.is_empty():
			bosses += 1
			check(g.gate_x<g.world_width and int(g.boss["hp"])>0,"boss gate "+str(i+1))
		for s in g.level["screens"]:
			if s["role"]=="bonus":
				g.load_stage(i,str(s["id"]))
				check(g.rooms.size()==1 and not g.doors.is_empty(),"bonus room "+str(i+1))
				total += 1
				secrets += 1
	check(total==121,"all 121 authored rooms instantiated")
	check(bosses==4 and secrets==12,"four boss arenas and twelve bonus rooms")
	g.load_stage(0)
	g.hp = 3
	frames(g,25,neutral)
	check(g.grounded,"bakery spawn is grounded")
	var y = g.pos.y
	frames(g,12,jump)
	check(g.pos.y<y-16,"controller jump")
	frames(g,70,neutral)
	check(g.grounded,"player lands after jump")
	var crate = Vector2(g.crates[0]["p"])
	g.pos = crate+Vector2(0,7)
	g.use_crate(false)
	check(g.carrying,"pick up authored crate")
	g.use_crate(true)
	check(not g.carrying and bool(g.crates[-1]["thrown"]) and Vector2(g.crates[-1]["v"]).y<0,"vertical throw")
	g.load_stage(0)
	var m = g.mechanisms[0]
	var r: Rect2 = m["rect"]
	g.pos = Vector2(r.get_center().x,r.position.y)
	g.grounded = true
	g.velocity = Vector2.ZERO
	var before = g.pos
	frames(g,24,neutral)
	check(absf(g.pos.x-before.x)>3,"horizontal moving-platform carry")
	g.load_stage(1)
	for a in g.mechanisms:
		if a["kind"]=="moving_platform":
			var vrect: Rect2 = a["rect"]
			g.pos = Vector2(vrect.get_center().x,vrect.position.y)
			g.grounded = true
			g.velocity = Vector2.ZERO
			var vy = g.pos.y
			frames(g,18,neutral)
			check(absf(g.pos.y-vy)>3,"vertical moving-platform carry")
			break
	g.load_stage(0)
	g.pos = Vector2(g.doors[0]["p"])
	g.enter_door()
	check(not g.bonus_id.is_empty() and not g.main_snapshot.is_empty(),"enter bonus through authored link")
	g.pos = Vector2(g.doors[0]["p"])
	g.enter_door()
	check(g.bonus_id.is_empty() and g.main_snapshot.is_empty(),"return to main route")
	g.load_stage(0)
	g.hp = 3
	g.immunity = 0
	g.damage(false)
	check(g.hp==2,"damage")
	g.damage(false)
	check(g.hp==2,"invulnerability")
	g.immunity = 0
	g.hp = 1
	g.damage(false)
	check(g.hp==3 and g.pos==g.checkpoint,"death and respawn")
	# Fixture at authored exit tests transition itself; not a whole-stage replay.
	g.load_stage(0)
	g.pos = g.exits[0]
	g.grounded = true
	check(g.tick_markers(true) and not g.dialogue_lines.is_empty(),"bakery exit opens story scene")
	while not g.dialogue_lines.is_empty():
		g.advance_dialogue()
	check(g.stage_index==1,"bakery story exit loads cellar")
	# Boss fixture: live game collision and phase logic, not a full boss fight.
	g.load_stage(2)
	g.pos = Vector2(float(g.boss["arena"])+30,208)
	g.enemies.clear()
	g.boss["active"] = true
	g.boss["vulnerable"] = true
	g.boss["stun"] = 0.0
	var old_hp = int(g.boss["hp"])
	var target = g.boss_bounds().get_center()
	g.crates.append({"p":target,"v":Vector2.ZERO,"thrown":true})
	g.tick_crates(1.0/60.0)
	check(int(g.boss["hp"])==old_hp-1,"boss hit by thrown crate in vulnerable phase")
	if failed==0:
		print("PIXEL CAMPAIGN TESTS PASSED: "+str(checks))
		quit(0)
	else:
		print("PIXEL CAMPAIGN TESTS FAILED: "+str(failed)+"/"+str(checks))
		quit(1)

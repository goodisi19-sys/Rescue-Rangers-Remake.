extends SceneTree
# Executes the actual Godot campaign scene, not a separate geometry simulator.
const GAME = preload("res://pixel/campaign.tscn")
const ROUTES = preload("res://tests/pixel_route_inputs.gd")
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
	g.save_path = "user://golden_move_test.cfg"
	DirAccess.remove_absolute(g.save_path)
	root.add_child(g)
	await process_frame
	g.set_physics_process(false)
	g.menu = false
	g.finished = false
	var neutral = [false,false,false,false,false,false]
	var right = [false,true,false,false,false,false]
	var jump = [false,false,true,false,false,false]
	check(g.data["levels"].size()==12,"12 levels")
	check(g.hero_texture!=null and g.hero_texture.get_size()==Vector2(480,80),"24 actual PAL hero poses loaded")
	check(g.box_texture!=null and g.box_texture.get_size()==Vector2(16,16),"actual PAL crate loaded")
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
	var damage_x = g.pos.x
	frames(g,6,right)
	check(g.pos.x<damage_x-7 and g.velocity.x<0,
		"held movement does not cancel damage recoil")
	g.immunity = 0
	g.hp = 1
	g.damage(false)
	check(g.hp==3 and g.pos==g.checkpoint,"death and respawn")
	# Bring a ready ranged enemy into range and let the normal attack timer run.
	g.load_stage(0)
	g.enemies.clear()
	g.enemies.append({"p": Vector2(180,110), "home": Vector2(180,110),
		"dir": 1, "kind": 2, "fire": 0.0})
	g.pos = Vector2(20,110)
	g.tick_enemies(1.0/60.0)
	g.pos.x = 100
	for frame in range(18):
		g.tick_enemies(1.0/60.0)
	check(g.shots.is_empty() and g.enemies[0]["warning"], "ranged attack telegraphs before firing")
	for frame in range(3):
		g.tick_enemies(1.0/60.0)
	check(g.shots.size()==1, "ranged enemy fires after warning")
	g.crates.append({"p": Vector2(180,100), "v": Vector2.ZERO, "thrown": true})
	g.tick_crates(1.0/60.0)
	check(g.enemies.is_empty() and g.enemy_defeats.size()==1,
		"thrown crate removes enemy collision and starts defeat animation")
	# A small overlap with a solid floor must never trigger a chain of horizontal pushes.
	g.load_stage(1)
	g.pos = Vector2(651.5,208.25)
	g.move_h(-1.6)
	check(absf(g.pos.x-651.5)<=1.6, "overlap recovery keeps lateral movement local")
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
	# Replay from each authored spawn using only controller commands. This proves
	# collision geometry and transitions, not survival against the complete enemy roster.
	for route in ROUTES.routes():
		var stage = int(route["stage"])
		g.dialogue_lines.clear()
		g.menu = false
		g.finished = false
		g.pause_in_game = false
		g.load_stage(stage)
		g.hp = 3
		g.lives = 3
		g.enemies.clear()
		g.mechanisms.clear()
		g.boss.clear()
		var reached = false
		for command in route.get("commands",[]):
			var dir = int(command[1])
			var inputs = [dir<0,dir>0,int(command[2])!=0,false,false,false]
			for frame in range(int(command[0])):
				g.tick(1.0/60.0,inputs)
				if not g.dialogue_lines.is_empty() and g.dialogue_next:
					reached = true
					break
			if reached:
				break
		check(reached,"controller-only geometry route "+str(stage+1)+" at "+str(g.pos))
		if reached:
			while not g.dialogue_lines.is_empty():
				g.advance_dialogue()
			check(g.finished if stage==11 else g.stage_index==stage+1,"story transition "+str(stage+1))
	# Test all four boss damage gates, phases and lethal hit by an actual projectile collision.
	for stage in [2,5,8,11]:
		g.dialogue_lines.clear()
		g.finished = false
		g.load_stage(stage)
		g.enemies.clear()
		g.mechanisms.clear()
		g.pos = Vector2(float(g.boss["arena"])+30,208)
		g.shown_final_intro = true
		g.boss["active"] = true
		g.hp = 3
		var initial_hp = int(g.boss["hp"])
		g.boss["vulnerable"] = false
		g.boss["stun"] = 0.0
		g.crates.append({"p":g.boss_bounds().get_center(),"v":Vector2.ZERO,"thrown":true})
		g.tick_crates(1.0/60.0)
		check(int(g.boss["hp"])==initial_hp,"boss shield "+str(stage+1))
		for hit in range(initial_hp):
			g.boss["vulnerable"] = true
			g.boss["stun"] = 0.0
			g.crates.append({"p":g.boss_bounds().get_center(),"v":Vector2.ZERO,"thrown":true})
			g.tick_crates(1.0/60.0)
		check(int(g.boss["hp"])==0,"boss defeat through crate collisions "+str(stage+1))
		g.dialogue_lines.clear()
		g.pos = g.exits[0]
		g.grounded = true
		check(g.tick_markers(true),"boss gate opens after defeat "+str(stage+1))
		while not g.dialogue_lines.is_empty():
			g.advance_dialogue()
	# Pause and last-life restart are real code paths, not separate simulations.
	g.finished = false
	g.dialogue_lines.clear()
	g.load_stage(0)
	g.pause_in_game = true
	var paused_pos = g.pos
	frames(g,20,right)
	check(g.pos==paused_pos,"pause freezes physics")
	g.pause_in_game = false
	g.lives = 1
	g.hp = 1
	g.immunity = 0
	g.damage(false)
	check(g.reset_requested,"last-life restart scheduled safely")
	g.tick(1.0/60.0,neutral)
	check(not g.reset_requested and g.lives==3 and g.hp==3,"last-life restart restores level safely")
	g.load_stage(11)
	g.score = 700
	g.advance_stage()
	var reload = GAME.instantiate()
	reload.save_path = g.save_path
	root.add_child(reload)
	reload.set_physics_process(false)
	reload.start_campaign(true)
	check(reload.finished and reload.score==1700 and reload.stage_index==11,
		"campaign completion and final score survive reload")
	reload.start_campaign(false)
	reload.read_progress()
	check(not reload.finished and not reload.saved_finished and reload.saved_stage==0,
		"new game replaces completed checkpoint")
	DirAccess.remove_absolute(g.save_path)
	# Exercise independent input, collision and health on the shared stage.
	g.finished = false
	g.dialogue_lines.clear()
	g.load_stage(0)
	g.enemies.clear()
	g.mechanisms.clear()
	g.reset_partner()
	g.partner.immunity = 0.0
	var first_x: float = g.pos.x
	var second_x: float = g.partner.pos.x
	for frame in range(20):
		g.tick(1.0/60.0,neutral,right)
	check(is_equal_approx(g.pos.x,first_x) and g.partner.pos.x>second_x+10,
		"second controller moves the partner independently")
	g.damage(false,g.partner)
	check(g.hp==3 and g.partner.hp==2,"partner damage leaves lead health intact")
	var phase: Array = [false,false,true,false,false,false]
	g.partner.recoil_time = 0.0
	g.partner.velocity = Vector2.ZERO
	g.partner.grounded = true
	g.tick(1.0/60.0,neutral,phase)
	check(g.partner.velocity.y<0 and g.velocity.y>=0,"only the partner jumps")
	g.load_stage(1)
	check(g.partner!=null and absf(g.partner.pos.x-g.pos.x)<=24.0,
		"joined partner spawns with the lead after a stage transition")
	if failed==0:
		print("PIXEL CAMPAIGN TESTS PASSED: "+str(checks))
		quit(0)
	else:
		print("PIXEL CAMPAIGN TESTS FAILED: "+str(failed)+"/"+str(checks))
		quit(1)

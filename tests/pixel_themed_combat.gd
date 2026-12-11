extends SceneTree
# Isolated engine fixtures exercise the real enemy state machine for all types.
const GAME = preload("res://pixel/campaign.tscn")
const PROFILES = preload("res://pixel/enemy_profiles.gd")
var g
var failures = 0

func _initialize() -> void:
	call_deferred("run")

func check(ok: bool, label_text: String) -> void:
	if not ok:
		failures += 1
		push_error(label_text)

func run() -> void:
	g = GAME.instantiate()
	root.add_child(g)
	await process_frame
	g.set_physics_process(false)
	g.menu = false
	for stage in range(12):
		g.load_stage(stage)
		var present = {}
		for e in g.enemies:
			present[int(e.kind)] = true
		check(present.size()==4,"Stage missing a thematic enemy "+str(stage+1))
		for role in range(4):
			var profile = PROFILES.profile(stage,role)
			var p = g.pos+Vector2(45,0)
			g.enemies.clear()
			g.shots.clear()
			g.enemies.append({"p":p,"home":p,"dir":-1,"kind":role,"phase":0.0,"fire":0.1,"warning":false,"attack_time":0.0})
			g.tick_enemies(1.0/60.0)
			var e = g.enemies[0]
			check(e.warning,"Warning missing "+str([stage,role]))
			for frame in range(7):
				g.tick_enemies(1.0/60.0)
			check(float(e.attack_time)>0.0 and not e.warning,"Attack pose missing "+str([stage,role]))
			check(float(e.fire)>float(profile[5])-0.15,"Cooldown mismatch "+str([stage,role]))
			if role==0:
				check(g.shots.is_empty(),"Contact enemy emitted projectile")
			else:
				check(g.shots.size()==1,"Expected one projectile "+str([stage,role]))
				if g.shots.size()==1:
					var shot = g.shots[0]
					check(str(shot.effect)==str(profile[9]),"Wrong projectile identity")
					check(absf(float(shot.gravity)-PROFILES.gravity_for(str(profile[9]),role))<0.001,"Wrong projectile gravity")
					check(absf(absf(Vector2(shot.v).x)-float(profile[1]))<0.001,"Wrong projectile speed")
	print("THEMED COMBAT FIXTURES: 48 types, failures=",failures)
	quit(0 if failures==0 else 1)

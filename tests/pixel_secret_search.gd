extends "res://tests/pixel_live_search.gd"
# Independent stage-start fixtures: travel to each authored secret using only
# controller inputs, then independently repeat those inputs with InputEventKey.
# No collision, enemy, mechanism, or player-position bypass.
var target := Vector2.ZERO
var secret_results: Array = []

func goal() -> bool:
	return not g.bonus_id.is_empty()

func score_state(s: Dictionary) -> float:
	var p: Vector2 = s.pos
	var distance = absf(p.x-target.x)
	var value = -distance + s.hp*28.0 + s.lives*300.0
	if distance<140:
		value -= absf(p.y-target.y)*0.95
		value -= absf(s.velocity.x)*0.025
	if s.carrying:
		value += 4.0
	return value

func key_of(s: Dictionary) -> String:
	return super.key_of(s)+str(s.prev_up)

func options(s: Dictionary) -> Array:
	var choices = super.options(s)
	var p: Vector2 = s.pos
	if absf(p.x-target.x)<120:
		for direction in [-1,0,1]:
			for jump in [0,1]:
				choices.append([direction,jump,0,0,1])
				choices.append([direction,jump,0,0,0])
	return choices

func run() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://build"))
	DirAccess.remove_absolute(SAVE_PATH)
	rng.seed = 19027
	g = GAME.instantiate()
	g.save_path = SAVE_PATH
	root.add_child(g)
	await process_frame
	g.set_physics_process(false)
	var passed = 0
	for i in range(12):
		g.menu = false
		g.finished = false
		g.dialogue_lines.clear()
		g.main_snapshot.clear()
		g.lives = 3
		g.hp = 3
		g.score = 0
		g.load_stage(i)
		target = g.doors[0]["p"]
		var origin = capture()
		var result = search(origin)
		var evidence = {"stage":i+1,"found":result.ok}
		if result.ok:
			# Restore a clean authored start, not a searched partial state.
			g.main_snapshot.clear()
			g.load_stage(i)
			restore(origin)
			var entered = false
			var frames = 0
			for a in result.commands:
				keyboard(a)
				for t in range(STEP):
					g._physics_process(DT)
					frames += 1
					if goal():
						entered = true
						break
				if entered:
					break
			var return_ok = false
			if entered:
				set_keys([])
				g._physics_process(DT)
				set_keys([KEY_UP])
				g._physics_process(DT)
				set_keys([])
				return_ok = g.bonus_id.is_empty() and g.stage_index==i and g.main_snapshot.is_empty()
			evidence["entered"] = entered
			evidence["returned"] = return_ok
			evidence["frames"] = frames
			evidence["commands"] = result.commands
			if entered and return_ok:
				passed += 1
		else:
			evidence["search_result"] = result
		set_keys([])
		secret_results.append(evidence)
		print("SECRET stage=",i+1," found=",evidence.found," entered=",evidence.get("entered",false)," returned=",evidence.get("returned",false))
		var file = FileAccess.open("res://build/secret-results.json",FileAccess.WRITE)
		if file!=null:
			file.store_string(JSON.stringify(secret_results))
			file.close()
	DirAccess.remove_absolute(SAVE_PATH)
	print("SECRET KEYBOARD REPLAY PASSED: ",passed,"/12")
	quit(0 if passed==12 else 1)

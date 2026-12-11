extends "res://tests/pixel_live_search.gd"
# Re-find routes from title screen for the changed enemy profiles.
# All twelve stages, no direct position or HP edits during replay.
func run() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://build"))
	DirAccess.remove_absolute(SAVE_PATH)
	rng.seed = 72613
	g = GAME.instantiate()
	g.save_path = SAVE_PATH
	root.add_child(g)
	await process_frame
	g.set_physics_process(false)
	event(KEY_ENTER,true)
	event(KEY_ENTER,false)
	if g.menu or not finish_dialogue():
		push_error("Cannot start campaign by keyboard")
		quit(1)
		return
	for i in range(12):
		var origin = capture()
		var result = search(origin)
		restore(origin)
		if not result.ok:
			result["stage"] = i
			output.append(result)
			print("THEMED SEARCH BLOCKED ",JSON.stringify(result))
			save_report()
			quit(2)
			return
		var r = replay(result.commands,STEP,i)
		r["stage"] = i
		r["commands"] = result.commands
		r["ticks_per_command"] = STEP
		output.append(r)
		print("THEMED REPLAY stage=",i+1," ok=",r.ok," frames=",r.get("frames",0))
		save_report()
		if not r.ok:
			quit(3)
			return
	DirAccess.remove_absolute(SAVE_PATH)
	print("THEMED SOLO REPLAY PASSED: 12 stages")
	quit(0)

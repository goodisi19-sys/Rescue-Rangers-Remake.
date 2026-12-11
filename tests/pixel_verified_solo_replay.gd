extends SceneTree
# Fixed input regression: from title screen through all twelve levels and
# four boss fights. No snapshots, search, direct position changes or cheats.
const GAME = preload("res://pixel/campaign.tscn")
const OPENING = ["res://tests/pixel_bakery_inputs.json","res://tests/pixel_cellar_inputs.json"]
const SAVE_PATH = "user://golden_move_verified_replay.cfg"
const DT = 1.0/60.0
const EXPECTED_FRAMES = [1375,1219,2041,1400,1313,2030,1402,1553,2133,1416,1820,2723]
var keys: Array = []
var g

func _initialize() -> void:
	call_deferred("run")

func goal() -> bool:
	return not g.dialogue_lines.is_empty() and g.dialogue_next

func event(key: int, pressed: bool) -> void:
	var e := InputEventKey.new()
	e.keycode = key
	e.physical_keycode = key
	e.pressed = pressed
	Input.parse_input_event(e)
	Input.flush_buffered_events()

func set_keys(next: Array) -> void:
	for k in keys:
		if k not in next:
			event(k,false)
	for k in next:
		if k not in keys:
			event(k,true)
	keys = next

func keyboard(a: Array) -> void:
	var next = []
	if a[0]<0: next.append(KEY_LEFT)
	if a[0]>0: next.append(KEY_RIGHT)
	if a[1]!=0: next.append(KEY_SPACE)
	if a[2]!=0: next.append(KEY_X)
	if a[3]!=0: next.append(KEY_DOWN)
	if a[4]!=0: next.append(KEY_UP)
	set_keys(next)

func finish_dialogue() -> bool:
	for i in range(32):
		if g.dialogue_lines.is_empty():
			set_keys([])
			return true
		set_keys([])
		g._physics_process(DT)
		set_keys([KEY_SPACE])
		g._physics_process(DT)
	return false

func replay(cmds: Array, ticks: int, expected_stage: int) -> Dictionary:
	var visits = {}
	var frames = 0
	var start_lives = g.lives
	for raw in cmds:
		var a: Array = raw.duplicate()
		if a.size()==4:
			a.append(0)
		keyboard(a)
		for t in range(ticks):
			var before: Vector2 = g.pos
			var hp0 = g.hp
			var lives0 = g.lives
			g._physics_process(DT)
			frames += 1
			var respawn = (g.hp<hp0 or g.lives<lives0) and g.pos==g.checkpoint
			if absf(g.pos.x-before.x)>8 and not respawn:
				return {"ok":false,"reason":"unexpected displacement","frame":frames}
			visits[floori(g.pos.x/256)+1] = true
			if goal():
				var count = g.rooms.size()
				var defeated = g.boss.is_empty() or int(g.boss.hp)<=0
				var ok = visits.size()==count and defeated and g.lives==start_lives and finish_dialogue()
				ok = ok and (g.finished if expected_stage==11 else g.stage_index==expected_stage+1)
				set_keys([])
				return {"ok":ok,"frames":frames,"rooms":visits.keys(),"lives":g.lives,"boss_defeated":defeated}
	set_keys([])
	return {"ok":false,"reason":"no exit","frames":frames,"x":g.pos.x,"boss_hp":g.boss.get("hp",-1)}

func run() -> void:
	DirAccess.remove_absolute(SAVE_PATH)
	var fixture = JSON.parse_string(FileAccess.get_file_as_string("res://tests/pixel_verified_solo_inputs.json"))
	if not fixture is Dictionary or fixture.routes.size()!=10:
		push_error("Missing verified controller inputs")
		quit(1)
		return
	g = GAME.instantiate()
	g.save_path = SAVE_PATH
	root.add_child(g)
	await process_frame
	g.set_physics_process(false)
	event(KEY_ENTER,true)
	event(KEY_ENTER,false)
	if g.menu or not finish_dialogue():
		push_error("Could not start campaign by keyboard")
		quit(1)
		return
	var total = 0
	var rooms = 0
	for i in range(12):
		var route = JSON.parse_string(FileAccess.get_file_as_string(OPENING[i])) if i<2 else fixture.routes[i-2]
		var result = replay(route.commands,int(route.ticks_per_command),i)
		print("FIXED REPLAY stage=",i+1," ",JSON.stringify(result))
		if not result.ok:
			quit(1)
			return
		total += int(result.frames)
		rooms += result.rooms.size()
		if int(result.frames)!=EXPECTED_FRAMES[i]:
			print("Timing drift stage ",i+1,": ",result.frames," vs ",EXPECTED_FRAMES[i])
	if not g.finished or g.lives!=3:
		push_error("Final story or lives mismatch")
		quit(1)
		return
	var cfg := ConfigFile.new()
	if cfg.load(SAVE_PATH)!=OK or not bool(cfg.get_value("campaign","finished",false)):
		push_error("Final save missing")
		quit(1)
		return
	DirAccess.remove_absolute(SAVE_PATH)
	print("FIXED SOLO REPLAY PASSED: 12 stages, ",rooms," main rooms, ",total," frames, 4 bosses")
	quit(0)

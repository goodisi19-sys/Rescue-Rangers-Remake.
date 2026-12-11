extends SceneTree
# Search by ordinary control inputs on the real campaign scene. Never disable
# actors, modify HP, move the player directly during a candidate, or force exits.
# Branching restores complete previous game states, then winning inputs are
# independently replayed through InputEventKey from the original checkpoint.
const GAME = preload("res://pixel/campaign.tscn")
const OPENING = ["res://tests/pixel_bakery_inputs.json","res://tests/pixel_cellar_inputs.json"]
const SAVE_PATH = "user://golden_move_live_search.cfg"
const DT = 1.0/60.0
const STEP = 12
const MAX_ROUNDS = 2400
const WIDTH = 10
const RUNNER_FIELDS = ["pos","velocity","grounded","facing","coyote","jump_buffer","hp","immunity","recoil_time","carrying","cover","prev_jump","prev_action","prev_up"]
const GAME_FIELDS = ["checkpoint","lives","score","elapsed","camera_x","reset_requested","shown_final_intro","dialogue_index","dialogue_next","dialogue_pressed","message","message_time","checkpoint_flash"]
const ARRAYS = ["enemies","crates","shots","mechanisms","bonuses","enemy_defeats","dialogue_lines"]
const DICTS = ["boss","used_checkpoints"]
var keys: Array = []
var rng := RandomNumberGenerator.new()
var g
var output: Array = []
var first_stage := 2
var last_stage := 11

func _initialize() -> void:
	call_deferred("run")

func capture() -> Dictionary:
	var s = {}
	for f in RUNNER_FIELDS:
		s[f] = g.lead.get(f)
	for f in GAME_FIELDS:
		s[f] = g.get(f)
	for f in ARRAYS:
		s[f] = g.get(f).duplicate(true)
	for f in DICTS:
		s[f] = g.get(f).duplicate(true)
	return s

func restore(s: Dictionary) -> void:
	for f in RUNNER_FIELDS:
		g.lead.set(f,s[f])
	for f in GAME_FIELDS:
		g.set(f,s[f])
	for f in ARRAYS:
		g.get(f).assign(s[f].duplicate(true))
	for f in DICTS:
		g.set(f,s[f].duplicate(true))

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

func controls(a: Array) -> Array:
	return [a[0]<0,a[0]>0,a[1]!=0,a[2]!=0,a[4]!=0,a[3]!=0]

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

func key_of(s: Dictionary) -> String:
	var p: Vector2 = s.pos
	var v: Vector2 = s.velocity
	var b: Dictionary = s.boss
	return str([roundi(p.x/4),roundi(p.y/4),roundi(v.x/32),roundi(v.y/48),s.hp,s.lives,s.carrying,s.grounded,s.prev_jump,s.prev_action,roundi(s.immunity*5),roundi(s.elapsed*5),b.get("hp",-1),b.get("active",false),s.crates.size(),s.enemies.size(),s.shown_final_intro,s.dialogue_index])

func score_state(s: Dictionary) -> float:
	var p: Vector2 = s.pos
	var b: Dictionary = s.boss
	var value = p.x + s.hp*42.0 + s.lives*420.0 + s.score*0.012
	value += float(s.checkpoint.x)*0.12
	if s.carrying:
		value += 8
	if not b.is_empty() and int(b.hp)>0 and p.x>float(b.arena)-80:
		var arena = float(b.arena)
		var target: Vector2 = b.p
		var distance = absf(p.x-target.x)
		value = arena + 500.0 + (int(b.max_hp)-int(b.hp))*310.0 + s.hp*52.0 + s.lives*420.0
		if p.x<arena:
			value -= (arena-p.x)*2.0
		if s.carrying:
			value += 90.0 - absf(distance-65.0)*0.6
			if distance>18 and distance<90 and signf(target.x-p.x)==float(s.facing):
				value += 12.0
		else:
			var nearest = 400.0
			for c in s.crates:
				if not bool(c.thrown):
					nearest = minf(nearest,p.distance_to(Vector2(c.p)+Vector2(0,7)))
			value -= nearest*0.65
		if distance<24:
			value -= 24.0
	elif not b.is_empty() and int(b.hp)<=0:
		value += 310.0*int(b.max_hp)+500.0
	if not s.dialogue_lines.is_empty() and not s.dialogue_next:
		value += s.dialogue_index*35.0
	return value

func options(s: Dictionary) -> Array:
	var list = [[1,0,0,0,0],[1,1,0,0,0],[1,0,1,0,0],[1,1,1,0,0],[0,0,0,0,0],[0,1,0,0,0]]
	var b: Dictionary = s.boss
	var p: Vector2 = s.pos
	if not b.is_empty() and int(b.hp)>0 and p.x>float(b.arena)-110:
		list.append_array([[-1,0,0,0,0],[-1,1,0,0,0],[-1,0,1,0,0],[-1,1,1,0,0],[0,0,1,0,0],[0,1,1,0,0],[0,0,0,1,0],[0,0,1,0,1]])
	elif s.grounded:
		list.append([-1,1,0,0,0])
	return list

func search(origin: Dictionary) -> Dictionary:
	var beam: Array = [{"s":origin,"path":[],"rank":score_state(origin)}]
	var best_x = float(origin.pos.x)
	var best_boss_hp = 999
	var best_round = 0
	var best_rank = -INF
	var archive = []
	for round_no in range(MAX_ROUNDS):
		var next = []
		var seen = {}
		for node in beam:
			for a in options(node.s):
				restore(node.s)
				var ctrl = controls(a)
				var reached = false
				for t in range(STEP):
					g.tick(DT,ctrl)
					if goal():
						reached = true
						break
					if g.reset_requested:
						break
				if g.reset_requested or g.lives<origin.lives:
					continue
				var path: Array = node.path.duplicate()
				path.append(a)
				if reached:
					return {"ok":true,"commands":path,"round":round_no+1}
				var s = capture()
				var k = key_of(s)
				if seen.has(k):
					continue
				seen[k] = true
				var rank = score_state(s)
				var boss_hp = int(s.boss.get("hp",999))
				if s.pos.x>best_x+20 or boss_hp<best_boss_hp:
					best_x = maxf(best_x,s.pos.x)
					best_boss_hp = mini(best_boss_hp,boss_hp)
					best_round = round_no
				if rank>best_rank:
					best_rank = rank
				next.append({"s":s,"path":path,"rank":rank+rng.randf_range(0,8)})
		if next.is_empty():
			break
		next.sort_custom(func(a,b): return a.rank>b.rank)
		beam = next.slice(0,WIDTH-2)
		# Preserve some lateral and timed alternatives, rather than always selecting
		# identical highest-X states at a wall or during a boss vulnerability window.
		var tail = mini(next.size(),WIDTH*4)
		for j in range(2):
			if tail>WIDTH-2:
				beam.append(next[rng.randi_range(WIDTH-2,tail-1)])
		if round_no%50==0:
			print("SEARCH stage=",g.stage_index+1," round=",round_no," x=",best_x," boss_hp=",best_boss_hp)
		if round_no-best_round>150:
			break
	return {"ok":false,"furthest_x":best_x,"boss_hp":best_boss_hp,"best_rank":best_rank}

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

func save_report() -> void:
	var file = FileAccess.open("res://build/live-search-report.json",FileAccess.WRITE)
	if file!=null:
		file.store_string(JSON.stringify(output))

func run() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://build"))
	DirAccess.remove_absolute(SAVE_PATH)
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("last="):
			last_stage = clampi(int(arg.substr(5)),2,11)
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
	for i in range(2):
		var fixture = JSON.parse_string(FileAccess.get_file_as_string(OPENING[i]))
		var r = replay(fixture.commands,int(fixture.ticks_per_command),i)
		r["stage"] = i
		output.append(r)
		print("REPLAY ",JSON.stringify(r))
		if not r.ok:
			save_report()
			quit(1)
			return
	for i in range(first_stage,last_stage+1):
		var origin = capture()
		var result = search(origin)
		restore(origin)
		if not result.ok:
			result["stage"] = i
			output.append(result)
			print("SEARCH BLOCKED ",JSON.stringify(result))
			save_report()
			quit(2)
			return
		var replay_result = replay(result.commands,STEP,i)
		replay_result["stage"] = i
		replay_result["commands"] = result.commands
		replay_result["ticks_per_command"] = STEP
		output.append(replay_result)
		print("REPLAY stage=",i+1," ok=",replay_result.ok," frames=",replay_result.get("frames",0))
		save_report()
		if not replay_result.ok:
			quit(3)
			return
	DirAccess.remove_absolute(SAVE_PATH)
	print("LIVE CAMPAIGN REPLAY PASSED ",last_stage+1," stages")
	quit(0)

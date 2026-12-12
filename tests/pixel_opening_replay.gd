extends SceneTree

const GAME = preload("res://pixel/campaign.tscn")
const Q = preload("res://pixel/quick_state.gd")
const SAVE_PATH = "user://golden_move_opening_replay_test.cfg"
const BAKERY_INPUTS = "res://tests/pixel_bakery_inputs.json"
const CELLAR_INPUTS = "res://tests/pixel_cellar_inputs.json"
const ROOFTOPS_INPUTS = "res://tests/pixel_rooftops_inputs.json"
const SEWERS_INPUTS = "res://tests/pixel_sewers_inputs.json"
const METRO_INPUTS = "res://tests/pixel_metro_inputs.json"
const EXPRESS_INPUTS = "res://tests/pixel_express_inputs.json"
const SCRAPYARD_INPUTS = "res://tests/pixel_scrapyard_inputs.json"
const ASSEMBLY_INPUTS = "res://tests/pixel_assembly_inputs.json"
var current_keys: Array = []

func _initialize() -> void:
	call_deferred("run")

func key_event(key: int, pressed: bool) -> void:
	var e = InputEventKey.new()
	e.keycode = key
	e.physical_keycode = key
	e.pressed = pressed
	Input.parse_input_event(e)
	Input.flush_buffered_events()

func set_keys(keys: Array) -> void:
	for key in current_keys:
		if key not in keys:
			key_event(key,false)
	for key in keys:
		if key not in current_keys:
			key_event(key,true)
	current_keys = keys

func advance_dialogue(g) -> bool:
	for _i in range(32):
		if g.dialogue_lines.is_empty():
			return true
		set_keys([])
		g._physics_process(1.0/60.0)
		set_keys([KEY_SPACE])
		g._physics_process(1.0/60.0)
	return false

# The added between-stage arcade round can be skipped using its regular
# UP control. No position, HP, lives or clocks are assigned by this replay.
func finish_bonus_round(g) -> bool:
	if not g.bonus_round.active:
		return true
	set_keys([])
	g._physics_process(1.0/60.0)
	set_keys([KEY_UP])
	g._physics_process(1.0/60.0)
	set_keys([])
	for _i in range(120):
		if not g.bonus_round.active:
			return true
		g._physics_process(1.0/60.0)
	push_error("Bonus round did not return to gameplay")
	return false

func start_game():
	var g = GAME.instantiate()
	g.save_path = SAVE_PATH
	root.add_child(g)
	g.set_physics_process(false)
	key_event(KEY_ENTER,true)
	key_event(KEY_ENTER,false)
	return g

func run() -> void:
	DirAccess.remove_absolute(SAVE_PATH)
	var g = start_game()
	if g.menu or not advance_dialogue(g):
		push_error("Could not start campaign by keyboard")
		quit(1)
		return
	set_keys([])
	for _i in range(60):
		g._physics_process(1.0/60.0)
	if g.stage_index != 0 or g.pos.x > 60:
		push_error("Bakery moved forward without player input")
		quit(1)
		return
	g.queue_free()
	await process_frame
	g = start_game()
	var secret_stage = -1
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--secret-stage="):
			secret_stage = int(arg.get_slice("=",1)) - 1
	var passed = not g.menu and advance_dialogue(g)
	var routes = [
		[BAKERY_INPUTS,9], [CELLAR_INPUTS,8], [ROOFTOPS_INPUTS,10],
		[SEWERS_INPUTS,9], [METRO_INPUTS,8], [EXPRESS_INPUTS,10],
		[SCRAPYARD_INPUTS,9], [ASSEMBLY_INPUTS,9],
		["res://tests/pixel_test_range_inputs.json",9],
		["res://tests/pixel_clock_tower_inputs.json",9],
		["res://tests/pixel_airship_inputs.json",9],
		["res://tests/pixel_bridge_inputs.json",10],
	]
	for i in range(routes.size()):
		if not passed:
			break
		passed = replay_stage(g,routes[i][0],routes[i][1],secret_stage)
		if i == secret_stage:
			break
	if secret_stage < 0:
		passed = passed and g.finished
	set_keys([])
	DirAccess.remove_absolute(SAVE_PATH)
	if passed and secret_stage < 0:
		print("Campaign completed through keyboard gameplay. Score=",g.score," lives=",g.lives)
	quit(0 if passed else 1)

func verify_secret(g, stage_index: int) -> bool:
	for keys in [[],[KEY_UP]]:
		set_keys(keys)
		g._physics_process(1.0/60.0)
	if g.stage_index != stage_index or g.bonus_id != "B01":
		push_error("Secret door did not open")
		return false
	for keys in [[],[KEY_UP]]:
		set_keys(keys)
		g._physics_process(1.0/60.0)
	var returned = g.stage_index == stage_index and g.bonus_id.is_empty()
	if returned:
		print("Secret room entered and exited through keyboard input in stage %d" % (stage_index+1))
	else:
		push_error("Could not return from secret room")
	return returned

# Search on a separate copy of the running game. The accepted replay below
# never assigns the live player's state: it only submits keyboard input.
func probe_restore(probe, snapshot: Dictionary) -> void:
	for key in Q.FIELDS:
		var value = snapshot.fields[key]
		if key in Q.ARRAYS:
			var target: Array = probe.get(key)
			target.assign(value.duplicate(true))
		else:
			probe.set(key,value.duplicate(true) if value is Dictionary else value)
	for key in Q.ROUND:
		probe.bonus_round.set(key,snapshot.round[key])
	probe.crate_breaks.clear()
	probe.pending_sfx=0


func route_rank(probe, target: Vector2, start_hp: int, start_lives: int) -> float:
	var p: Vector2 = probe.pos
	return absf(p.x-target.x)*0.75+absf(p.y-target.y)*1.15 \
		+ (0.0 if probe.grounded else 2.0) \
		+ maxf(0,start_hp-probe.hp)*3.0+maxf(0,start_lives-probe.lives)*150.0


func discover_door_route(g, door: Vector2) -> Array:
	var probe = GAME.instantiate()
	probe.save_path = "user://golden_move_secret_probe.cfg"
	root.add_child(probe)
	probe.set_physics_process(false)
	probe.set_process_input(false)
	if not Q.restore(probe,Q.capture(g)):
		probe.free()
		return []
	var start_hp = int(probe.hp)
	var start_lives = int(probe.lives)
	var beam = [{"s":Q.capture(probe),"path":[],"rank":route_rank(probe,door,start_hp,start_lives)}]
	var result: Array = []
	var actions = []
	for dir in [-1,0,1]:
		for jump in [false,true]:
			for action in [false,true]:
				actions.append([dir,jump,action])
	var seen: Dictionary = {}
	var best = 100000.0
	for depth in range(38):
		var next = []
		for node in beam:
			for a in actions:
				probe_restore(probe,node.s)
				var keys = [a[0]<0,a[0]>0,a[1],a[2],false,false]
				var count = 0
				var valid = true
				for f in range(7):
					probe.tick(1.0/60.0,keys)
					count += 1
					if probe.reset_requested or probe.lives<start_lives or not probe.dialogue_lines.is_empty() or probe.stage_index!=g.stage_index:
						valid = false
						break
					var p: Vector2 = probe.pos
					if p.distance_to(door)<=15.0:
						result = node.path.duplicate(true)
						result.append([a[0],int(a[1]),int(a[2]),count])
						break
				if not result.is_empty():
					break
				if not valid or absf(probe.pos.x-door.x)>180:
					continue
				var rank = route_rank(probe,door,start_hp,start_lives)
				best = minf(best,rank)
				var key = "%d:%d:%d:%d:%d:%d:%d:%d:%d"%[roundi(probe.pos.x/7),roundi(probe.pos.y/7),roundi(probe.velocity.x/45),roundi(probe.velocity.y/65),int(probe.grounded),int(probe.carrying),int(probe.prev_jump),int(probe.prev_action),int(probe.hp)]
				if seen.has(key) and int(seen[key])<depth-2:
					continue
				seen[key]=depth
				var path = node.path.duplicate(true)
				path.append([a[0],int(a[1]),int(a[2]),count])
				next.append({"s":Q.capture(probe),"path":path,"rank":rank})
			if not result.is_empty():
				break
		if not result.is_empty():
			break
		next.sort_custom(func(a,b):return float(a.rank)<float(b.rank))
		beam=[]
		var diversity: Dictionary = {}
		for node in next:
			var p: Vector2 = node.s.fields.pos
			var key = "%d:%d:%d:%d"%[roundi(p.x/10),roundi(p.y/10),roundi(float(node.s.fields.velocity.y)/90),int(node.s.fields.prev_jump)]
			if diversity.has(key):
				continue
			diversity[key]=true
			beam.append(node)
			if beam.size()>=16:
				break
		if beam.is_empty():
			break
	probe.free()
	if result.is_empty():
		print("SECRET SEARCH NO PATH stage=",g.stage_index+1," start=",g.pos," door=",door," best=",best)
	return result


func play_secret_detour(g, route: Array) -> bool:
	for command in route:
		var keys = []
		if command[0]<0: keys.append(KEY_LEFT)
		if command[0]>0: keys.append(KEY_RIGHT)
		if command[1]!=0: keys.append(KEY_SPACE)
		if command[2]!=0: keys.append(KEY_X)
		set_keys(keys)
		for _i in range(int(command[3])):
			g._physics_process(1.0/60.0)
			if g.reset_requested:
				return false
	return true


func replay_stage(g, route_path: String, expected_rooms: int, secret_stage: int) -> bool:
	var replay_fixture = JSON.parse_string(FileAccess.get_file_as_string(route_path))
	if not replay_fixture is Dictionary:
		push_error("Could not read stage replay " + route_path)
		return false
	var stage_index = int(g.stage_index)
	var frame = 0
	var visits: Array = []
	var losses: Array = []
	var secret_attempts = 0
	var last_secret_attempt = -100
	for command in replay_fixture.commands:
		var keys = []
		if command[0]<0: keys.append(KEY_LEFT)
		if command[0]>0: keys.append(KEY_RIGHT)
		if command[1]!=0: keys.append(KEY_SPACE)
		if command[2]!=0: keys.append(KEY_X)
		if command[2]==2: keys.append(KEY_UP)
		if command[3]!=0: keys.append(KEY_DOWN)
		set_keys(keys)
		for _i in range(int(replay_fixture.ticks_per_command)):
			var before: Vector2 = g.pos
			var hp = g.hp
			var lives = g.lives
			g._physics_process(1.0/60.0)
			frame += 1
			if g.reset_requested:
				push_error("Game over on stage %d, frame %d" % [stage_index+1,frame])
				return false
			var secret_frame = {0:423,2:402,4:207,5:609}.get(stage_index,-1)
			if stage_index == secret_stage and frame == int(secret_frame):
				return verify_secret(g,stage_index)
			if stage_index==secret_stage and secret_frame<0 and not g.doors.is_empty():
				var door: Vector2 = g.doors[0]["p"]
				if g.pos.distance_to(door)<=15:
					print("SECRET_ROUTE ",JSON.stringify({"stage":stage_index+1,"frame":frame,"commands":[]}))
					return verify_secret(g,stage_index)
				if secret_attempts<3 and frame-last_secret_attempt>40 and g.pos.x>=door.x-105 and g.pos.x<=door.x+40:
					secret_attempts+=1
					last_secret_attempt=frame
					var detour = discover_door_route(g,door)
					if not detour.is_empty():
						print("SECRET_ROUTE ",JSON.stringify({"stage":stage_index+1,"frame":frame,"commands":detour}))
						return play_secret_detour(g,detour) and verify_secret(g,stage_index)
			var respawned = (g.hp<hp or g.lives<lives) and g.pos==g.checkpoint
			if absf(g.pos.x-before.x)>8 and not respawned:
				push_error("Unexpected horizontal displacement on stage %s, frame %s" % [stage_index+1,frame])
				return false
			var screen = floori(g.pos.x/256)+1
			if screen not in visits:
				visits.append(screen)
			if g.hp<hp or g.lives<lives:
				losses.append([frame,g.pos.x,g.hp,g.lives])
			if not g.dialogue_lines.is_empty() and g.dialogue_next:
				if stage_index == secret_stage:
					push_error("Secret input is missing for stage %d" % (stage_index+1))
					return false
				print("Exit stage=",stage_index+1," frame=",frame," visits=",visits," lives=",g.lives," losses=",losses," score=",g.score)
				var boss_defeated = g.boss.is_empty() or int(g.boss["hp"])==0
				if visits.size()==expected_rooms and g.lives>0 and boss_defeated and advance_dialogue(g):
					if stage_index == 11:
						return g.finished and int(g.boss.get("hp",-1))==0
					if g.stage_index==stage_index+1 and g.rooms[0].screen.id=="S01":
						return finish_bonus_round(g)
				push_error("Unexpected route or story transition from stage %s" % (stage_index+1))
				return false
	push_error("Keyboard route did not reach exit at frame %s, x=%s" % [frame,g.pos.x])
	return false

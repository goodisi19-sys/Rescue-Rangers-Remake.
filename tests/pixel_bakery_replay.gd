extends SceneTree

const GAME = preload("res://pixel/campaign.tscn")
const ROUTE_PATH = "res://tests/pixel_bakery_inputs.json"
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

func run() -> void:
	var g = GAME.instantiate()
	g.save_path = "user://golden_move_bakery_replay_test.cfg"
	DirAccess.remove_absolute(g.save_path)
	root.add_child(g)
	g.set_physics_process(false)
	key_event(KEY_ENTER,true)
	key_event(KEY_ENTER,false)
	if g.menu or not advance_dialogue(g):
		push_error("Could not start campaign by keyboard")
		quit(1)
		return
	var replay_fixture = JSON.parse_string(FileAccess.get_file_as_string(ROUTE_PATH))
	if not replay_fixture is Dictionary:
		push_error("Could not read Bakery replay")
		quit(1)
		return
	for _i in range(60):
		set_keys([])
		g._physics_process(1.0/60.0)
	# Start the recorded run from the initial game state after the idle control.
	if g.stage_index != 0 or g.pos.x > 60:
		push_error("Bakery moved forward without player input")
		quit(1)
		return
	key_event(KEY_ESCAPE,true)
	key_event(KEY_ESCAPE,false)
	g.queue_free()
	await process_frame
	g = GAME.instantiate()
	g.save_path = "user://golden_move_bakery_replay_test.cfg"
	root.add_child(g)
	g.set_physics_process(false)
	key_event(KEY_ENTER,true)
	key_event(KEY_ENTER,false)
	if g.menu or not advance_dialogue(g):
		push_error("Could not start recorded Bakery run")
		quit(1)
		return
	var frame = 0
	var visits: Array = []
	var losses: Array = []
	for command in replay_fixture.commands:
		var keys = []
		if command[0]<0: keys.append(KEY_LEFT)
		if command[0]>0: keys.append(KEY_RIGHT)
		if command[1]!=0: keys.append(KEY_SPACE)
		if command[2]!=0: keys.append(KEY_X)
		if command[3]!=0: keys.append(KEY_DOWN)
		set_keys(keys)
		for _i in range(int(replay_fixture.ticks_per_command)):
			var hp = g.hp
			var lives = g.lives
			g._physics_process(1.0/60.0)
			frame += 1
			var screen = floori(g.pos.x/256)+1
			if screen not in visits:
				visits.append(screen)
			if g.hp<hp or g.lives<lives:
				losses.append([frame,g.pos.x,g.hp,g.lives])
			if not g.dialogue_lines.is_empty() and g.dialogue_next:
				print("Bakery exit frame=",frame," visits=",visits," lives=",g.lives," losses=",losses," score=",g.score)
				if visits.size()==9 and g.lives==3 and advance_dialogue(g) and g.stage_index==1 and g.rooms[0].screen.id=="S01":
					print("Cellar loaded via keyboard dialogue advance, spawn=",g.pos)
					set_keys([])
					DirAccess.remove_absolute(g.save_path)
					quit(0)
				else:
					push_error("Cellar did not load from the Bakery story")
					quit(1)
				return
	push_error("Keyboard route did not reach exit at frame %s, x=%s" % [frame,g.pos.x])
	quit(1)

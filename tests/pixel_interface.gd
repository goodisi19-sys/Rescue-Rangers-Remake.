extends SceneTree
const GAME = preload("res://pixel/campaign.tscn")
const Q = preload("res://pixel/quick_state.gd")
var fails = 0
var checks = 0
func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		fails += 1
		push_error("INTERFACE FAIL: "+label)
	else:
		print("INTERFACE PASS: "+label)
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var g = GAME.instantiate()
	g.save_path = "user://interface_test_progress.cfg"
	g.quick_path = "user://interface_test_quick.sav"
	g.controls_path = "user://interface_test_controls.cfg"
	for path in [g.save_path,g.quick_path,g.controls_path]:
		DirAccess.remove_absolute(path)
	root.add_child(g)
	await process_frame
	g.set_physics_process(false)
	g.menu = false
	g.load_stage(2)
	g.pos = Vector2(g.boss["arena"]+35,170)
	g.velocity = Vector2(65,-90)
	g.grounded = false
	g.hp = 2
	g.lives = 2
	g.carrying = true
	g.rr_count = 37
	g.boss["active"] = true
	g.boss["hp"] = 2
	g.boss["phase_time"] = 0.61
	g.elapsed = 23.45
	g.add_shot(g.pos+Vector2(40,0),Vector2(-20,5),"rock")
	g.open_settings()
	check(g.settings_open,"menu opens over live game")
	var snap = Q.capture(g)
	g.tick(0.1,[false,true,false,false,false,false])
	check(g.pos==snap.fields.pos and g.elapsed==snap.fields.elapsed,"menu freezes simulation")
	g.activate_setting(1)
	check(FileAccess.file_exists(g.quick_path),"quick save creates slot")
	g.load_stage(4)
	g.score = 9999
	g.activate_setting(2)
	check(g.stage_index==2 and Q.capture(g)==snap,"quick load restores exact boss, projectiles, position, velocity, health and rewards")
	check(not g.settings_open and not g.pause_in_game,"load resumes play")
	g.load_stage(0)
	g.pos = Vector2(g.doors[0]["p"])
	g.enter_door()
	var secret = Q.capture(g)
	check(not g.bonus_id.is_empty() and not g.main_snapshot.is_empty(),"secret fixture has return state")
	check(Q.write(g,g.quick_path),"overwrite slot atomically")
	g.load_stage(3)
	check(Q.read(g,g.quick_path) and Q.capture(g)==secret,"secret room and return snapshot restored")
	g.load_stage(1)
	g.bonus_round.begin()
	g.bonus_round.clock = 3.2
	g.bonus_round.holding = true
	g.bonus_round.ball_x = 430.0
	var bonus = Q.capture(g)
	check(Q.write(g,g.quick_path),"save during bonus round")
	g.load_stage(7)
	check(Q.read(g,g.quick_path) and Q.capture(g)==bonus,"bonus round exact restore")
	g.load_stage(1)
	g.begin_dialogue("intro",false)
	g.advance_dialogue()
	var dialog = Q.capture(g)
	check(Q.write(g,g.quick_path),"save during dialogue")
	g.load_stage(2)
	check(Q.read(g,g.quick_path) and Q.capture(g)==dialog,"dialogue progress restored")
	g.menu = true
	g.load_stage(7)
	g.activate_menu(4)
	check(not g.menu and Q.capture(g)==dialog,"main menu quick load restores saved moment")
	var bad = FileAccess.open(g.quick_path,FileAccess.WRITE)
	bad.store_var({"version":999})
	bad.close()
	check(not Q.read(g,g.quick_path) and Q.capture(g)==dialog,"incompatible slot rejected without mutation")
	g.dialogue_lines.clear()
	g.open_settings()
	g.activate_setting(5)
	check(g.editing and not g.settings_open,"layout editor opened")
	check(g.buttons.size()==9 and g.radii.size()==9,"all nine controls editable")
	g.selected_button = 8
	var t = InputEventScreenTouch.new()
	t.index = 9
	t.position = g.buttons[8]
	t.pressed = true
	g._input(t)
	var drag = InputEventScreenDrag.new()
	drag.index = 9
	drag.position = Vector2(850,200)
	g._input(drag)
	check(g.buttons[8]==Vector2(850,200),"menu key dragged by touch")
	g.ui_click(Vector2(318,85))
	check(g.radii[8]>g.DEFAULT_RADII[8],"individual radius adjusted")
	g.ui_click(Vector2(400,85))
	check(g.alphas[8]>g.DEFAULT_ALPHA[8],"individual opacity adjusted")
	g.finish_layout()
	var expected = g.buttons.duplicate()
	g.buttons = g.DEFAULT_BUTTONS.duplicate()
	g.load_controls()
	check(g.buttons==expected,"layout restored from disk")
	check(g.radii[8]>g.DEFAULT_RADII[8] and g.alphas[8]>g.DEFAULT_ALPHA[8],"individual size and opacity restored from disk")
	g.reset_controls()
	check(g.buttons==g.DEFAULT_BUTTONS and g.radii==g.DEFAULT_RADII,"reset to default")
	g.screen_mode = 1
	g.apply_screen_mode()
	check(g.get_window().content_scale_aspect==Window.CONTENT_SCALE_ASPECT_KEEP,"fit preserves aspect")
	g.screen_mode = 0
	g.apply_screen_mode()
	check(g.get_window().content_scale_aspect==Window.CONTENT_SCALE_ASPECT_IGNORE,"auto fills display")
	g.touch_mode=2
	check(not g.touch_visible(),"manual hide touch controls")
	g.touch_mode=1
	g.pad_active=true
	check(g.touch_visible(),"manual show even with gamepad")
	g.save_controls()
	g.screen_mode=2
	g.touch_mode=0
	g.load_controls()
	check(g.screen_mode==0 and g.touch_mode==1,"screen and touch settings persist")
	for path in [g.save_path,g.quick_path,g.controls_path]:
		DirAccess.remove_absolute(path)
	print("INTERFACE TESTS ","PASSED" if fails==0 else "FAILED",": ",checks)
	quit(0 if fails==0 else 1)

extends SceneTree
const GAME = preload("res://pixel/campaign.tscn")
var failed = 0
var checks = 0
func check(ok: bool,label: String) -> void:
	checks += 1
	if not ok:
		failed += 1
		push_error("AUTHENTICITY FAIL: "+label)
	else:
		print("AUTHENTICITY PASS: "+label)
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var g = GAME.instantiate()
	root.add_child(g)
	await process_frame
	g.set_physics_process(false)
	g.menu=false
	g.load_stage(0)
	check(g.CRATE_ART.get_size()==Vector2(32,32),"compact 16px crate atlas")
	check(g.MONTY_ROOM_CUE==0x03 and g.BONUS_ROUND_CUE==0x10 and g.BONUS_ROOM_CUE==0x1c,"observed stock scene commands")
	for i in range(12):
		g.load_stage(i)
		check(g.desired_music_cue()==g.STAGE_CUES[i],"stage cue "+str(i+1))
		g.load_stage(i,"B01")
		check(g.desired_music_cue()==(0x03 if g.monty_pos!=Vector2.INF else 0x1c),"special room cue "+str(i+1))
		g.bonus_round.begin()
		check(g.desired_music_cue()==0x10,"intermission cue "+str(i+1))
	g.load_stage(0)
	g.pos=Vector2(g.crates[0]["p"])+Vector2(0,7)
	g.use_crate(false)
	check(g.pending_sfx==0x52,"real crate pickup emits original cue")
	g.pending_sfx=0
	g.use_crate(false)
	check(g.pending_sfx==0x24,"real throw emits original cue")
	g.pending_sfx=0
	g.hp=3
	g.immunity=0
	g.damage()
	check(g.pending_sfx==0x25,"accepted damage cue")
	g.pending_sfx=0
	g.damage()
	check(g.pending_sfx==0,"invulnerability does not repeat effect")
	g.spawn_reward(Vector2(40,40),"rr","test_sound")
	g.collect_reward(Vector2(40,40))
	check(g.pending_sfx==0x22,"reward pickup cue")
	g.emit_sfx("damage")
	g.emit_sfx("confirm")
	check(g.pending_sfx==0x25,"damage wins simultaneous event priority")
	g.pending_sfx=0
	g.load_stage(2)
	g.boss["active"]=true
	g.boss["vulnerable"]=true
	g.boss["stun"]=0.0
	g.crates.append({"p":g.boss_bounds().get_center(),"v":Vector2.ZERO,"thrown":true})
	g.tick_crates(1.0/60.0)
	check(g.pending_sfx==0x2d and g.crate_breaks.size()==1,"boss hit and crate break cue/visual")
	g.pending_sfx=0
	g.begin_dialogue("intro",false)
	g.advance_dialogue()
	check(g.pending_sfx==0x32,"dialogue confirmation cue")
	print("AUTHENTICITY TESTS ","PASSED" if failed==0 else "FAILED",": ",checks)
	quit(0 if failed==0 else 1)

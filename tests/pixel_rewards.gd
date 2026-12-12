extends SceneTree
const GAME = preload("res://pixel/campaign.tscn")
const BonusRound = preload("res://pixel/bonus_round.gd")
var failed = 0
var checks = 0
func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failed += 1
		push_error("REWARD FAIL: "+label)
	else:
		print("REWARD PASS: "+label)

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var g = GAME.instantiate()
	g.save_path = "user://reward_acceptance_test.cfg"
	DirAccess.remove_absolute(g.save_path)
	root.add_child(g)
	await process_frame
	g.set_physics_process(false)
	g.menu = false
	check(g.REWARD_ART.get_size()==Vector2(240,40),"six reward sprites imported")
	var placements = 0
	var hidden = 0
	for stage in range(12):
		g.reward_stage = -1
		g.load_stage(stage)
		var total = 0
		var stage_id = str(g.level["stage"])
		for room in g.level["screens"]:
			var plan = g.Rewards.room(stage_id,str(room["id"]))
			for item in plan["items"]:
				total += int(g.Rewards.VALUE.get(str(item[2]),0))
				placements += 1
				var row = str(room["rows"][int(item[1])])
				check(row[int(item[0])] in [".","*"],"reward cell open "+stage_id+":"+str(room["id"]))
			for key in plan["crates"]:
				total += int(g.Rewards.VALUE.get(str(plan["crates"][key]),0))
				hidden += 1
				var xy = str(key).split(":")
				check(str(room["rows"][int(xy[1])])[int(xy[0])]=="b","hidden reward has authored crate")
		check(total>=50,"stage "+stage_id+" contains at least 50 RR value")
	g.reward_stage = -1
	g.load_stage(0)
	g.hp = 2
	g.max_hp = 3
	g.spawn_reward(Vector2(40,40),"acorn","test_acorn")
	g.collect_reward(Vector2(40,40))
	check(g.hp==3,"acorn restores one heart")
	g.spawn_reward(Vector2(41,40),"acorn","test_acorn_cap")
	g.collect_reward(Vector2(41,40))
	check(g.hp==3,"acorn cannot exceed max HP")
	g.lives = 3
	g.spawn_reward(Vector2(42,40),"star","test_star")
	g.collect_reward(Vector2(42,40))
	check(g.lives==4,"star grants one life")
	g.rr_count = 0
	for k in ["rr","silver","gold"]:
		g.spawn_reward(Vector2(60,40),k,"test_"+k)
		g.collect_reward(Vector2(60,40))
	check(g.rr_count==41,"RR denominations 1/10/30")
	g.spawn_reward(Vector2(60,40),"gold","test_gold")
	check(not g.reward_items.has(Vector2(60,40)),"collected reward cannot spawn twice")
	g.badges = 2
	g.max_hp = 3
	g.rr_count = 49
	g.finish_rewards()
	check(g.badges==2 and g.max_hp==3,"49 plaques do not award badge")
	g.rr_count = 50
	g.finish_rewards()
	check(g.badges==3 and g.max_hp==4 and g.hp==4,"third badge increases heart capacity")
	g.badges = 4
	g.rr_count = 80
	g.finish_rewards()
	check(g.badges==5 and g.max_hp==5,"fifth badge unlocks five hearts; one badge per stage")
	g.reward_stage = -1
	g.load_stage(0)
	var c: Dictionary = g.crates[0]
	var rid = str(c["reward_id"])
	g.pos = Vector2(c["p"])+Vector2(0,7)
	g.use_crate(false)
	check(g.carrying,"real crate pickup")
	var found = Vector2.INF
	for p in g.reward_items:
		if g.reward_items[p]["id"]==rid:
			found = p
	check(found!=Vector2.INF,"lifting a crate reveals a collectible")
	if found!=Vector2.INF:
		g.collect_reward(found)
		g.load_stage(0)
		g.pos = Vector2(g.crates[0]["p"])+Vector2(0,7)
		g.use_crate(false)
		var dup = false
		for p in g.reward_items:
			dup = dup or g.reward_items[p]["id"]==rid
		check(not dup,"crate cannot farm collected reward after reload")
	g.load_stage(0,"B01")
	var gold_pos = Vector2.INF
	for p in g.reward_items:
		if g.reward_items[p]["kind"]=="gold":
			gold_pos=p
	check(gold_pos!=Vector2.INF,"secret gold plaque")
	if gold_pos!=Vector2.INF:
		g.collect_reward(gold_pos)
		g.load_stage(0,"")
		g.load_stage(0,"B01")
		var dup = false
		for p in g.reward_items:
			dup = dup or g.reward_items[p]["kind"]=="gold"
		check(not dup,"return to secret room does not duplicate gold")
	g.hp=4
	g.badges=5
	g.max_hp=5
	g.save_progress()
	g.saved_badges=0
	g.saved_hp=1
	g.read_progress()
	check(g.saved_badges==5 and g.saved_hp==4,"badge and HP saved")
	g.start_campaign(true)
	check(g.badges==5 and g.max_hp==5 and g.hp==4,"resume restores expanded health")
	var canonical_monty_rows: Array = []
	for stage in [1,3,5,7,9,11]:
		var secret_rows: Array = []
		for room in g.data["levels"][stage]["screens"]:
			if room["id"]=="B01":
				secret_rows=room["rows"]
		if canonical_monty_rows.is_empty():
			canonical_monty_rows=secret_rows.duplicate()
		check(secret_rows==canonical_monty_rows,"identical Monty parcel geometry "+str(stage+1))
		g.load_stage(stage,"B01")
		check(g.monty_pos!=Vector2.INF,"Monty present in optional room "+str(stage+1))
		g.max_hp=5
		g.hp=2
		g.pos=g.monty_pos
		g.tick_markers(false)
		check(g.hp==5,"Monty restores full health "+str(stage+1))
		g.hp=1
		g.load_stage(stage)
		g.load_stage(stage,"B01")
		g.pos=g.monty_pos
		g.tick_markers(false)
		check(g.hp==1,"Monty is not farmable on repeat visits "+str(stage+1))
	# From the actual authored secret spawn, walk and jump up the parcels.
	g.reward_stage=-1
	g.load_stage(1,"B01")
	g.hp=1
	g.max_hp=3
	var still = [false,false,false,false,false,false]
	for i in range(10):
		g.tick(1.0/60.0,still)
	# Hold A through the apex and walk on each landed step. Position is
	# observed only to release the ordinary direction control.
	for target_x in [115.0,190.0]:
		for i in range(100):
			var right = g.pos.x<target_x-5.0
			g.tick(1.0/60.0,[false,right,i<42,false,false,false])
		print("MONTY ROUTE step ",target_x," actual ",g.pos," hp=",g.hp)
	check(g.hp==3,"ordinary controller approach reaches Monty and heals at "+str(g.pos))
	g.load_stage(0)
	g.hp=3
	g.max_hp=3
	g.badges=0
	# Stage-independent cue routing for the two special room types.
	g.menu = false
	g.finished = false
	for stage in range(12):
		g.load_stage(stage)
		var stage_music = g.desired_music_cue()
		check(stage_music == g.STAGE_CUES[stage],"stage music uses its authored cue "+str(stage+1))
		g.load_stage(stage,"B01")
		if g.monty_pos != Vector2.INF:
			check(g.desired_music_cue()==g.MONTY_ROOM_CUE,"Monty room cue "+str(stage+1))
		g.bonus_round.begin()
		check(g.desired_music_cue()==g.BONUS_ROUND_CUE,"original between-stage cue 10 "+str(stage+1))
		g.bonus_round.active = false
		g.load_stage(stage)
		check(g.desired_music_cue()==stage_music,"stage cue resumes "+str(stage+1))
	g.load_stage(0)
	# Actual controller step tests for the one-shot bonus round.
	var neutral = [false,false,false,false,false,false]
	var action = [false,false,false,true,false,false]
	var left = [true,false,false,false,false,false]
	g.menu = false
	g.finished = false
	g.bonus_round.begin()
	g.tick(1.0/60.0,neutral)
	g.tick(1.0/60.0,action)
	check(g.bonus_round.holding,"bonus ball picked up with normal action")
	g.tick(1.0/60.0,neutral)
	g.tick(1.0/60.0,action)
	check(g.bonus_round.flying and not g.bonus_round.holding,"bonus ball thrown with second action")
	for i in range(150):
		g.tick(1.0/60.0,neutral)
	check(not g.bonus_round.active,"one throw returns to next stage")
	g.bonus_round.begin()
	g.tick(1.0/60.0,neutral)
	var origin = g.bonus_round.x
	for i in range(12):
		g.tick(1.0/60.0,left)
	check(g.bonus_round.x<origin-20,"bonus character moves under regular controls")
	for i in range(720):
		g.tick(1.0/60.0,neutral)
	check(not g.bonus_round.active,"bonus countdown expires safely")
	# Aim a real throw at the moving +2 target, using only controller input.
	g.lives=3
	g.bonus_round.begin()
	g.tick(1.0/60.0,neutral)
	g.tick(1.0/60.0,action)
	# Throw as target two approaches the swept ball line.
	for i in range(540):
		g.tick(1.0/60.0,neutral)
		var future = g.bonus_round.clock+(BonusRound.FLOOR_Y-58.0-BonusRound.TARGET_Y)/410.0
		var target = BonusRound.LEFT+fposmod(296.0+future*145.0,BonusRound.RIGHT-BonusRound.LEFT)
		if absf(target-g.bonus_round.x)<12:
			break
	g.tick(1.0/60.0,action)
	for i in range(150):
		g.tick(1.0/60.0,neutral)
	check(g.lives==5,"timed ordinary throw wins two lives")
	g.load_stage(0)
	g.pos = g.exits[0]
	g.grounded = true
	g.tick_markers(true)
	while not g.dialogue_lines.is_empty():
		g.advance_dialogue()
	check(g.stage_index==1 and g.bonus_round.active,"real stage exit opens bonus round")
	g.tick(1.0/60.0,neutral)
	g.tick(1.0/60.0,[false,false,false,false,true,false])
	for i in range(100):
		g.tick(1.0/60.0,neutral)
	check(not g.bonus_round.active and g.stage_index==1,"up skips and resumes next stage")
	DirAccess.remove_absolute(g.save_path)
	print("REWARD TESTS ", "PASSED" if failed==0 else "FAILED", ": ",checks," checks; ",placements," placed, ",hidden," hidden")
	quit(0 if failed==0 else 1)

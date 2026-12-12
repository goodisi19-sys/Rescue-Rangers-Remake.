extends Node2D
# Native pixel campaign. Gameplay coordinates are authored 16-pixel cells,
# rendering is 2x nearest-neighbour; no emulator or ROM runs in the app.
const Data = preload("res://pixel/campaign_data.gd")
const OriginalHero = preload("res://pixel/original_hero.gd")
const Dialogue = preload("res://pixel/dialogue_ru.gd")
const EXIT_DIALOGUE = {0:"bakery_trail",1:"cellar_exit",2:"mole_defeated",3:"sewer_exit",4:"station_exit",5:"zipper_rescue",6:"scrapyard_exit",7:"assembly_exit",8:"robot_defeated",9:"tower_exit",10:"airship_exit",11:"finale"}
# Stage-local artwork; only the active atlas is retained by the scene.
const STAGE_ART_PATHS = ["res://pixel/art/deluxe_1-1.svg","res://pixel/art/cellar_deluxe.svg","res://pixel/art/deluxe_2-1.svg","res://pixel/art/deluxe_2-2.svg","res://pixel/art/deluxe_3-1.svg","res://pixel/art/deluxe_3-2.svg","res://pixel/art/deluxe_4-1.svg","res://pixel/art/deluxe_4-2.svg","res://pixel/art/deluxe_5-1.svg","res://pixel/art/deluxe_5-2.svg","res://pixel/art/deluxe_6-1.svg","res://pixel/art/deluxe_6-2.svg"]
var stage_art: Texture2D
var loaded_art_stage = -1
const OBJECT_ART = preload("res://pixel/art/objects.svg")
const Rewards = preload("res://pixel/reward_rules.gd")
const BonusRound = preload("res://pixel/bonus_round.gd")
const REWARD_ART = preload("res://pixel/art/rewards.svg")
const CRATE_ART = preload("res://pixel/art/crate_pal_style.svg")
const ActionSound = preload("res://pixel/action_sound.gd")
const MONTY_ART = preload("res://pixel/art/monty.svg")
const ENEMY_ART = preload("res://pixel/art/enemy_deluxe.svg")
const BOSS_ART = preload("res://pixel/art/boss_deluxe.svg")
const ACTOR_FRAMES = 6
# 2x texture atlas, independent of the NES CHR budget. Map collision remains unchanged.
const CELLAR_ART = preload("res://pixel/art/cellar_deluxe.svg")
const VIEW_W = 480.0
const WORLD_H = 240.0
const CELL = 16
const SPEED = 96.0
const GRAVITY = 760.0
const JUMP = -286.0
var save_path = "user://golden_move.cfg"
var controls_path = "user://golden_move_controls.cfg"
var quick_path = "user://golden_move_quick_v1.sav"
const QuickState = preload("res://pixel/quick_state.gd")
const DEFAULT_BUTTONS = [Vector2(72,450),Vector2(163,450),Vector2(883,430),Vector2(793,471),Vector2(116,367),Vector2(116,508),Vector2(748,27),Vector2(824,27),Vector2(919,27)]
const DEFAULT_RADII = [39.0,39.0,41.0,41.0,29.0,27.0,22.0,22.0,22.0]
const DEFAULT_ALPHA = [0.42,0.42,0.42,0.42,0.38,0.38,0.60,0.60,0.60]
const SCREEN_NAMES = ["Авто","Вписать 16:9","Растянуть"]
const TOUCH_NAMES = ["Авто","Всегда","Скрыть"]
const ACTOR_ROOMS = [[0,1,3],[2,5],[2,6],[1,3,7],[3,5],[1,2,6],[2,6],[2,1,3,7],[1,3,5],[1,3,5],[2,5,7],[1,7,2]]
const BOSS_ROOMS = {2:8,5:8,8:7,11:8}
const BOSS_NAMES = {"mole":"Крот","mepps":"Меппс","robo_cat":"Робо-кот","fat_cat":"Толстопуз"}
const BOSS_SPRITES = {"mole":0,"mepps":1,"robo_cat":2,"fat_cat":3}
var data: Dictionary = Data.load_data()
var hero_texture: ImageTexture
var font: Font
var stage_index = 0
var level: Dictionary = {}
var rooms: Array = []
var bonus_id = ""
var main_snapshot: Dictionary = {}
var blocks: Array[Rect2] = []
var ledges: Array[Rect2] = []
var pits: Array[Rect2] = []
var crates: Array[Dictionary] = []
var enemies: Array[Dictionary] = []
var bonuses: Array[Vector2] = []
var reward_items: Dictionary = {}
var monty_pos = Vector2.INF
var collected_rewards: Dictionary = {}
var reward_stage = -1
var rr_count = 0
var badges = 0
var max_hp = 3
var saved_badges = 0
var saved_hp = 3
var reward_summary: Dictionary = {}
var reward_summary_time = 0.0
var bonus_round = BonusRound.new()
var pending_bonus_round = false
var doors: Array[Dictionary] = []
var checkpoints: Array[Vector2] = []
var exits: Array[Vector2] = []
var mechanisms: Array[Dictionary] = []
var boss: Dictionary = {}
var shots: Array[Dictionary] = []
var reset_requested = false
var pause_in_game = false
var menu_notice = ""
var menu_index = 0
var music_bridge = null
var music_checked = false
var music_poll = 0.0
var music_cue = -1
var pending_sfx = 0
var crate_breaks: Array[Dictionary] = []
var app_focused = true
# Approved stock-only PAL area assignments, in authored stage order.
const STAGE_CUES = [3,7,8,4,11,5,7,6,9,6,5,12]
const BONUS_ROUND_CUE = 0x10 # original state 6, after stage results
const BONUS_ROOM_CUE = 0x1c # stock co-op/optional-room family
const MONTY_ROOM_CUE = 0x03 # original stock gift-box room, route slot 3
const FIGHT_CUES = {2:0x1e,5:0x1e,8:0x0e,11:0x1f}
var used_checkpoints: Dictionary = {}
var gate_x = INF
var world_width = 256.0
var pos = Vector2(24,208)
var velocity = Vector2.ZERO
var checkpoint = Vector2(24,208)
var grounded = false
var facing = 1
var coyote = 0.0
var jump_buffer = 0.0
var hp = 3
var lives = 3
var score = 0
var immunity = 0.0
var carrying = false
var cover = false
var dale = false
var camera_x = 0.0
var elapsed = 0.0
var prev_jump = false
var prev_action = false
var prev_up = false
var menu = true
var finished = false
var editing = false
var buttons: Array = DEFAULT_BUTTONS.duplicate()
var radii: Array = DEFAULT_RADII.duplicate()
var alphas: Array = DEFAULT_ALPHA.duplicate()
var screen_mode = 0
var touch_mode = 0
var settings_open = false
var settings_index = 0
var settings_notice = ""
var quick_only = false
var was_paused = false
var mouse_drag = false
var selected_button = 0
var fingers: Dictionary = {}
var drag: Dictionary = {}
var pad_active = false
var saved_stage = 0
var saved_score = 0
var saved_lives = 3
var has_save = false
var checkpoint_flash = 0.0
var message = ""
var message_time = 0.0
var dialogue_lines: Array = []
var dialogue_index = 0
var dialogue_next = false
var dialogue_pressed = false
var shown_final_intro = false

func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	font = ThemeDB.fallback_font
	hero_texture = OriginalHero.texture()
	load_controls()
	apply_screen_mode()
	read_progress()
	load_stage(0)

func read_progress() -> void:
	var cfg = ConfigFile.new()
	if cfg.load(save_path) == OK:
		saved_stage = clampi(int(cfg.get_value("campaign","stage",0)),0,11)
		saved_score = maxi(0,int(cfg.get_value("campaign","score",0)))
		saved_lives = clampi(int(cfg.get_value("campaign","lives",3)),1,9)
		saved_badges = clampi(int(cfg.get_value("campaign","badges",0)),0,12)
		saved_hp = clampi(int(cfg.get_value("campaign","hp",3)),1,Rewards.max_health(saved_badges))
		dale = bool(cfg.get_value("campaign","dale",false))
		has_save = true

func save_progress() -> void:
	var cfg = ConfigFile.new()
	cfg.set_value("campaign","stage",stage_index)
	cfg.set_value("campaign","score",score)
	cfg.set_value("campaign","lives",lives)
	cfg.set_value("campaign","dale",dale)
	cfg.set_value("campaign","badges",badges)
	cfg.set_value("campaign","hp",hp)
	cfg.save(save_path)
	has_save = true
	saved_stage = stage_index
	saved_score = score
	saved_lives = lives
	saved_badges = badges
	saved_hp = hp

func start_campaign(resume: bool) -> void:
	settings_open = false
	editing = false
	menu = false
	finished = false
	pause_in_game = false
	dialogue_lines.clear()
	score = saved_score if resume and has_save else 0
	lives = saved_lives if resume and has_save else 3
	badges = saved_badges if resume and has_save else 0
	max_hp = Rewards.max_health(badges)
	hp = saved_hp if resume and has_save else max_hp
	reward_stage = -1
	reward_summary.clear()
	reward_summary_time = 0.0
	bonus_round.active = false
	pending_bonus_round = false
	main_snapshot.clear()
	load_stage(saved_stage if resume and has_save else 0)
	save_progress()
	if not resume:
		begin_dialogue("intro",false)

func art_offset(index: int) -> int:
	var result = 0
	for i in range(index):
		result += data["levels"][i]["screens"].size()
	return result

func load_stage(index: int, optional_id: String = "", spawn_override: Vector2 = Vector2(-1,-1)) -> void:
	bonus_round.active = false
	crate_breaks.clear()
	pending_sfx = 0
	stage_index = clampi(index,0,11)
	if reward_stage != stage_index:
		reward_stage = stage_index
		rr_count = 0
		collected_rewards.clear()
	if loaded_art_stage != stage_index or stage_art == null:
		stage_art = CELLAR_ART if stage_index == 1 else load(STAGE_ART_PATHS[stage_index]) as Texture2D
		loaded_art_stage = stage_index
		assert(stage_art != null and stage_art.get_size() == Vector2(2048,1440), "Stage atlas missing or wrong size")
	reset_requested = false
	shots.clear()
	used_checkpoints.clear()
	level = data["levels"][stage_index]
	bonus_id = optional_id
	shown_final_intro = false
	rooms = []
	blocks = []
	ledges = []
	pits = []
	crates = []
	enemies = []
	bonuses = []
	reward_items.clear()
	monty_pos = Vector2.INF
	doors = []
	checkpoints = []
	exits = []
	mechanisms = []
	boss = {}
	gate_x = INF
	elapsed = 0.0
	velocity = Vector2.ZERO
	grounded = false
	carrying = false
	cover = false
	coyote = 0.0
	jump_buffer = 0.0
	prev_jump = false
	prev_action = false
	prev_up = false
	immunity = 0.0
	var spawn = Vector2(24,208)
	var base = art_offset(stage_index)
	var all_screens: Array = level["screens"]
	for i in range(all_screens.size()):
		var screen: Dictionary = all_screens[i]
		var is_bonus = str(screen["role"]) == "bonus"
		if (optional_id.is_empty() and is_bonus) or (not optional_id.is_empty() and str(screen["id"]) != optional_id):
			continue
		var offset = rooms.size() * 256
		rooms.append({"screen":screen,"art":base+i,"offset":offset,"original_index":i})
		var rows: Array = screen["rows"]
		var reward_plan = Rewards.room(str(level["stage"]),str(screen["id"]))
		for y in range(rows.size()):
			var row = str(rows[y])
			for x in range(row.length()):
				var cell = row.substr(x,1)
				var tile = Vector2(offset+x*16,y*16)
				var foot = tile + Vector2(8,16)
				match cell:
					"#": blocks.append(Rect2(tile,Vector2(16,16)))
					"=": ledges.append(Rect2(tile,Vector2(16,6)))
					"~": pits.append(Rect2(tile,Vector2(16,16)))
					"P": spawn = foot
					"b":
						var hidden = str(reward_plan["crates"].get("%d:%d"%[x,y],""))
						var rid = "crate:%s:%d:%d"%[screen["id"],x,y]
						crates.append({"p":foot-Vector2(0,7),"v":Vector2.ZERO,"thrown":false,"reward":hidden,"reward_id":rid})
					"e": enemies.append({"p":foot,"home":foot,"dir":-1,"kind":(stage_index+x+y)%4,"phase":float(x)*0.43,"fire":1.0+float(x%3)*0.4,"warning":false})
					"C": checkpoints.append(foot)
					"D":
						doors.append({"p":foot,"room":str(screen["id"])})
						if is_bonus:
							spawn = foot + Vector2(15,0)
					"X": exits.append(foot)
		for item in reward_plan["items"]:
			var item_pos = Vector2(offset+int(item[0])*16+8,int(item[1])*16+8)
			spawn_reward(item_pos,str(item[2]),"item:%s:%d:%d"%[screen["id"],item[0],item[1]])
	if optional_id=="B01" and Rewards.MONTY.has(str(level["stage"])):
		var coords = Rewards.MONTY[str(level["stage"])]
		monty_pos = Vector2(coords[0],coords[1])
	world_width = float(maxi(1,rooms.size())*256)
	for e in enemies:
		var p: Vector2 = e["p"]
		var y = surface_at(p.x,p.y-2)
		if y < 232:
			p.y = y
			e["p"] = p
			e["home"] = p
	for crate in crates:
		var p: Vector2 = crate["p"]
		var y = surface_at(p.x,p.y+5)
		if y < 232:
			p.y = y-7
			crate["p"] = p
	if optional_id.is_empty():
		load_mechanisms()
		load_marker_hazards()
		load_boss()
	pos = spawn_override if spawn_override.x >= 0 else spawn
	checkpoint = pos
	camera_x = clampf(pos.x-VIEW_W*0.42,0,maxf(0,world_width-VIEW_W))
	queue_redraw()

func surface_at(x: float, y: float) -> float:
	var best = 232.0
	for b in blocks:
		if x >= b.position.x and x < b.end.x and b.position.y >= y-2:
			best = minf(best,b.position.y)
	for b in ledges:
		if x >= b.position.x and x < b.end.x and b.position.y >= y-2:
			best = minf(best,b.position.y)
	return best

func load_mechanisms() -> void:
	var records: Array = data["actors"]["stages"].get(str(level["stage"]),[])
	for i in range(records.size()):
		var rec: Dictionary = records[i]
		var room_no = mini(int(ACTOR_ROOMS[stage_index][i]),rooms.size()-1)
		var c: Array = rec["cell"]
		var params: Array = rec["params"]
		var kind = str(rec["behavior"])
		var origin = Vector2(room_no*256+float(c[0])*16,float(c[1])*16)
		var size = Vector2(16,16)
		var top = surface_at(origin.x+8,origin.y)
		match kind:
			"moving_platform":
				size = Vector2(32,6)
				origin.y = minf(origin.y,top-12)
			"conveyor":
				size = Vector2(48,6)
				origin.y = top-6
			"wind_gust": size = Vector2(48,64)
			"press": size = Vector2(20,40)
			"rising_water":
				size = Vector2(48,18)
				origin.y = minf(top-18,204)
			"magnetic_crane":
				size = Vector2(24,16)
				origin.y = minf(origin.y,156)
			"gear":
				size = Vector2(20,20)
				origin.y = minf(origin.y,top-20)
			_:
				origin.y = minf(origin.y,top-16)
		mechanisms.append({"kind":kind,"base":origin,"rect":Rect2(origin,size),"params":params,"active":false,"warning":false,"index":i})
	# Place the belt on solid floor, not under it; every rect is also visible.
	if stage_index == 0:
		# Additional decorative and usable lift in the mixing room.
		mechanisms.append({"kind":"moving_platform","base":Vector2(5*256+192,166),"rect":Rect2(5*256+192,166,32,6),"params":[1,0,24],"active":true,"warning":false,"index":4})

# Turn authored warning markers into visible timed obstacles.
func load_marker_hazards() -> void:
	var types = ["steam_valve","electric_trap","wind_gust","steam_valve","electric_trap","wind_gust","press","press","electric_trap","gear","wind_gust","steam_valve"]
	for room in rooms:
		var rows: Array = room["screen"]["rows"]
		for y in range(rows.size()):
			var row = str(rows[y])
			for x in range(row.length()):
				if row.substr(x,1)!="!":
					continue
				var origin = Vector2(float(room["offset"])+x*16,y*16)
				var duplicate = false
				for m in mechanisms:
					if Vector2(m["base"]).distance_to(origin)<32:
						duplicate = true
						break
				if duplicate:
					continue
				var kind = str(types[stage_index])
				var size = Vector2(16,16)
				var params = [96,24,32]
				if kind=="wind_gust":
					size = Vector2(36,48)
					params = [128,40,0]
				elif kind=="gear":
					size = Vector2(20,20)
				elif kind=="press":
					size = Vector2(20,24)
				mechanisms.append({"kind":kind,"base":origin,"rect":Rect2(origin,size),"params":params,"active":false,"warning":false,"index":mechanisms.size()})

func load_boss() -> void:
	var rec: Dictionary = data["actors"]["bosses"].get(str(level["stage"]),{})
	if rec.is_empty():
		return
	var room_no = int(BOSS_ROOMS.get(stage_index,rooms.size()-2))
	var arena_left = float(room_no*256)
	var x = arena_left+float(rec["cell"][0])*16+8
	var foot = surface_at(x,float(rec["cell"][1])*16)
	if foot >= 232:
		foot = 208
	var p = Vector2(x,foot)
	boss = {"kind":str(rec["boss"]),"hp":int(rec["hp"]),"max_hp":int(rec["hp"]),"home":p,"p":p,"arena":arena_left,"timer":0.0,"stun":0.0,"ammo":0.0,"vulnerable":false,"active":false,"visible":true,"attack":false,"phases":rec["phases"],"phase_time":0.0}
	gate_x = arena_left+248

func body(p: Vector2) -> Rect2:
	return Rect2(p-Vector2(6,21),Vector2(12,21))

func move_h(amount: float) -> void:
	if absf(amount) < 0.0001:
		return
	var start = body(pos)
	var target_x = pos.x+amount
	# Resolve against the closest face on the swept path. Mutating pos while
	# scanning adjacent blocks can turn a local overlap into a room-wide push.
	for b in blocks:
		if start.end.y<=b.position.y or start.position.y>=b.end.y:
			continue
		if amount>0 and start.end.x<=b.position.x:
			target_x = minf(target_x,b.position.x-6)
		elif amount<0 and start.position.x>=b.end.x:
			target_x = maxf(target_x,b.end.x+6)
	if not is_equal_approx(target_x,pos.x+amount):
		velocity.x = 0
	pos.x = target_x
	var right_bound = world_width-7
	if not boss.is_empty() and int(boss["hp"])>0:
		right_bound = minf(right_bound,gate_x-7)
	pos.x = clampf(pos.x,7,right_bound)

func move_v(amount: float) -> void:
	var old = pos.y
	var target = pos.y+amount
	grounded = false
	if amount >= 0:
		var land = INF
		for b in blocks:
			if pos.x+6>b.position.x and pos.x-6<b.end.x and old<=b.position.y+0.12 and target>=b.position.y:
				land = minf(land,b.position.y)
		for b in ledges:
			if pos.x+6>b.position.x and pos.x-6<b.end.x and old<=b.position.y+0.12 and target>=b.position.y:
				land = minf(land,b.position.y)
		for m in mechanisms:
			if m["kind"] == "moving_platform":
				var b: Rect2 = m["rect"]
				if pos.x+6>b.position.x and pos.x-6<b.end.x and old<=b.position.y+0.12 and target>=b.position.y:
					land = minf(land,b.position.y)
		if land < INF:
			target = land
			velocity.y = 0
			grounded = true
	else:
		var limit = -INF
		for b in blocks:
			if pos.x+6>b.position.x and pos.x-6<b.end.x and old-21>=b.end.y-0.1 and target-21<=b.end.y:
				limit = maxf(limit,b.end.y+21)
		if limit > -INF:
			target = limit
			velocity.y = 0
	pos.y = target

func tick_mechanisms(dt: float) -> void:
	for m in mechanisms:
		var old_rect: Rect2 = m["rect"]
		var r = old_rect
		var origin: Vector2 = m["base"]
		var params: Array = m["params"]
		var kind = str(m["kind"])
		var n = int(m["index"])
		var cycle = fposmod(elapsed+float(n)*0.21,2.4)
		m["warning"] = cycle > 0.65 and cycle < 1.05
		m["active"] = cycle >= 1.05 and cycle < 1.72
		match kind:
			"moving_platform":
				var distance = clampf(float(params[2]),14,34)
				var shift = sin(elapsed*1.35+float(n)*0.33)*distance
				r.position = origin + (Vector2(0,shift) if int(params[0])==1 else Vector2(shift,0))
				if grounded and absf(pos.y-old_rect.position.y)<1.5 and pos.x+5>old_rect.position.x and pos.x-5<old_rect.end.x:
					var delta = r.position-old_rect.position
					# Publish new rect before vertical sweep, or old top blocks downward carry.
					m["rect"] = r
					move_h(delta.x)
					if absf(delta.y)>0.001:
						move_v(delta.y)
					# Keep feet on the new top when the ceiling did not stop the carry.
					if absf(pos.y-r.position.y)<2:
						pos.y = r.position.y
						grounded = true
				m["active"] = true
			"conveyor":
				m["active"] = true
				if grounded and pos.x+5>r.position.x and pos.x-5<r.end.x and absf(pos.y-r.end.y)<2:
					move_h((1.0 if int(params[0])==0 else -1.0)*float(params[1])*12.0*dt)
			"wind_gust":
				if m["active"] and body(pos).intersects(r):
					move_h((1.0 if int(params[2])==0 else -1.0)*45*dt)
			"press":
				r.position.y = origin.y-32.0+(32.0 if m["active"] else 0.0)
			"rising_water":
				r.position.y = origin.y+sin(elapsed*1.6)*11
				m["active"] = true
			"magnetic_crane":
				r.position.x = origin.x+sin(elapsed*1.7)*25
				r.position.y = origin.y+absf(sin(elapsed*1.7))*25
				m["active"] = true
			"gear":
				r.position.x = origin.x+sin(elapsed*1.4)*12
				m["active"] = true
		m["rect"] = r

func damage(fall: bool = false) -> void:
	if not fall and (immunity>0 or cover):
		return
	emit_sfx("damage")
	hp -= 1
	immunity = 1.25
	if hp <= 0:
		lives -= 1
		hp = max_hp
		fall = true
		if lives <= 0:
			reset_requested = true
			return
	if fall:
		shots.clear()
		pos = checkpoint
		velocity = Vector2.ZERO
		carrying = false
		grounded = false
	else:
		velocity = Vector2(-facing*112,-150)

func show_message(s: String) -> void:
	message = s
	message_time = 2.0

func use_crate(up: bool) -> void:
	if carrying:
		var v = Vector2(0,-270) if up else Vector2(facing*208,-58)
		var p = pos + (Vector2(0,-32) if up else Vector2(facing*14,-15))
		crates.append({"p":p,"v":v,"thrown":true})
		emit_sfx("throw")
		carrying = false
		return
	for i in range(crates.size()):
		if not bool(crates[i]["thrown"]) and pos.distance_to(Vector2(crates[i]["p"])+Vector2(0,7)) < 30:
			var picked: Dictionary = crates[i]
			crates.remove_at(i)
			var reward_kind = str(picked.get("reward",""))
			if not reward_kind.is_empty():
				spawn_reward(Vector2(picked["p"])-Vector2(0,2),reward_kind,str(picked.get("reward_id","")))
			carrying = true
			emit_sfx("pickup")
			return

func support_near(p: Vector2) -> bool:
	for b in blocks:
		if p.x>=b.position.x and p.x<b.end.x and absf(p.y-b.position.y)<2:
			return true
	for b in ledges:
		if p.x>=b.position.x and p.x<b.end.x and absf(p.y-b.position.y)<2:
			return true
	return false

func add_shot(p: Vector2, v: Vector2, kind: String, life: float = 2.0) -> void:
	if shots.size()<18:
		shots.append({"p":p,"v":v,"kind":kind,"life":life})

func tick_shots(dt: float) -> void:
	for i in range(shots.size()-1,-1,-1):
		if i>=shots.size():
			continue
		var shot: Dictionary = shots[i]
		var p: Vector2 = shot["p"]
		var v: Vector2 = shot["v"]
		if str(shot["kind"]) in ["rock","bolt"]:
			v.y += 230*dt
		p += v*dt
		shot["p"] = p
		shot["v"] = v
		shot["life"] = float(shot["life"])-dt
		var hit = false
		for b in blocks:
			if b.has_point(p):
				hit = true
				break
		if body(pos).grow(2).has_point(p):
			shots.remove_at(i)
			damage()
			if reset_requested:
				return
			continue
		if hit or float(shot["life"])<=0 or p.y>250 or p.y<0:
			shots.remove_at(i)

func tick_enemies(dt: float) -> void:
	for e in enemies:
		var p: Vector2 = e["p"]
		var home: Vector2 = e["home"]
		if absf(p.x-pos.x)>VIEW_W+40:
			continue
		var kind = int(e["kind"])
		var distance = absf(p.x-pos.x)
		var in_attack_range = kind != 0 and distance<124 and absf(pos.y-p.y)<65
		var cooldown_floor = 0.33 if stage_index>=2 and not in_attack_range else 0.0
		e["fire"] = maxf(cooldown_floor,float(e.get("fire",1.0))-dt)
		e["attack_pose"] = maxf(0,float(e.get("attack_pose",0.0))-dt)
		e["warning"] = false
		var speed = 30.0+float(kind)*4
		if kind==0 and distance<68 and absf(pos.y-p.y)<24:
			e["dir"] = 1 if pos.x>p.x else -1
			speed = 65.0
		if in_attack_range:
			var cd = float(e["fire"])
			e["warning"] = cd>0 and cd<0.33
			if cd<=0:
				var aim = signf(pos.x-p.x)
				e["attack_pose"] = 0.18
				e["attack_dir"] = -1 if aim<0 else 1
				if kind==1:
					add_shot(p-Vector2(0,13),Vector2(aim*82,-105),"bolt")
				elif kind==2:
					add_shot(p-Vector2(0,13),Vector2(aim*105,0),"spark")
				else:
					add_shot(p-Vector2(0,8),Vector2(aim*25,80),"spark")
				e["fire"] = 2.3 if kind==2 else 2.8
		if stage_index>=2 and kind==2:
			# Sentries hold their firing line while warning and recovering.
			if bool(e["warning"]) or float(e["attack_pose"])>0:
				speed = 0.0
		var step = float(e["dir"])*speed*dt
		var nx = p.x+step
		if absf(nx-home.x)>26 or (int(e["kind"])!=3 and not support_near(Vector2(nx,p.y))):
			e["dir"] = -int(e["dir"])
		else:
			p.x = nx
		if int(e["kind"])==3:
			p.y = home.y+sin(elapsed*3+float(e["phase"]))*7
		e["p"] = p
		if body(pos).intersects(Rect2(p-Vector2(9,17),Vector2(18,17))):
			damage()
			if reset_requested:
				return

func boss_bounds() -> Rect2:
	var p: Vector2 = boss.get("p",Vector2.ZERO)
	return Rect2(p-Vector2(19,38),Vector2(38,38))

func tick_boss(dt: float) -> void:
	if boss.is_empty() or int(boss["hp"])<=0:
		return
	var arena = float(boss["arena"])
	if pos.x < arena-20:
		return
	if stage_index==11 and not shown_final_intro:
		shown_final_intro = true
		begin_dialogue("final_boss_intro",false)
		return
	boss["active"] = true
	boss["timer"] = float(boss["timer"])+dt
	boss["stun"] = maxf(0,float(boss["stun"])-dt)
	boss["ammo"] = float(boss["ammo"])+dt
	var phase_index = int(boss.get("phase_index",0))
	var previous = float(boss["phase_time"])
	var duration = maxf(1.0,float(boss["phases"][phase_index]["duration"])/48.0)
	var u = previous + dt/duration
	if u>=1.0:
		u -= 1.0
		previous = 0.0
		boss["cycle"] = int(boss.get("cycle",0))+1
		phase_index = int(int(boss["hp"])*2<=int(boss["max_hp"]))
		boss["phase_index"] = phase_index
	boss["phase_time"] = u
	boss["vulnerable"] = u>=0.58 or float(boss["stun"])>0
	boss["attack"] = u>=0.25 and u<0.58
	var home: Vector2 = boss["home"]
	var p = home
	var kind = str(boss["kind"])
	match kind:
		"mole":
			p.x = home.x+sin(float(boss.get("cycle",0))*1.8)*36
			p.y = home.y+18*(1.0-clampf((u-0.12)*7,0,1))
		"mepps":
			p.x = home.x+sin(u*TAU)*37
			if u>0.18 and u<0.63:
				p.y -= sin((u-0.18)/0.45*PI)*41
		"robo_cat":
			if u<0.22:
				p.x = home.x-51*(u/0.22)
			elif u<0.58:
				p.x = home.x+lerpf(-51,51,(u-0.22)/0.36)
			elif u>=0.58:
				p.x = home.x+51*(1.0-(u-0.58)/0.42)
		"fat_cat":
			if u>0.15 and u<0.52:
				p.y -= sin((u-0.15)/0.37*PI)*38
	boss["p"] = p
	if previous<0.34 and u>=0.34:
		var aim = signf(pos.x-p.x)
		match kind:
			"mole":
				add_shot(p-Vector2(0,15),Vector2(-55,-125),"rock")
				add_shot(p-Vector2(0,15),Vector2(55,-125),"rock")
			"mepps":
				add_shot(p-Vector2(0,24),Vector2(aim*95,-95),"bolt")
				if phase_index==1:
					add_shot(p-Vector2(0,20),Vector2(aim*65,-140),"bolt")
			"robo_cat":
				add_shot(p-Vector2(0,24),Vector2(aim*115,0),"spark")
				if phase_index==1:
					add_shot(p-Vector2(0,13),Vector2(aim*95,0),"spark")
			"fat_cat":
				add_shot(p-Vector2(0,30),Vector2(aim*75,-70),"rock")
	if body(pos).intersects(boss_bounds()) and not (kind=="mole" and u<0.12):
		damage()
	if kind=="fat_cat" and u>=0.52 and u<0.82:
		var wave_distance = (u-0.52)*250
		for side in [-1,1]:
			var wave = Rect2(home+Vector2(side*wave_distance-8,-10),Vector2(16,10))
			if body(pos).intersects(wave):
				damage()
	# Always make throwable ammunition available; no soft lock after missed throws.
	if float(boss["ammo"])>2.5:
		boss["ammo"] = 0.0
		var supply_offsets = [30,62]
		if kind=="mole":
			supply_offsets = [62,210]
		elif kind=="robo_cat":
			supply_offsets = [80,214]
		for offset in supply_offsets:
			var x = arena+offset
			var foot = surface_at(x,home.y-32)
			if foot>=232 or boss_bounds().grow(12).has_point(Vector2(x,foot-7)):
				continue
			var occupied = false
			for crate in crates:
				if not bool(crate["thrown"]) and Vector2(crate["p"]).distance_to(Vector2(x,foot-7))<18:
					occupied = true
					break
			if not occupied:
				crates.append({"p":Vector2(x,foot-7),"v":Vector2.ZERO,"thrown":false})
				break


func tick_crates(dt: float) -> void:
	for i in range(crates.size()-1,-1,-1):
		var c = crates[i]
		if not bool(c["thrown"]):
			continue
		var p: Vector2 = c["p"]
		var v: Vector2 = c["v"]
		v.y += GRAVITY*dt
		p += v*dt
		var hit = false
		for j in range(enemies.size()-1,-1,-1):
			if Rect2(p-Vector2(6,6),Vector2(12,12)).intersects(Rect2(Vector2(enemies[j]["p"])-Vector2(9,18),Vector2(18,18))):
				enemies.remove_at(j)
				emit_sfx("impact")
				score += 100
				hit = true
				break
		if not hit and not boss.is_empty() and bool(boss["active"]) and int(boss["hp"])>0 and Rect2(p-Vector2(6,6),Vector2(12,12)).intersects(boss_bounds()):
			if bool(boss["vulnerable"]) and float(boss["stun"])<=0:
				boss["hp"] = int(boss["hp"])-1
				emit_sfx("impact")
				boss["stun"] = 0.35
				score += 250
				if int(boss["hp"])<=0:
					boss["defeated_at"] = elapsed
					shots.clear()
					score += 1000
					show_message("Победа! Путь открыт.")
			hit = true
		if not hit:
			for b in blocks:
				if b.intersects(Rect2(p-Vector2(6,6),Vector2(12,12))):
					hit = true
					break
		if hit or p.y>260 or p.x<0 or p.x>world_width:
			if hit:
				crate_breaks.append({"p":p,"born":elapsed})
			crates.remove_at(i)
		else:
			c["p"] = p
			c["v"] = v

func enter_door() -> void:
	for d in doors:
		if pos.distance_to(Vector2(d["p"]))>25:
			continue
		if not bonus_id.is_empty() and not main_snapshot.is_empty():
			var s = main_snapshot.duplicate(true)
			main_snapshot.clear()
			load_stage(stage_index,"",s["pos"])
			enemies.assign(s["enemies"])
			crates.assign(s["crates"])
			bonuses.assign(s["bonuses"])
			reward_items = s.get("reward_items",{}).duplicate(true)
			checkpoint = s["checkpoint"]
			used_checkpoints = s.get("used_checkpoints",{})
			boss = s["boss"]
			elapsed = float(s["elapsed"])
			carrying = bool(s["carrying"])
			immunity = 0.8
			show_message("Возвращение")
			return
		for link in level["links"]:
			if str(link["from"])==str(d["room"]) and str(link["type"])=="optional":
				main_snapshot = {"used_checkpoints":used_checkpoints.duplicate(),"pos":pos,"enemies":enemies.duplicate(true),"crates":crates.duplicate(true),"bonuses":bonuses.duplicate(),"reward_items":reward_items.duplicate(true),"checkpoint":checkpoint,"boss":boss.duplicate(true),"elapsed":elapsed,"carrying":carrying}
				load_stage(stage_index,str(link["to"]))
				show_message("Секретная комната")
				return

func next_stage() -> void:
	pending_bonus_round = stage_index<11
	if EXIT_DIALOGUE.has(stage_index):
		begin_dialogue(str(EXIT_DIALOGUE[stage_index]),true)
	else:
		advance_stage()

func begin_dialogue(id: String, advance: bool) -> void:
	for scene in Dialogue.scenes():
		if scene["id"]==id:
			dialogue_lines = scene["lines"]
			dialogue_index = 0
			dialogue_next = advance
			dialogue_pressed = true
			fingers.clear()
			return
	if advance:
		advance_stage()

func advance_dialogue() -> void:
	if dialogue_lines.is_empty():
		return
	emit_sfx("confirm")
	dialogue_index += 1
	if dialogue_index >= dialogue_lines.size():
		dialogue_lines = []
		var go = dialogue_next
		dialogue_next = false
		if go:
			advance_stage()

func advance_stage() -> void:
	finish_rewards()
	if stage_index==11:
		finished = true
		score += 1000
		return
	hp = mini(max_hp,hp+1)
	main_snapshot.clear()
	load_stage(stage_index+1)
	save_progress()
	show_message(str(level["title"]))
	if pending_bonus_round:
		pending_bonus_round = false
		bonus_round.begin()
		fingers.clear()

func spawn_reward(p: Vector2, kind: String, id: String) -> void:
	if kind not in Rewards.ITEMS or id.is_empty() or collected_rewards.has(id):
		return
	if reward_items.has(p):
		for dx in [4.0,-4.0,8.0,-8.0,12.0,-12.0]:
			var q = p+Vector2(dx,0)
			if not reward_items.has(q):
				p = q
				break
		if reward_items.has(p):
			return
	reward_items[p] = {"kind":kind,"id":id}
	bonuses.append(p)


func collect_reward(p: Vector2) -> void:
	var record: Dictionary = reward_items.get(p,{})
	if record.is_empty():
		bonuses.erase(p)
		return
	reward_items.erase(p)
	bonuses.erase(p)
	var rid = str(record["id"])
	if collected_rewards.has(rid):
		return
	collected_rewards[rid] = true
	emit_sfx("collect")
	var kind = str(record["kind"])
	if Rewards.VALUE.has(kind):
		var value = int(Rewards.VALUE[kind])
		rr_count += value
		score += 50*value
		if value>1:
			show_message("R/R +%d"%value)
	elif kind=="acorn":
		hp = mini(max_hp,hp+1)
		show_message("Орешек: +1 сердце")
	elif kind=="star":
		lives = mini(9,lives+1)
		show_message("1-UP!")


func finish_rewards() -> void:
	var awarded = Rewards.badge_earned(rr_count)
	var previous_max = max_hp
	if awarded:
		badges = mini(12,badges+1)
		max_hp = Rewards.max_health(badges)
		hp = mini(max_hp,hp+max_hp-previous_max)
	reward_summary = {"rr":rr_count,"badge":awarded,"badges":badges,"max_hp":max_hp}
	reward_summary_time = 4.0
	rr_count = 0


func meet_monty() -> void:
	if monty_pos==Vector2.INF or hp>=max_hp or collected_rewards.has("monty:B01"):
		return
	if pos.distance_to(monty_pos)>28:
		return
	collected_rewards["monty:B01"] = true
	emit_sfx("collect")
	hp = max_hp
	show_message("Рокфор: угощайся сыром! Здоровье восстановлено.")


func tick_markers(up_edge: bool) -> bool:
	meet_monty()
	for i in range(bonuses.size()-1,-1,-1):
		if body(pos).grow(4).has_point(bonuses[i]):
			collect_reward(bonuses[i])
	for p in checkpoints:
		if grounded and pos.distance_to(p)<18 and checkpoint.distance_to(p)>3:
			checkpoint = p
			checkpoint_flash = 1.0
			if not used_checkpoints.has(p):
				used_checkpoints[p] = true
				hp = mini(max_hp,hp+1)
			show_message("Контрольная точка")
	if up_edge:
		var old_bonus = bonus_id
		enter_door()
		if old_bonus != bonus_id:
			prev_up = true
			return true
	if bonus_id.is_empty() and (boss.is_empty() or int(boss["hp"])<=0):
		for p in exits:
			if pos.distance_to(p)<24 and (grounded or up_edge):
				next_stage()
				return true
	return false

func down(i: int) -> bool:
	for p in fingers.values():
		if Vector2(p).distance_to(Vector2(buttons[i]))<=float(radii[i])+8:
			return true
	return false

func read_input() -> Array:
	var left = down(0) or Input.is_physical_key_pressed(KEY_LEFT) or Input.is_physical_key_pressed(KEY_A)
	var right = down(1) or Input.is_physical_key_pressed(KEY_RIGHT) or Input.is_physical_key_pressed(KEY_D)
	var jump = down(2) or Input.is_physical_key_pressed(KEY_SPACE) or Input.is_physical_key_pressed(KEY_Z)
	var action = down(3) or Input.is_physical_key_pressed(KEY_X)
	var up = down(4) or Input.is_physical_key_pressed(KEY_UP)
	var crouch = down(5) or Input.is_physical_key_pressed(KEY_DOWN)
	var pads = Input.get_connected_joypads()
	if pads.size()>0:
		var p = pads[0]
		var ax = Input.get_joy_axis(p,JOY_AXIS_LEFT_X)
		var ay = Input.get_joy_axis(p,JOY_AXIS_LEFT_Y)
		var pl = ax < -0.25 or Input.is_joy_button_pressed(p,JOY_BUTTON_DPAD_LEFT)
		var pr = ax > 0.25 or Input.is_joy_button_pressed(p,JOY_BUTTON_DPAD_RIGHT)
		var pj = Input.is_joy_button_pressed(p,JOY_BUTTON_A)
		var pa = Input.is_joy_button_pressed(p,JOY_BUTTON_X)
		var pu = ay < -0.5 or Input.is_joy_button_pressed(p,JOY_BUTTON_DPAD_UP)
		var pd = ay > 0.5 or Input.is_joy_button_pressed(p,JOY_BUTTON_DPAD_DOWN)
		pad_active = pad_active or pl or pr or pj or pa or pu or pd
		left = left or pl
		right = right or pr
		jump = jump or pj
		action = action or pa
		up = up or pu
		crouch = crouch or pd
	else:
		pad_active = false
	return [left,right,jump,action,up,crouch]

# Separable deterministic gameplay step used by controller-driven CI tests.
func tick(dt: float, controls: Array) -> void:
	if reset_requested:
		lives = 3
		main_snapshot.clear()
		load_stage(stage_index)
		immunity = 1.25
		show_message("Попробуй ещё раз")
		return
	if menu or editing or finished or pause_in_game or settings_open:
		return
	if bonus_round.active:
		tick_bonus_round(dt,controls)
		return
	if not dialogue_lines.is_empty():
		var pressed_now = bool(controls[2]) or bool(controls[3]) or bool(controls[4])
		if pressed_now and not dialogue_pressed:
			advance_dialogue()
		dialogue_pressed = pressed_now
		return
	elapsed += dt
	for i in range(crate_breaks.size()-1,-1,-1):
		if elapsed-float(crate_breaks[i]["born"])>0.33:
			crate_breaks.remove_at(i)
	reward_summary_time = maxf(0,reward_summary_time-dt)
	immunity = maxf(0,immunity-dt)
	checkpoint_flash = maxf(0,checkpoint_flash-dt)
	message_time = maxf(0,message_time-dt)
	tick_mechanisms(dt)
	var direction = int(bool(controls[1]))-int(bool(controls[0]))
	var jump = bool(controls[2])
	var action = bool(controls[3])
	var up = bool(controls[4])
	var crouch = bool(controls[5])
	cover = carrying and grounded and crouch
	if direction!=0:
		facing = direction
	velocity.x = move_toward(velocity.x,float(0 if cover else direction)*SPEED,650*dt)
	coyote = 0.095 if grounded else maxf(0,coyote-dt)
	jump_buffer = 0.11 if jump and not prev_jump else maxf(0,jump_buffer-dt)
	if jump_buffer>0 and coyote>0 and not cover:
		velocity.y = JUMP
		jump_buffer = 0.0
		coyote = 0.0
		grounded = false
	if not jump and prev_jump and velocity.y < -115:
		velocity.y = -115
	velocity.y += GRAVITY*dt
	move_h(velocity.x*dt)
	var was_grounded = grounded
	var falling_speed = velocity.y
	move_v(velocity.y*dt)
	if not was_grounded and grounded and falling_speed>80.0:
		emit_sfx("land")
	if action and not prev_action:
		use_crate(up)
	prev_action = action
	prev_jump = jump
	var up_edge = up and not prev_up
	prev_up = up
	if pos.y>245:
		damage(true)
		return
	for p in pits:
		if body(pos).intersects(p) and pos.y>=p.position.y+3:
			damage(true)
			return
	for m in mechanisms:
		if bool(m["active"]) and m["kind"] not in ["moving_platform","conveyor","wind_gust"] and body(pos).intersects(m["rect"]):
			damage()
	if reset_requested:
		return
	tick_enemies(dt)
	if reset_requested:
		return
	tick_boss(dt)
	if reset_requested:
		return
	tick_shots(dt)
	if reset_requested:
		return
	tick_crates(dt)
	if tick_markers(up_edge):
		return
	camera_x = clampf(pos.x-VIEW_W*0.42,0,maxf(0,world_width-VIEW_W))

func tick_bonus_round(dt: float, controls: Array) -> void:
	var old_holding = bonus_round.holding
	var old_flying = bonus_round.flying
	var old_result = bonus_round.result
	var prize = bonus_round.step(dt,controls)
	if not old_holding and bonus_round.holding:
		emit_sfx("pickup")
	if not old_flying and bonus_round.flying:
		emit_sfx("throw")
	if old_result.is_empty() and bonus_round.result in ["one","two","heart"]:
		emit_sfx("collect")
	if prize.is_empty():
		return
	match prize:
		"one": lives = mini(9,lives+1)
		"two": lives = mini(9,lives+2)
		"heart": hp = mini(max_hp,hp+1)
	# Award only once after the result screen; save the completed next-stage entry.
	save_progress()
	fingers.clear()
	prev_action = bool(controls[3])
	prev_up = bool(controls[4])
	reward_summary_time = 0.0


func desired_music_cue() -> int:
	if not app_focused or pause_in_game or editing or settings_open:
		return -1
	if finished:
		return 0x1a
	if menu:
		return 1
	if bonus_round.active:
		return BONUS_ROUND_CUE
	if monty_pos!=Vector2.INF:
		return MONTY_ROOM_CUE
	if not bonus_id.is_empty():
		return BONUS_ROOM_CUE
	if not boss.is_empty():
		if int(boss["hp"])<=0:
			return 0x18 if stage_index==11 else 0x1b
		if bool(boss["active"]):
			return int(FIGHT_CUES.get(stage_index,0x1e)) if float(boss["timer"])>=0.5 else 0x0d
	if stage_index==0 and not dialogue_lines.is_empty() and not dialogue_next:
		return 0x02
	return int(STAGE_CUES[stage_index])

func stop_music() -> void:
	pending_sfx = 0
	if music_bridge != null:
		music_bridge.stop()
	music_cue = -1

func emit_sfx(event: String) -> void:
	pending_sfx = ActionSound.choose(pending_sfx,ActionSound.cue(event))


func flush_sfx() -> void:
	if pending_sfx != 0:
		if music_bridge != null and music_cue == desired_music_cue():
			music_bridge.effect(pending_sfx)
		pending_sfx = 0


func sync_music(dt: float) -> void:
	if not classic_available():
		pending_sfx = 0
		return
	var desired = desired_music_cue()
	if desired<0:
		pending_sfx = 0
		if music_cue>=0:
			stop_music()
		return
	# Effects are dispatched every simulation frame, independent of the
	# expensive Java availability / playback recovery poll.
	if music_cue==desired and music_bridge!=null:
		flush_sfx()
	music_poll -= dt
	if music_poll>0:
		return
	music_poll = 0.5
	if not music_checked:
		music_checked = true
		var java = Engine.get_singleton("JavaClassWrapper")
		music_bridge = java.wrap("org.rescuerangers.expansion.MusicSession")
	if music_bridge == null:
		pending_sfx = 0
		return
	if music_cue==desired and music_bridge.isPlaying():
		return
	var activity = Engine.get_singleton("AndroidRuntime").getActivity()
	if activity != null and music_bridge.play(activity,desired):
		music_cue = desired
		flush_sfx()
	else:
		music_cue = -1
		pending_sfx = 0
		music_poll = 4.0

func _physics_process(dt: float) -> void:
	tick(dt,read_input())
	sync_music(dt)
	queue_redraw()

func load_controls() -> void:
	var cfg = ConfigFile.new()
	if cfg.load(controls_path)!=OK:
		return
	screen_mode = clampi(int(cfg.get_value("display","mode",0)),0,2)
	touch_mode = clampi(int(cfg.get_value("display","touch",0)),0,2)
	# Old six-button configurations remain valid; new utility keys use defaults.
	for i in range(9):
		var value = cfg.get_value("button",str(i),[])
		if value is Array and value.size()==3 and value[0] is Vector2:
			radii[i] = clampf(float(value[1]),16,65)
			alphas[i] = clampf(float(value[2]),0.15,1.0)
			buttons[i] = clamp_button(Vector2(value[0]),i)

func save_controls() -> void:
	var cfg = ConfigFile.new()
	for i in range(9):
		cfg.set_value("button",str(i),[buttons[i],radii[i],alphas[i]])
	cfg.set_value("display","mode",screen_mode)
	cfg.set_value("display","touch",touch_mode)
	cfg.save(controls_path)

func reset_controls() -> void:
	buttons = DEFAULT_BUTTONS.duplicate()
	radii = DEFAULT_RADII.duplicate()
	alphas = DEFAULT_ALPHA.duplicate()
	save_controls()

func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_PAUSED or what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		app_focused = false
		stop_music()
		fingers.clear()
		drag.clear()
		prev_jump = false
		prev_action = false
		prev_up = false
	elif what == NOTIFICATION_APPLICATION_RESUMED or what == NOTIFICATION_APPLICATION_FOCUS_IN:
		app_focused = true
		music_poll = 0.0

func classic_available() -> bool:
	return OS.has_feature("android") and Engine.has_singleton("AndroidRuntime") and Engine.has_singleton("JavaClassWrapper")

func open_classic() -> void:
	if not classic_available():
		menu_notice = "Классическая кампания доступна в объединённой Android-сборке."
		return
	var java = Engine.get_singleton("JavaClassWrapper")
	var runtime = Engine.get_singleton("AndroidRuntime")
	var launcher = java.wrap("org.rescuerangers.expansion.ClassicLaunch")
	if launcher == null:
		menu_notice = "Эта сборка пока не содержит ядро оригинальной игры."
		return
	var activity = runtime.getActivity()
	if activity == null:
		menu_notice = "Не удалось получить Android Activity."
		return
	fingers.clear()
	app_focused = false
	stop_music()
	launcher.open(activity)

func activate_menu(index: int) -> void:
	match index:
		0: start_campaign(false)
		1:
			if has_save:
				start_campaign(true)
		2: dale = not dale
		3: open_classic()
		4:
			if not QuickState.read(self,quick_path):
				menu_notice = "Нет совместимого быстрого сохранения"

func clamp_button(p: Vector2, i: int) -> Vector2:
	var radius = float(radii[i])
	var top = 152.0 if i<6 else radius+5.0
	return p.clamp(Vector2(radius+5,top),Vector2(955-radius,535-radius))


func apply_screen_mode() -> void:
	var window = get_window()
	if window==null:
		return
	# Keep a fixed logical input canvas. Auto compensates the world projection
	# for the actual display aspect instead of widening individual pixels.
	window.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_KEEP if screen_mode==1 else Window.CONTENT_SCALE_ASPECT_IGNORE


func world_sy() -> float:
	return 540.0/WORLD_H


func world_sx() -> float:
	if screen_mode!=0:
		return world_sy()
	var s = get_window().size
	if s.y<=0 or s.x<=0:
		return world_sy()
	return world_sy()*(960.0/540.0)/(float(s.x)/float(s.y))


func visible_world() -> float:
	return 960.0/world_sx()


func render_camera() -> float:
	return clampf(pos.x-visible_world()*0.42,0,maxf(0,world_width-visible_world())) if screen_mode==0 else clampf(camera_x,0,maxf(0,world_width-visible_world()))


func world_origin() -> Vector2:
	return Vector2(maxf(0,(960-world_width*world_sx())/2.0)-render_camera()*world_sx(),0)


func world_transform() -> void:
	draw_set_transform(world_origin(),0,Vector2(world_sx(),world_sy()))


func touch_visible() -> bool:
	return editing or touch_mode==1 or (touch_mode==0 and not pad_active)


func open_settings(only_quick: bool = false) -> void:
	if menu or finished:
		return
	was_paused = pause_in_game
	settings_open = true
	quick_only = only_quick
	settings_index = 0
	settings_notice = ""
	fingers.clear()
	drag.clear()


func close_settings() -> void:
	settings_open = false
	editing = false
	pause_in_game = was_paused
	fingers.clear()
	drag.clear()
	save_controls()


func settings_rows() -> Array:
	if quick_only:
		return ["Продолжить","Быстрое сохранение","Быстрая загрузка"]
	return ["Продолжить","Быстрое сохранение","Быстрая загрузка","Экран: "+SCREEN_NAMES[screen_mode],"Сенсорные кнопки: "+TOUCH_NAMES[touch_mode],"Редактировать управление","Главное меню"]


func activate_setting(index: int) -> void:
	match index:
		0: close_settings()
		1:
			settings_notice = "Сохранено" if QuickState.write(self,quick_path) else "Не удалось сохранить"
		2:
			if QuickState.read(self,quick_path):
				settings_open = false
				editing = false
				pause_in_game = false
				fingers.clear()
				drag.clear()
			else:
				settings_notice = "Нет совместимого сохранения"
		3:
			screen_mode = (screen_mode+1)%3
			apply_screen_mode()
			save_controls()
		4:
			touch_mode = (touch_mode+1)%3
			save_controls()
		5:
			editing = true
			settings_open = false
			fingers.clear()
			drag.clear()
		6:
			settings_open = false
			editing = false
			pause_in_game = false
			menu = true
			fingers.clear()


func finish_layout() -> void:
	editing = false
	settings_open = true
	settings_notice = "Раскладка сохранена"
	drag.clear()
	fingers.clear()
	save_controls()


func utility_press(i: int) -> void:
	if i==6:
		pause_in_game = not pause_in_game
		fingers.clear()
	elif i==7:
		open_settings(true)
	elif i==8:
		open_settings(false)


func hit_control(p: Vector2, first: int, last: int) -> int:
	# Prefer nearest center when two editable controls overlap.
	var found = -1
	var distance = INF
	for i in range(first,last):
		var d = p.distance_to(Vector2(buttons[i]))
		if d<=float(radii[i])+8 and d<distance:
			distance = d
			found = i
	return found


func ui_click(p: Vector2) -> bool:
	if editing:
		if Rect2(205,61,72,48).has_point(p):
			radii[selected_button] = maxf(16,float(radii[selected_button])-4)
		elif Rect2(283,61,72,48).has_point(p):
			radii[selected_button] = minf(65,float(radii[selected_button])+4)
		elif Rect2(361,61,130,48).has_point(p):
			alphas[selected_button] = 0.15 if float(alphas[selected_button])>=0.95 else minf(1.0,float(alphas[selected_button])+0.15)
		elif Rect2(497,61,112,48).has_point(p):
			reset_controls()
		elif Rect2(615,61,140,48).has_point(p):
			finish_layout()
		else:
			return false
		buttons[selected_button] = clamp_button(buttons[selected_button],selected_button)
		save_controls()
		return true
	if settings_open:
		var rows = settings_rows()
		for i in range(rows.size()):
			if Rect2(220,106+i*48,520,42).has_point(p):
				settings_index = i
				activate_setting(i)
				break
		return true
	if menu or finished:
		for i in range(5):
			if Rect2(245,212+i*53,470,45).has_point(p):
				menu_index = i
				activate_menu(i)
				break
		return true
	var utility = hit_control(p,6,9)
	if utility>=0:
		utility_press(utility)
		return true
	if not dialogue_lines.is_empty():
		advance_dialogue()
		return true
	if pause_in_game:
		pause_in_game = false
		fingers.clear()
		return true
	return false

func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if editing and event.keycode==KEY_ESCAPE:
			finish_layout()
			return
		if settings_open:
			match event.keycode:
				KEY_ESCAPE: close_settings()
				KEY_UP: settings_index = posmod(settings_index-1,settings_rows().size())
				KEY_DOWN: settings_index = posmod(settings_index+1,settings_rows().size())
				KEY_ENTER,KEY_SPACE: activate_setting(settings_index)
			return
		if not menu and not finished:
			match event.keycode:
				KEY_F5:
					settings_notice = "Сохранено" if QuickState.write(self,quick_path) else "Ошибка сохранения"
					return
				KEY_F9:
					QuickState.read(self,quick_path)
					return
				KEY_TAB:
					open_settings()
					return
		if not dialogue_lines.is_empty() and event.keycode==KEY_ENTER:
			advance_dialogue()
			return
		if event.keycode==KEY_ESCAPE:
			if not menu:
				pause_in_game = not pause_in_game
			fingers.clear()
		elif menu and event.keycode==KEY_ENTER:
			activate_menu(menu_index)
		elif menu and event.keycode==KEY_UP:
			menu_index = posmod(menu_index-1,5)
		elif menu and event.keycode==KEY_DOWN:
			menu_index = posmod(menu_index+1,5)
		elif menu and event.keycode==KEY_C:
			dale = not dale
	if event is InputEventJoypadButton and event.pressed:
		if editing:
			if event.button_index in [JOY_BUTTON_B,JOY_BUTTON_START]:
				finish_layout()
			return
		if settings_open:
			match event.button_index:
				JOY_BUTTON_B,JOY_BUTTON_START: close_settings()
				JOY_BUTTON_DPAD_UP: settings_index = posmod(settings_index-1,settings_rows().size())
				JOY_BUTTON_DPAD_DOWN: settings_index = posmod(settings_index+1,settings_rows().size())
				JOY_BUTTON_A: activate_setting(settings_index)
			return
		if not menu:
			if event.button_index==JOY_BUTTON_START:
				utility_press(6)
				return
			if event.button_index==JOY_BUTTON_BACK:
				utility_press(7)
				return
		elif event.button_index in [JOY_BUTTON_A,JOY_BUTTON_START]:
			activate_menu(menu_index)
		elif event.button_index==JOY_BUTTON_DPAD_UP:
			menu_index = posmod(menu_index-1,5)
		elif event.button_index==JOY_BUTTON_DPAD_DOWN:
			menu_index = posmod(menu_index+1,5)
		elif event.button_index==JOY_BUTTON_X:
			dale = not dale
	if event is InputEventScreenTouch:
		var point = event.position
		if not event.pressed:
			fingers.erase(event.index)
			drag.erase(event.index)
			if editing:
				save_controls()
			return
		pad_active = false
		if ui_click(point):
			return
		if editing:
			var i = hit_control(point,0,9)
			if i>=0:
				selected_button = i
				drag[event.index] = i
		elif touch_visible():
			fingers[event.index] = point
	elif event is InputEventScreenDrag:
		if editing and drag.has(event.index):
			var i = int(drag[event.index])
			buttons[i] = clamp_button(event.position,i)
		elif fingers.has(event.index):
			fingers[event.index] = event.position
	elif event is InputEventMouseButton and event.button_index==MOUSE_BUTTON_LEFT:
		if event.pressed:
			if ui_click(event.position):
				return
			if editing:
				var i = hit_control(event.position,0,9)
				if i>=0:
					selected_button = i
					mouse_drag = true
		else:
			mouse_drag = false
			if editing:
				save_controls()
	elif event is InputEventMouseMotion and editing and mouse_drag:
		buttons[selected_button] = clamp_button(event.position,selected_button)

func sprite(id: int, destination: Rect2, tint: Color = Color.WHITE) -> void:
	draw_texture_rect_region(OBJECT_ART,destination,Rect2(id*48,0,48,48),tint)

func px(r: Rect2, c: String) -> void:
	draw_rect(r,Color(c))

func flame(p: Vector2, width: int, seed: int) -> void:
	for i in range(0,width,5):
		var h = 3+int(absf(sin(elapsed*8+float(i+seed)*0.91))*8)
		px(Rect2(p+Vector2(i,-h),Vector2(4,h)),"#9f4c38")
		px(Rect2(p+Vector2(i+1,-h+2),Vector2(2,maxi(2,h-2))),"#e38c43")
		px(Rect2(p+Vector2(i+1,-2),Vector2(2,2)),"#f7c96a")

func fan_anim(center: Vector2, radius: float, seed: int) -> void:
	var angle = elapsed*3.1+float(seed)
	for j in range(4):
		var a = angle+float(j)*PI/2
		for n in range(4, int(radius)-4, 3):
			var p = (center+Vector2(cos(a),sin(a))*float(n)).round()
			px(Rect2(p-Vector2(3,3),Vector2(7,7)),"#887769")
			px(Rect2(p-Vector2(2,2),Vector2(4,4)),"#b09a7d")
	px(Rect2(center-Vector2(3,3),Vector2(7,7)),"#493c40")
	px(Rect2(center-Vector2(2,2),Vector2(3,3)),"#d1ae77")

func draw_decor(room: Dictionary) -> void:
	var x = float(room["offset"])
	var i = int(room["original_index"])
	if stage_index == 0:
		match i:
			3:
				flame(Vector2(x+25,121),76,0)
				flame(Vector2(x+155,121),76,4)
			6:
				fan_anim(Vector2(x+63,79),24,0)
				fan_anim(Vector2(x+190,79),24,3)
	if stage_index == 1 and i in [1,3,6]:
		for j in range(5):
			var phase = fposmod(elapsed * (5.0+j) + j*7.0+i,29.0)
			var dust_x = 40.0+j*42.0 + roundf(sin(phase*0.19+j)*5.0)
			var dust_size = Vector2(2,1) if phase < 15.0 else Vector2.ONE
			px(Rect2(Vector2(x+dust_x,75.0+floorf(phase)),dust_size),"#ba805e")
	if stage_index == 2 and i == 6:
		fan_anim(Vector2(x+66,108),24,i)
		fan_anim(Vector2(x+211,121),18,i+1)
	if stage_index == 4 and i == 3:
		fan_anim(Vector2(x+65,95),26,i)
	if stage_index == 8 and i in [1,3,7]:
		for j in range(3):
			var yy = 47+int(fposmod(elapsed*25+j*9,28))
			px(Rect2(x+38+j*84,yy,3,2),"#9ed0c0")
	if stage_index == 10 and i in [2,5]:
		fan_anim(Vector2(x+(208 if i==2 else 200),92 if i==2 else 107),29,i)


func draw_mechanism(m: Dictionary) -> void:
	var r: Rect2 = m["rect"]
	var p = r.position.round()
	var kind = str(m["kind"])
	match kind:
		"moving_platform","conveyor":
			px(Rect2(p,r.size),"#302b39")
			px(Rect2(p+Vector2(0,1),Vector2(r.size.x,2)),"#dbaf71")
			px(Rect2(p+Vector2(1,3),Vector2(r.size.x-2,2)),"#8a6c58")
			var shift = int(elapsed*18)%8 if kind=="conveyor" else 0
			for i in range(2,int(r.size.x)-2,8):
				px(Rect2(p+Vector2((i+shift)%int(r.size.x),3),Vector2(3,2)),"#f4d5a0")
		"steam_valve":
			px(Rect2(p+Vector2(2,12),Vector2(12,4)),"#926247")
			if bool(m["active"]):
				var frame = int(elapsed*12)%2
				px(Rect2(p+Vector2(2,3+frame),Vector2(12,11-frame)),"#8faeb6")
				px(Rect2(p+Vector2(5,0),Vector2(8,14)),"#d5e0d3")
				px(Rect2(p+Vector2(0,7),Vector2(16,5)),"#c0d2d2")
				px(Rect2(p+Vector2(6,5),Vector2(5,5)),"#fff0cc")
			elif bool(m["warning"]):
				px(Rect2(p+Vector2(5,7),Vector2(6,4)),"#c6c6ae")
				px(Rect2(p+Vector2(7,4),Vector2(4,3)),"#e8c98c")
		"electric_trap":
			px(Rect2(p+Vector2(0,12),Vector2(16,4)),"#6d717b")
			if bool(m["active"]):
				var dx = int(elapsed*16)%3
				for i in range(0,12,3):
					px(Rect2(p+Vector2(2+(i*3+dx)%10,i),Vector2(6,3)),"#79e5dc")
				px(Rect2(p+Vector2(6,1),Vector2(3,12)),"#f3e99e")
			elif bool(m["warning"]):
				px(Rect2(p+Vector2(5,9),Vector2(6,3)),"#f7c66a")
		"press":
			px(Rect2(p+Vector2(6,-15),Vector2(8,19)),"#857b72")
			px(Rect2(p,r.size),"#534a50" if not bool(m["active"]) else "#a87558")
			px(Rect2(p+Vector2(1,1),Vector2(r.size.x-2,4)),"#d6b479")
			for i in range(2,int(r.size.x)-1,6):
				px(Rect2(p+Vector2(i,r.size.y-4),Vector2(3,3)),"#edcb79")
		"gear":
			fan_anim(p+r.size/2,11,int(m["index"]))
			px(Rect2(p+Vector2(7,7),Vector2(6,6)),"#d2a475")
		"magnetic_crane":
			px(Rect2(p+Vector2(10,-48),Vector2(3,49)),"#8b7b68")
			px(Rect2(p,r.size),"#674a49")
			px(Rect2(p+Vector2(2,2),Vector2(20,5)),"#d1b27b")
			px(Rect2(p+Vector2(2,12),Vector2(6,4)),"#e7c37a")
			px(Rect2(p+Vector2(16,12),Vector2(6,4)),"#e7c37a")
		"rising_water":
			px(Rect2(p,r.size),"#397789")
			for i in range(0,48,8):
				px(Rect2(p+Vector2(i,1+int(absf(sin(elapsed*6+i)))*2),Vector2(6,2)),"#a4d5cd")
		"wind_gust":
			if bool(m["active"]) or bool(m["warning"]):
				for j in range(4):
					var xx = fposmod(elapsed*50+j*13,36)
					px(Rect2(p+Vector2(xx,8+j*13),Vector2(10,2)),"#9bafbf")

func gift_parcel(origin: Vector2, width: float, height: float, pink: bool) -> void:
	var r = Rect2(origin,Vector2(width,height))
	px(r,"#1f1629")
	px(Rect2(origin,Vector2(width-2,height-2)),"#fff0e3")
	px(Rect2(origin+Vector2(1,1),Vector2(width-3,3)),"#fffdf7")
	px(Rect2(origin+Vector2(1,height-6),Vector2(width-3,4)),"#e3b4aa")
	px(Rect2(origin+Vector2(width-5,4),Vector2(3,height-6)),"#bd626d")
	var ribbon = "#ea83b6" if pink else "#ee786d"
	px(Rect2(origin+Vector2(width*0.42,0),Vector2(width*0.24,height-2)),ribbon)
	px(Rect2(origin+Vector2(width*0.42+1,0),Vector2(1,height-2)),"#ffcfda")
	px(Rect2(origin+Vector2(width*0.66-2,0),Vector2(1,height-2)),"#fff1f4")
	px(Rect2(origin+Vector2(0,9),Vector2(width-2,3)),ribbon)
	px(Rect2(origin+Vector2(0,9),Vector2(width-2,1)),"#fff6ee")
	# Flat pixel-cluster bow at the ribbon crossing, not a floating platform.
	var bow = origin+Vector2(width*0.54,10)
	px(Rect2(bow-Vector2(7,5),Vector2(5,5)),"#bd4d76")
	px(Rect2(bow+Vector2(2,-5),Vector2(5,5)),"#bd4d76")
	px(Rect2(bow-Vector2(5,4),Vector2(3,3)),"#ffd4e5")
	px(Rect2(bow+Vector2(2,-4),Vector2(3,3)),"#ffd4e5")
	px(Rect2(bow-Vector2(2,2),Vector2(4,4)),"#ef9ac1")


func draw_safe_room(room: Dictionary) -> void:
	# All six rooms share identical actual collision geometry and art. The
	# parcel staircase is a safe approach to Monty; each gift is solid.
	var o = Vector2(float(room["offset"]),0)
	px(Rect2(o,Vector2(256,240)),"#062b81")
	for y in range(0,208,32):
		for x in range(-16,256,16):
			for i in range(16):
				var xx = x+floori(i*0.5)
				var yy = y+i
				if xx>=0 and xx<256:
					px(Rect2(o+Vector2(xx,yy),Vector2(1,1)),"#265db3")
			for i in range(16):
				var xx = x+8
				if xx>=0 and xx<256:
					px(Rect2(o+Vector2(xx,y+16+i),Vector2(1,1)),"#1b4ba0")
	px(Rect2(o+Vector2(0,208),Vector2(256,32)),"#666307")
	px(Rect2(o+Vector2(0,208),Vector2(256,3)),"#fff9e6")
	px(Rect2(o+Vector2(0,211),Vector2(256,2)),"#bab53a")
	px(Rect2(o+Vector2(0,224),Vector2(256,3)),"#201c12")
	gift_parcel(o+Vector2(80,176),32,32,true)
	gift_parcel(o+Vector2(112,176),32,32,false)
	gift_parcel(o+Vector2(144,176),64,32,false)
	gift_parcel(o+Vector2(144,144),32,32,true)
	gift_parcel(o+Vector2(176,144),32,32,false)
	gift_parcel(o+Vector2(208,176),32,32,true)
	gift_parcel(o+Vector2(208,144),32,32,false)
	gift_parcel(o+Vector2(208,112),32,32,true)

func draw_room(room: Dictionary) -> void:
	if monty_pos!=Vector2.INF and str(room["screen"]["role"])=="bonus":
		draw_safe_room(room)
		return
	var target = Rect2(float(room["offset"]),0,256,240)
	var index = int(room["original_index"])
	var source = Rect2((index%4)*512, floori(index/4.0)*480,512,480)
	if stage_art != null:
		draw_texture_rect_region(stage_art,target,source)
	draw_decor(room)


func text_at(p: Vector2,s: String,n: int,c: Color = Color.WHITE) -> void:
	draw_string(font,p,s,HORIZONTAL_ALIGNMENT_LEFT,-1,n,c)

func enemy_frame(e: Dictionary) -> int:
	if float(e.get("attack_pose",0.0))>0:
		return 5
	if bool(e.get("warning",false)):
		return 4
	return int(elapsed*10+float(e.get("phase",0.0))*3)%4


func boss_frame() -> int:
	if int(boss["hp"])<=0:
		return 5
	if float(boss["stun"])>0:
		return 4
	if bool(boss["vulnerable"]):
		return 3
	if bool(boss["attack"]):
		return 2
	if bool(boss["active"]) and float(boss["phase_time"])<0.25:
		return 1
	return 0


func draw_actor(tex: Texture2D, src: Rect2, foot: Vector2, dest: Rect2, direction: int, tint: Color = Color.WHITE) -> void:
	var p = foot.round()
	draw_set_transform(world_origin()+Vector2(p.x*world_sx(),p.y*world_sy()),0,Vector2(world_sx()*direction,world_sy()))
	draw_texture_rect_region(tex,dest,src,tint)
	world_transform()


func draw_enemy(e: Dictionary) -> void:
	var p: Vector2 = e["p"]
	if p.x<render_camera()-40 or p.x>render_camera()+visible_world()+40:
		return
	var f = enemy_frame(e)
	var direction = int(e["dir"])
	if f==4:
		direction = -1 if pos.x<p.x else 1
	elif f==5:
		direction = int(e.get("attack_dir",direction))
	var col = int(e["kind"])*ACTOR_FRAMES+f
	var src = Rect2(col*72+4,stage_index*72+4,64,64)
	draw_actor(ENEMY_ART,src,p,Rect2(-15,-29,30,30),direction)
	if bool(e.get("warning",false)):
		px(Rect2(p.x-1,p.y-33,3,6),"#f4cd74")
		px(Rect2(p.x-1,p.y-25,3,2),"#f4cd74")


func draw_boss() -> void:
	if boss.is_empty():
		return
	var p: Vector2 = boss["p"]
	var kind = str(boss["kind"])
	var u = float(boss["phase_time"])
	if int(boss["hp"])<=0:
		var age = elapsed-float(boss.get("defeated_at",-10.0))
		if age<0.85:
			var src = Rect2(5*136+4,int(BOSS_SPRITES[kind])*136+4,128,128)
			draw_actor(BOSS_ART,src,p,Rect2(-26,-50,52,52),1,Color(1,1,1,1-clampf((age-0.45)/0.4,0,1)))
		return
	if kind=="mole" and bool(boss["active"]) and u<0.12:
		px(Rect2(p-Vector2(16,20),Vector2(32,6)),"#906448")
	else:
		var tint = Color("#fff1c0") if float(boss["stun"])>0 and int(elapsed*14)%2==0 else Color.WHITE
		var src = Rect2(boss_frame()*136+4,int(BOSS_SPRITES[kind])*136+4,128,128)
		draw_actor(BOSS_ART,src,p,Rect2(-26,-50,52,52),-1 if pos.x<p.x else 1,tint)
	if bool(boss["active"]):
		for i in range(int(boss["max_hp"])):
			px(Rect2(p.x-22+i*6,p.y-52,5,3),"#d9614e" if i<int(boss["hp"]) else "#453141")
		if not bool(boss["vulnerable"]) and u<0.25:
			px(Rect2(p.x-1,p.y-58,3,7),"#f4d16e")
		if kind=="fat_cat" and u>=0.52 and u<0.82:
			var home: Vector2 = boss["home"]
			for side in [-1,1]:
				var w = home+Vector2(side*(u-0.52)*250,-10)
				px(Rect2(w-Vector2(8,0),Vector2(16,10)),"#bb5d43")
				px(Rect2(w-Vector2(5,2),Vector2(10,4)),"#e9b05f")

func draw_player() -> void:
	if cover:
		draw_texture_rect(CRATE_ART,Rect2(pos.round()-Vector2(8,16),Vector2(16,16)),false)
		return
	if immunity>0 and int(elapsed*14)%2==1:
		return
	var frame = 0
	if carrying:
		frame = 4
	elif not grounded:
		frame = 2
	elif absf(velocity.x)>12:
		frame = [0,1,3,1][int(elapsed*12)%4]
	var src = Rect2(frame*32,32 if dale else 0,32,32)
	if hero_texture!=null:
		if facing==1:
			draw_texture_rect_region(hero_texture,Rect2(pos.round()-Vector2(16,32),Vector2(32,32)),src)
		else:
			draw_set_transform(world_origin()+Vector2(pos.x*world_sx(),pos.y*world_sy()),0,Vector2(-world_sx(),world_sy()))
			draw_texture_rect_region(hero_texture,Rect2(-16,-32,32,32),src)
			world_transform()
	if carrying:
		draw_texture_rect(CRATE_ART,Rect2(pos.round()-Vector2(8,39),Vector2(16,16)),false)

func world_left() -> float:
	return maxf(0,(VIEW_W-world_width))

func draw_bonus_round() -> void:
	# The original single-player intermission is a night-city scene, not
	# the green two-player basketball room. Keep tested round coordinates
	# and map the visuals vertically to the stock-style floor composition.
	px(Rect2(0,0,960,540),"#082a78")
	for i in range(38):
		var star_x = (i*163+19)%960
		var star_y = 123+(i*47)%138
		px(Rect2(star_x,star_y,2,2),"#f2ebff" if i%5==0 else "#6e91c6")
	for i in range(18):
		var x = i*58-15
		var h = 63+(i*43)%174
		var w = 34+(i*13)%31
		var y = 430-h
		px(Rect2(x+6,y-5,w-12,5),"#050a19")
		px(Rect2(x,y,w,h),"#050a19")
		for wy in range(y+12,423,13):
			for wx in range(x+6,x+w-5,8):
				if (wx*3+wy+i)%7<4:
					px(Rect2(wx,wy,2,4),["#5474cb","#cacb51","#8133c8"][(i+wx+wy)%3])
	# Neon header and bright horizontal floor strips, constant for every stage.
	px(Rect2(0,8,960,83),"#552481")
	px(Rect2(0,12,960,5),"#e0e9fb")
	px(Rect2(0,20,960,63),"#a51abb")
	for x in range(0,960,8):
		for y in range(23,80,8):
			px(Rect2(x,y,2,2),"#e783d6")
	px(Rect2(0,83,960,4),"#fff0f8")
	text_at(Vector2(312,63),"БОНУСНАЯ ИГРА",34,Color("#fff6fd"))
	text_at(Vector2(454,119),"%02d"%maxi(0,ceili(10.0-bonus_round.clock)),25,Color("#ffffff"))
	px(Rect2(0,430,960,110),"#7325e6")
	px(Rect2(0,430,960,3),"#fff9ff")
	px(Rect2(0,437,960,3),"#bd95fb")
	px(Rect2(0,443,960,4),"#f4cbff")
	for x in range(8,960,24):
		px(Rect2(x,419,3,4),"#f7f3ff")
	for i in range(3):
		var x = roundf(bonus_round.target_x(i))
		var y = roundf(BonusRound.TARGET_Y*1.15+10)
		var ribbon_color = ["#d9e7ff","#ffdb69","#ff9c99"][i]
		# A ribbon with a compact prize, rather than a large UI card.
		px(Rect2(x-24,y-6,48,7),"#220f3a")
		px(Rect2(x-22,y-5,44,4),"#e88a47")
		px(Rect2(x-22,y-5,12,1),"#fff1c6")
		if i<2:
			draw_texture_rect_region(REWARD_ART,Rect2(x-17,y-39,34,34),Rect2(160,0,40,40),Color(ribbon_color))
			text_at(Vector2(x-6,y+19),str(i+1),17,Color("#fff8e9"))
		else:
			px(Rect2(x-12,y-27,10,9),"#ffae9f")
			px(Rect2(x+2,y-27,10,9),"#ffae9f")
			px(Rect2(x-10,y-18,20,7),"#f36a66")
			px(Rect2(x-5,y-11,10,5),"#f36a66")
	var foot = Vector2(roundf(bonus_round.x),430)
	if hero_texture!=null:
		var frame = 4 if bonus_round.holding else 0
		draw_set_transform(foot,0,Vector2(2*bonus_round.facing,2))
		draw_texture_rect_region(hero_texture,Rect2(-16,-32,32,32),Rect2(frame*32,32 if dale else 0,32,32))
		draw_set_transform(Vector2.ZERO)
	if bonus_round.result.is_empty():
		var b = Vector2(roundf(bonus_round.ball_x),416.0 if not bonus_round.holding and not bonus_round.flying else roundf(bonus_round.ball_y*1.15+10))
		px(Rect2(b-Vector2(14,10),Vector2(28,20)),"#682134")
		px(Rect2(b-Vector2(10,14),Vector2(20,28)),"#682134")
		px(Rect2(b-Vector2(10,10),Vector2(20,20)),"#db3e2e")
		px(Rect2(b-Vector2(6,9),Vector2(8,5)),"#ffbe8e")
		if bonus_round.clock<2.0:
			text_at(Vector2(306,476),"B — взять / бросить   ↑ — пропустить",18,Color("#f9eaff"))
	else:
		var result_text = {"one":"+1 жизнь","two":"+2 жизни","heart":"+1 сердце","miss":"В другой раз!","skip":"Продолжаем!"}
		text_at(Vector2(340,280),str(result_text.get(bonus_round.result,"")),27,Color("#fff7db"))
	if bool(reward_summary.get("badge",false)):
		draw_texture_rect_region(REWARD_ART,Rect2(34,98,36,36),Rect2(200,0,40,40))
		text_at(Vector2(78,123),str(badges),19,Color("#fff6e2"))

func draw_settings() -> void:
	draw_rect(Rect2(0,0,960,540),Color(0.07,0.06,0.10,0.78))
	px(Rect2(205,39,550,456),"#2c293a")
	px(Rect2(205,39,550,4),"#d0a16c")
	text_at(Vector2(230,83),"СОСТОЯНИЕ" if quick_only else "МЕНЮ",28,Color("#ffe3a2"))
	var rows = settings_rows()
	for i in range(rows.size()):
		var y = 106+i*48
		var disabled = i==2 and not FileAccess.file_exists(quick_path)
		px(Rect2(220,y,520,42),"#40394a" if disabled else ("#745341" if settings_index==i else "#494052"))
		text_at(Vector2(240,y+28),str(rows[i]),21,Color("#a6a0ad") if disabled else Color("#fff0cc"))
	if quick_only:
		text_at(Vector2(243,291),"Дейл" if dale else "Чип",23,Color("#fff0cc"))
		text_at(Vector2(243,327),"Жизни: %d    Здоровье: %d/%d"%[lives,hp,max_hp],21,Color("#fff0cc"))
		text_at(Vector2(243,363),"R/R: %d/50    Медали: %d"%[rr_count,badges],21,Color("#fff0cc"))
		text_at(Vector2(243,399),"Очки: %06d"%score,21,Color("#fff0cc"))
	if not settings_notice.is_empty():
		text_at(Vector2(230,473),settings_notice,18,Color("#f5d690"))


func draw_overlay() -> void:
	if editing:
		draw_controls()
	elif settings_open:
		draw_settings()
	elif not menu and not finished:
		draw_controls()
		if pause_in_game:
			px(Rect2(375,217,210,75),"#292535")
			text_at(Vector2(414,263),"ПАУЗА",30,Color("#ffe3a0"))


func _draw() -> void:
	if font==null:
		return
	if bonus_round.active and not menu:
		draw_bonus_round()
		draw_overlay()
		return
	draw_rect(Rect2(0,0,960,540),Color("#201e2b"))
	world_transform()
	for room in rooms:
		var x = float(room["offset"])
		if x+256>=render_camera()-2 and x<=render_camera()+visible_world()+2:
			draw_room(room)
	for p in pits:
		if p.position.x>=render_camera()-16 and p.position.x<render_camera()+visible_world():
			var x = p.position.x+int(fposmod(elapsed*22,8))
			px(Rect2(x,p.position.y+2,7,2),"#80b8b2" if stage_index==3 else "#cf8753")
	for m in mechanisms:
		draw_mechanism(m)
	for d in doors:
		sprite(10,Rect2(Vector2(d["p"])-Vector2(16,31),Vector2(32,32)))
	for p in checkpoints:
		sprite(11,Rect2(p-Vector2(16,31),Vector2(32,32)),Color("#ffe3a3") if checkpoint.distance_to(p)<3 else Color.WHITE)
	for p in exits:
		var blocked = not boss.is_empty() and int(boss["hp"])>0
		sprite(10,Rect2(p-Vector2(16,31),Vector2(32,32)),Color("#665963") if blocked else Color("#f9df98"))
	if not boss.is_empty() and int(boss["hp"])>0:
		for y in range(72,208,12):
			px(Rect2(gate_x,y,5,11),"#9d7160")
	for p in bonuses:
		var item: Dictionary = reward_items.get(p,{})
		if not item.is_empty():
			var icon_index = Rewards.ITEMS.find(str(item["kind"]))
			var size = 14.0 if icon_index==0 else 17.0
			var bob = roundf(sin(elapsed*4+p.x)*1.5)
			draw_texture_rect_region(REWARD_ART,Rect2(p-Vector2(size/2,size/2+bob),Vector2(size,size)),Rect2(icon_index*40,0,40,40))
	if monty_pos!=Vector2.INF:
		var tint = Color("#b5aaa1") if collected_rewards.has("monty:B01") else Color.WHITE
		draw_texture_rect(MONTY_ART,Rect2(monty_pos-Vector2(18,34),Vector2(36,36)),false,tint)
	for e in enemies:
		draw_enemy(e)
	for c in crates:
		draw_texture_rect(CRATE_ART,Rect2(Vector2(c["p"]).round()-Vector2(8,8),Vector2(16,16)),false)
	for fragment in crate_breaks:
		var age = elapsed-float(fragment["born"])
		var center: Vector2 = fragment["p"]
		for i in range(6):
			var dx = float(i-3)*34.0
			var dy = -45.0-float(i%3)*26.0
			var p = (center+Vector2(dx*age,dy*age+220.0*age*age)).round()
			px(Rect2(p,Vector2(3,2)),["#fcad72","#c84931","#fff1d2"][i%3])
	for shot in shots:
		var p: Vector2 = Vector2(shot["p"]).round()
		var color = "#c29a68" if str(shot["kind"])=="rock" else ("#a5bac1" if str(shot["kind"])=="bolt" else "#f38b43")
		px(Rect2(p-Vector2(3,3),Vector2(7,7)),color)
		px(Rect2(p-Vector2(1,2),Vector2(4,3)),"#fff0bd")
	draw_boss()
	draw_player()
	draw_set_transform(Vector2.ZERO)
	draw_hud()
	if menu or finished:
		draw_menu()
	if not dialogue_lines.is_empty():
		draw_dialogue()
	draw_overlay()

func draw_dialogue() -> void:
	var line: Array = dialogue_lines[dialogue_index]
	px(Rect2(80,370,800,132),"#251f2b")
	px(Rect2(80,370,800,4),"#d0a36d")
	px(Rect2(80,498,800,4),"#d0a36d")
	text_at(Vector2(102,400),str(line[0]),23,Color("#efbd7c"))
	text_at(Vector2(102,443),str(line[1]),26,Color("#fff0cc"))
	text_at(Vector2(605,483),"Далее ▶  %d/%d"%[dialogue_index+1,dialogue_lines.size()],17,Color("#cdb69a"))

func draw_hud() -> void:
	# A compact translucent overlay: no level, room or character names.
	draw_rect(Rect2(6,5,353,43),Color(0.09,0.07,0.12,0.72))
	for i in range(max_hp):
		var x = 14+i*23
		var color = "#ef7562" if i<hp else "#57414c"
		px(Rect2(x,15,8,8),color)
		px(Rect2(x+10,15,8,8),color)
		px(Rect2(x+2,23,14,5),color)
		px(Rect2(x+6,28,6,4),color)
	text_at(Vector2(135,32),"×%d"%lives,20,Color("#fff0c1"))
	draw_texture_rect_region(REWARD_ART,Rect2(190,9,29,29),Rect2(0,0,40,40))
	text_at(Vector2(221,32),"%02d"%rr_count,20,Color("#fff0c1"))
	draw_texture_rect_region(REWARD_ART,Rect2(283,9,29,29),Rect2(200,0,40,40))
	text_at(Vector2(314,32),str(badges),20,Color("#fff0c1"))

func draw_controls() -> void:
	var labels = ["◀","▶","A","B","↑","↓","Ⅱ","SEL","☰"]
	for i in range(9):
		if i<6 and not touch_visible():
			continue
		if i>=6 and (menu or finished) and not editing:
			continue
		var point: Vector2 = buttons[i]
		var radius = float(radii[i])
		var alpha = float(alphas[i])
		var color = Color(0.10,0.09,0.14,alpha)
		if i<6 and down(i):
			color = Color(0.66,0.39,0.23,alpha)
		draw_circle(point,radius,color)
		draw_arc(point,radius,0,TAU,32,Color(1,0.89,0.71,alpha),1.5,true)
		if editing and selected_button==i:
			draw_arc(point,radius+4,0,TAU,32,Color("#f8ce81"),3,true)
		var label = str(labels[i])
		var n = maxi(11,int(radius*(0.66 if i>=6 else 0.75)))
		var width = font.get_string_size(label,HORIZONTAL_ALIGNMENT_LEFT,-1,n).x
		text_at(point+Vector2(-width/2,n*0.33),label,n,Color(1,0.96,0.83,0.93))
	if editing:
		px(Rect2(195,55,570,91),"#302b3d")
		for rect in [Rect2(205,61,72,48),Rect2(283,61,72,48),Rect2(361,61,130,48),Rect2(497,61,112,48),Rect2(615,61,140,48)]:
			px(rect,"#5a4653")
		text_at(Vector2(230,94),"−",27)
		text_at(Vector2(308,94),"+",27)
		text_at(Vector2(370,93),"Прозр. %d%%"%int(float(alphas[selected_button])*100),17)
		text_at(Vector2(518,93),"Сброс",19)
		text_at(Vector2(645,93),"Готово",20)
		text_at(Vector2(206,133),"Перетащите любую кнопку • размер и прозрачность",18)

func draw_menu() -> void:
	draw_rect(Rect2(0,0,960,540),Color(0.10,0.08,0.14,0.90))
	text_at(Vector2(227,111),"CHIP ’N DALE",56,Color("#eec47c"))
	text_at(Vector2(232,154),"RESCUE RANGERS 2",36,Color("#f8dfaf"))
	text_at(Vector2(250,193),"Операция «Золотой ход»",31,Color("#dfad6d"))
	if finished:
		text_at(Vector2(316,202),"Кампания завершена!",24,Color("#f5d9a1"))
	for i in range(5):
		var y = 212+i*53
		var available = (i!=1 or has_save) and (i!=4 or FileAccess.file_exists(quick_path))
		px(Rect2(245,y,470,45),"#6b4c42" if available else "#403543")
		px(Rect2(245,y,470,3),"#d4a36a" if menu_index==i else "#927458")
		if menu_index==i:
			px(Rect2(245,y,5,45),"#f6d29a")
		var title = ["Золотой ход — новая игра","Продолжить","Герой: "+("Дейл" if dale else "Чип"),"Оригинальная кампания","Быстрая загрузка"][i]
		text_at(Vector2(273,y+32),title,24,Color("#f9e3b2"))
	text_at(Vector2(245,505),menu_notice if not menu_notice.is_empty() else "12 новых уровней • 4 босса • оригинальная игра",16,Color("#c3ac99"))

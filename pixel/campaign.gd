extends Node2D
# Native pixel campaign. Gameplay coordinates are authored 16-pixel cells,
# rendering is 2x nearest-neighbour; no emulator or ROM runs in the app.
const Data = preload("res://pixel/campaign_data.gd")
const EnvironmentBackdrop = preload("res://pixel/environment_backdrop.gd")
const EnvironmentMotion = preload("res://pixel/environment_motion.gd")
const PalHero = preload("res://pixel/pal_hero.gd")
const Dialogue = preload("res://pixel/dialogue_ru.gd")
const EXIT_DIALOGUE = {0:"bakery_trail",1:"cellar_exit",2:"mole_defeated",3:"sewer_exit",4:"station_exit",5:"zipper_rescue",6:"scrapyard_exit",7:"assembly_exit",8:"robot_defeated",9:"tower_exit",10:"airship_exit",11:"finale"}
const ROOM_ART = [
	preload("res://pixel/art/classic_rooms_0.svg"), preload("res://pixel/art/classic_rooms_1.svg"),
	preload("res://pixel/art/classic_rooms_2.svg"), preload("res://pixel/art/classic_rooms_3.svg")]
const OBJECT_ART = preload("res://pixel/art/objects.svg")
const ACTOR_MOTION_ART = preload("res://pixel/art/actors_pixel_v2.svg")
const ThemedEnemies = preload("res://pixel/themed_enemies.gd")
const EnemyProfiles = preload("res://pixel/enemy_profiles.gd")
const VIEW_W = 480.0
const WORLD_H = 240.0
const CELL = 16
const SPEED = 96.0
const GRAVITY = 760.0
const JUMP = -286.0
const SAVE_PATH = "user://golden_move.cfg"
const CONTROLS_PATH = "user://golden_move_controls.cfg"
const DEFAULT_BUTTONS = [Vector2(70,473), Vector2(158,473), Vector2(890,450), Vector2(790,480), Vector2(690,413), Vector2(690,500)]
const ACTOR_ROOMS = [[0,1,3],[2,5],[2,6],[1,3,7],[3,5],[1,2,6],[2,6],[2,1,3,7],[1,3,5],[1,3,5],[2,5,7],[1,7,2]]
const BOSS_ROOMS = {2:8,5:8,8:7,11:8}
const BOSS_NAMES = {"mole":"Крот","mepps":"Меппс","robo_cat":"Робо-кот","fat_cat":"Толстопуз"}
const BOSS_SPRITES = {"mole":4,"mepps":5,"robo_cat":6,"fat_cat":7}
var data: Dictionary = Data.load_data()
var hero_texture: ImageTexture
var box_texture: ImageTexture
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
var app_focused = true
# Approved stock-only PAL area assignments, in authored stage order.
const STAGE_CUES = [3,7,8,4,11,5,7,6,9,6,5,12]
const FIGHT_CUES = {2:0x1e,5:0x1e,8:0x0e,11:0x1f}
var used_checkpoints: Dictionary = {}
var enemy_defeats: Array[Dictionary] = []
var gate_x = INF
var world_width = 256.0
class Runner:
	var pos := Vector2(24,208)
	var velocity := Vector2.ZERO
	var grounded := false
	var facing := 1
	var coyote := 0.0
	var jump_buffer := 0.0
	var hp := 3
	var immunity := 0.0
	var recoil_time := 0.0
	var carrying := false
	var cover := false
	var prev_jump := false
	var prev_action := false
	var prev_up := false
	var visual_walk := 0.0
	var visual_walking := false
	var visual_throw := 0.0
	var visual_land := 0.0
	var visual_crouch := false

var lead := Runner.new()
var partner: Runner

var pos: Vector2:
	get: return lead.pos
	set(value): lead.pos = value
var velocity: Vector2:
	get: return lead.velocity
	set(value): lead.velocity = value
var grounded: bool:
	get: return lead.grounded
	set(value): lead.grounded = value
var facing: int:
	get: return lead.facing
	set(value): lead.facing = value
var coyote: float:
	get: return lead.coyote
	set(value): lead.coyote = value
var jump_buffer: float:
	get: return lead.jump_buffer
	set(value): lead.jump_buffer = value
var hp: int:
	get: return lead.hp
	set(value): lead.hp = value
var immunity: float:
	get: return lead.immunity
	set(value): lead.immunity = value
var recoil_time: float:
	get: return lead.recoil_time
	set(value): lead.recoil_time = value
var carrying: bool:
	get: return lead.carrying
	set(value): lead.carrying = value
var cover: bool:
	get: return lead.cover
	set(value): lead.cover = value
var prev_jump: bool:
	get: return lead.prev_jump
	set(value): lead.prev_jump = value
var prev_action: bool:
	get: return lead.prev_action
	set(value): lead.prev_action = value
var prev_up: bool:
	get: return lead.prev_up
	set(value): lead.prev_up = value
var checkpoint = Vector2(24,208)
var lives = 3
var score = 0
var dale = false
var camera_x = 0.0
var elapsed = 0.0
var menu = true
var finished = false
var editing = false
var buttons: Array = DEFAULT_BUTTONS.duplicate()
var radii: Array = [39.0,39.0,40.0,40.0,28.0,28.0]
var alphas: Array = [0.55,0.55,0.55,0.55,0.48,0.48]
var selected_button = 0
var fingers: Dictionary = {}
var drag: Dictionary = {}
var pad_active = false
var saved_stage = 0
var saved_score = 0
var saved_lives = 3
var has_save = false
var saved_finished = false
var save_path = SAVE_PATH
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
	hero_texture = PalHero.texture()
	box_texture = PalHero.box_texture()
	load_controls()
	read_progress()
	load_stage(0)

func read_progress() -> void:
	var cfg = ConfigFile.new()
	has_save = cfg.load(save_path) == OK
	if has_save:
		saved_stage = clampi(int(cfg.get_value("campaign","stage",0)),0,11)
		saved_score = maxi(0,int(cfg.get_value("campaign","score",0)))
		saved_lives = clampi(int(cfg.get_value("campaign","lives",3)),1,9)
		dale = bool(cfg.get_value("campaign","dale",false))
		saved_finished = bool(cfg.get_value("campaign","finished",false))

func save_progress() -> Error:
	var cfg = ConfigFile.new()
	cfg.set_value("campaign","stage",stage_index)
	cfg.set_value("campaign","score",score)
	cfg.set_value("campaign","lives",lives)
	cfg.set_value("campaign","dale",dale)
	cfg.set_value("campaign","finished",finished)
	var temporary_path = save_path + ".tmp"
	var error = cfg.save(temporary_path)
	if error == OK:
		error = DirAccess.rename_absolute(temporary_path,save_path)
		if error != OK:
			DirAccess.remove_absolute(temporary_path)
	if error != OK:
		push_error("Campaign save failed: " + error_string(error))
		show_message("Не удалось сохранить игру")
		return error
	has_save = true
	saved_finished = finished
	saved_stage = stage_index
	saved_score = score
	saved_lives = lives
	return OK

func start_campaign(resume: bool) -> void:
	menu = false
	finished = resume and has_save and saved_finished
	pause_in_game = false
	dialogue_lines.clear()
	score = saved_score if resume and has_save else 0
	lives = saved_lives if resume and has_save else 3
	hp = 3
	main_snapshot.clear()
	load_stage(saved_stage if resume and has_save else 0)
	if not resume:
		begin_dialogue("intro",false)
		save_progress()

func art_offset(index: int) -> int:
	var result = 0
	for i in range(index):
		result += data["levels"][i]["screens"].size()
	return result

func load_stage(index: int, optional_id: String = "", spawn_override: Vector2 = Vector2(-1,-1)) -> void:
	stage_index = clampi(index,0,11)
	reset_requested = false
	shots.clear()
	enemy_defeats.clear()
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
	recoil_time = 0.0
	lead.visual_walk = 0.0
	lead.visual_walking = false
	lead.visual_throw = 0.0
	lead.visual_land = 0.0
	lead.visual_crouch = false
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
					"b": crates.append({"p":foot-Vector2(0,7),"v":Vector2.ZERO,"thrown":false})
					"e":
						var kind = (stage_index+x+y)%4
						# Two previously unused thematic designs replace duplicate encounters.
						if stage_index==3 and str(screen["id"])=="S08":
							kind = 2
						if stage_index==8 and str(screen["id"])=="S08":
							kind = 3
						enemies.append({"p":foot,"home":foot,"dir":-1,"kind":kind,"phase":float(x)*0.43,"fire":1.0+float(x%3)*0.4,"warning":false,"attack_time":0.0})
					"*": bonuses.append(tile+Vector2(8,8))
					"C": checkpoints.append(foot)
					"D":
						doors.append({"p":foot,"room":str(screen["id"])})
						if is_bonus:
							spawn = foot + Vector2(15,0)
					"X": exits.append(foot)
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
	if partner != null:
		reset_partner()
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
	boss = {"kind":str(rec["boss"]),"hp":int(rec["hp"]),"max_hp":int(rec["hp"]),"home":p,"p":p,"arena":arena_left,"timer":0.0,"stun":0.0,"ammo":0.0,"vulnerable":false,"active":false,"visible":true,"attack":false,"phases":rec["phases"],"phase_time":0.0,"phase_index":0,"phase_clock":0.0}
	gate_x = arena_left+248

func body(p: Vector2) -> Rect2:
	return Rect2(p-Vector2(6,21),Vector2(12,21))

func move_h(amount: float, runner: Runner = null) -> void:
	if runner == null:
		runner = lead
	if absf(amount) < 0.0001:
		return
	var start = body(runner.pos)
	var target_x = runner.pos.x+amount
	# Resolve against the closest face on the swept path. Mutating runner.pos while
	# scanning adjacent blocks can turn a local overlap into a room-wide push.
	for b in blocks:
		if start.end.y<=b.position.y or start.position.y>=b.end.y:
			continue
		if amount>0 and start.end.x<=b.position.x:
			target_x = minf(target_x,b.position.x-6)
		elif amount<0 and start.position.x>=b.end.x:
			target_x = maxf(target_x,b.end.x+6)
	if not is_equal_approx(target_x,runner.pos.x+amount):
		runner.velocity.x = 0
	runner.pos.x = target_x
	var right_bound = world_width-7
	if not boss.is_empty() and int(boss["hp"])>0:
		right_bound = minf(right_bound,gate_x-7)
	var left_bound = 7.0
	if partner != null:
		var other = partner if runner == lead else lead
		left_bound = maxf(left_bound, minf(runner.pos.x, other.pos.x - (VIEW_W-40)))
		right_bound = minf(right_bound, maxf(runner.pos.x, other.pos.x + (VIEW_W-40)))
	runner.pos.x = clampf(runner.pos.x,left_bound,right_bound)

func move_v(amount: float, runner: Runner = null) -> void:
	if runner == null:
		runner = lead
	var old = runner.pos.y
	var target = runner.pos.y+amount
	runner.grounded = false
	if amount >= 0:
		var land = INF
		for b in blocks:
			if runner.pos.x+6>b.position.x and runner.pos.x-6<b.end.x and old<=b.position.y+0.12 and target>=b.position.y:
				land = minf(land,b.position.y)
		for b in ledges:
			if runner.pos.x+6>b.position.x and runner.pos.x-6<b.end.x and old<=b.position.y+0.12 and target>=b.position.y:
				land = minf(land,b.position.y)
		for m in mechanisms:
			if m["kind"] == "moving_platform":
				var b: Rect2 = m["rect"]
				if runner.pos.x+6>b.position.x and runner.pos.x-6<b.end.x and old<=b.position.y+0.12 and target>=b.position.y:
					land = minf(land,b.position.y)
		if land < INF:
			target = land
			runner.velocity.y = 0
			runner.grounded = true
	else:
		var limit = -INF
		for b in blocks:
			if runner.pos.x+6>b.position.x and runner.pos.x-6<b.end.x and old-21>=b.end.y-0.1 and target-21<=b.end.y:
				limit = maxf(limit,b.end.y+21)
		if limit > -INF:
			target = limit
			runner.velocity.y = 0
	runner.pos.y = target

func reset_partner() -> void:
	partner = Runner.new()
	partner.pos = pos + Vector2(0,-24)
	partner.immunity = 0.8

func runners() -> Array[Runner]:
	var active: Array[Runner] = [lead]
	if partner != null:
		active.append(partner)
	return active

func nearest_runner(point: Vector2) -> Runner:
	if partner != null and partner.pos.distance_squared_to(point) < pos.distance_squared_to(point):
		return partner
	return lead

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
				for runner in runners():
					if runner.grounded and absf(runner.pos.y-old_rect.position.y)<1.5 and runner.pos.x+5>old_rect.position.x and runner.pos.x-5<old_rect.end.x:
						var delta = r.position-old_rect.position
						# Publish new rect before vertical sweep, or old top blocks downward carry.
						m["rect"] = r
						move_h(delta.x,runner)
						if absf(delta.y)>0.001:
							move_v(delta.y,runner)
						# Keep feet on the new top when the ceiling did not stop the carry.
						if absf(runner.pos.y-r.position.y)<2:
							runner.pos.y = r.position.y
							runner.grounded = true
				m["active"] = true
			"conveyor":
				m["active"] = true
				for runner in runners():
					if runner.grounded and runner.pos.x+5>r.position.x and runner.pos.x-5<r.end.x and absf(runner.pos.y-r.end.y)<2:
						move_h((1.0 if int(params[0])==0 else -1.0)*float(params[1])*12.0*dt,runner)
			"wind_gust":
				for runner in runners():
					if m["active"] and body(runner.pos).intersects(r):
						move_h((1.0 if int(params[2])==0 else -1.0)*45*dt,runner)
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

func damage(fall: bool = false, runner: Runner = null) -> void:
	if runner == null:
		runner = lead
	if not fall and (runner.immunity>0 or runner.cover):
		return
	runner.hp -= 1
	runner.immunity = 1.25
	if runner.hp <= 0:
		lives -= 1
		runner.hp = 3
		fall = true
		if lives <= 0:
			reset_requested = true
			return
	if fall:
		shots.clear()
		runner.pos = checkpoint
		runner.velocity = Vector2.ZERO
		runner.carrying = false
		runner.cover = false
		runner.grounded = false
		runner.recoil_time = 0.0
	else:
		runner.velocity = Vector2(-runner.facing*112,-150)
		runner.recoil_time = 0.16

func show_message(s: String) -> void:
	message = s
	message_time = 2.0

func use_crate(up: bool, runner: Runner = null) -> void:
	if runner == null:
		runner = lead
	if runner.carrying:
		var v = Vector2(0,-270) if up else Vector2(runner.facing*208,-58)
		var p = runner.pos + (Vector2(0,-32) if up else Vector2(runner.facing*14,-15))
		crates.append({"p":p,"v":v,"thrown":true})
		runner.carrying = false
		runner.cover = false
		return
	for i in range(crates.size()):
		if not bool(crates[i]["thrown"]) and runner.pos.distance_to(Vector2(crates[i]["p"])+Vector2(0,7)) < 30:
			crates.remove_at(i)
			runner.carrying = true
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
		var gravity = float(shot.get("gravity",230.0 if str(shot["kind"]) in ["rock","bolt"] else 0.0))
		v.y += gravity*dt
		p += v*dt
		shot["p"] = p
		shot["v"] = v
		shot["life"] = float(shot["life"])-dt
		var hit = false
		for b in blocks:
			if b.has_point(p):
				hit = true
				break
		for runner in runners():
			if body(runner.pos).grow(2).has_point(p):
				damage(false,runner)
				hit = true
				break
		if reset_requested:
			return
		if i<shots.size() and (hit or float(shot["life"])<=0 or p.y>250 or p.y<0):
			shots.remove_at(i)

func tick_enemies(dt: float) -> void:
	for e in enemies:
		var p: Vector2 = e["p"]
		var home: Vector2 = e["home"]
		var target = nearest_runner(p).pos
		if absf(p.x-target.x)>VIEW_W+40:
			continue
		var kind = int(e["kind"])
		var profile = EnemyProfiles.profile(stage_index,kind)
		var effect = str(profile[9])
		var distance = absf(p.x-target.x)
		var in_attack_range = distance<float(profile[2]) and absf(target.y-p.y)<float(profile[3])
		var warning_time = float(profile[4])
		var cooldown = float(profile[5])
		var ready_floor = warning_time if not in_attack_range else 0.0
		e["fire"] = maxf(ready_floor,float(e.get("fire",1.0))-dt)
		var old_attack = float(e.get("attack_time",0.0))
		e["attack_time"] = maxf(0.0,old_attack-dt)
		e["recovery_time"] = maxf(0.0,float(e.get("recovery_time",0.0))-dt)
		if old_attack>0.0 and float(e["attack_time"])<=0.0:
			e["recovery_time"] = 6.0/50.0
		e["warning"] = false
		var speed = float(profile[0])
		# Contact enemies now announce a short rush; other actors use a
		# profile-specific shot and pause briefly during the release pose.
		if in_attack_range:
			var cd = float(e["fire"])
			e["warning"] = cd>0.0 and cd<warning_time
			if cd<=0.0:
				e["dir"] = 1 if target.x>=p.x else -1
				e["attack_time"] = 0.42 if kind==0 else 0.22
				e["recovery_time"] = 0.0
				e["fire"] = cooldown
				if kind!=0:
					var v = EnemyProfiles.projectile(effect,kind,float(profile[1]),float(e["dir"]))
					var before = shots.size()
					add_shot(p-Vector2(0,8 if kind==3 else 13),v,"bolt" if kind==1 else "spark",2.0)
					if shots.size()>before:
						shots.back()["effect"] = effect
						shots.back()["gravity"] = EnemyProfiles.gravity_for(effect,kind)
		if kind==0 and float(e["attack_time"])>0.0:
			speed = float(profile[1])
		elif bool(e["warning"]) or (kind!=0 and float(e["attack_time"])>0.0):
			speed *= 0.45
		var old_x = p.x
		var nx = p.x+float(e["dir"])*speed*dt
		if absf(nx-home.x)>float(profile[6]) or (kind!=3 and not support_near(Vector2(nx,p.y))):
			e["dir"] = -int(e["dir"])
		else:
			p.x = nx
		if kind==3:
			p.y = home.y+sin(elapsed*float(profile[8])+float(e["phase"]))*float(profile[7])
		e["moving"] = absf(p.x-old_x)>0.001 or kind==3
		if bool(e["moving"]):
			e["anim_clock"] = float(e.get("anim_clock",0.0))+dt
		else:
			e["anim_clock"] = 0.0
		e["p"] = p
		for runner in runners():
			if body(runner.pos).intersects(Rect2(p-Vector2(9,17),Vector2(18,17))):
				damage(false,runner)
				if reset_requested:
					return

func boss_bounds() -> Rect2:
	var p: Vector2 = boss.get("p",Vector2.ZERO)
	return Rect2(p-Vector2(19,38),Vector2(38,38))

func tick_boss(dt: float) -> void:
	if boss.is_empty() or int(boss["hp"])<=0:
		return
	var arena = float(boss["arena"])
	if maxf(pos.x,partner.pos.x if partner != null else pos.x) < arena-20:
		return
	if stage_index==11 and not shown_final_intro:
		shown_final_intro = true
		begin_dialogue("final_boss_intro",false)
		return
	boss["active"] = true
	boss["timer"] = float(boss["timer"])+dt
	boss["stun"] = maxf(0,float(boss["stun"])-dt)
	boss["ammo"] = float(boss["ammo"])+dt
	var phase_index = 1 if int(boss["hp"])*2<=int(boss["max_hp"]) else 0
	var phase: Dictionary = boss["phases"][phase_index]
	var duration = maxf(1.0,float(phase["duration"])/48.0)
	# A phase transition must not skip the warning/attack window or teleport
	# the boss just because the next phase has a different cycle length.
	if int(boss.get("phase_index",0))!=phase_index:
		boss["phase_index"] = phase_index
		boss["phase_clock"] = 0.0
		boss["phase_time"] = 0.0
	var clock = float(boss.get("phase_clock",0.0))+dt
	boss["phase_clock"] = clock
	var u = fposmod(clock,duration)/duration
	var previous = float(boss["phase_time"])
	boss["phase_time"] = u
	var warning_end = clampf(float(phase["telegraph"])/float(phase["duration"]),0.18,0.34)
	var vulnerable_start = clampf(1.0-float(phase["vulnerable"])/float(phase["duration"]),0.48,0.7)
	boss["vulnerable"] = u>=vulnerable_start
	boss["attack"] = u>=warning_end and u<vulnerable_start
	var home: Vector2 = boss["home"]
	var p = home
	var kind = str(boss["kind"])
	match kind:
		"mole":
			p.x = home.x+sin(floor(clock/duration)*1.8)*36
			p.y = home.y+18*(1.0-clampf((u-0.12)*7,0,1))
		"mepps":
			p.x = home.x+sin(u*TAU)*37
			if u>0.18 and u<0.63:
				p.y -= sin((u-0.18)/0.45*PI)*41
		"robo_cat":
			if u>0.22 and u<0.58:
				p.x = home.x+lerpf(-51,51,(u-0.22)/0.36)
			elif u>=0.58:
				p.x = home.x+51*(1.0-(u-0.58)/0.42)
		"fat_cat":
			if u>0.15 and u<0.52:
				p.y -= sin((u-0.15)/0.37*PI)*38
	boss["p"] = p
	if previous<warning_end and u>=warning_end:
		var aim = signf(nearest_runner(p).pos.x-p.x)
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
	if not (kind=="mole" and u<0.12):
		for runner in runners():
			if body(runner.pos).intersects(boss_bounds()):
				damage(false,runner)
	if kind=="fat_cat" and u>=0.52 and u<0.82:
		var wave_distance = (u-0.52)*250
		for side in [-1,1]:
			var wave = Rect2(home+Vector2(side*wave_distance-8,-10),Vector2(16,10))
			for runner in runners():
				if body(runner.pos).intersects(wave):
					damage(false,runner)
	# Always make throwable ammunition available; no soft lock after missed throws.
	if float(boss["ammo"])>2.5:
		boss["ammo"] = 0.0
		var nearby = 0
		for c in crates:
			var cp: Vector2 = c["p"]
			if not bool(c["thrown"]) and cp.x >= arena and cp.x <= arena+256 and support_near(cp+Vector2(0,7)):
				nearby += 1
		# Count only grounded, reachable ammunition, never spent projectiles.
		# Refill two distinct positions rather than stacking crates at one point.
		if nearby < 2:
			for dx in [30.0,66.0,96.0,194.0,222.0]:
				var x = arena+dx
				var y = surface_at(x,156)
				if y>=232:
					continue
				var cp = Vector2(x,y-7)
				var occupied = false
				for c in crates:
					if Vector2(c["p"]).distance_to(cp)<20:
						occupied = true
						break
				if occupied or boss_bounds().grow(4).has_point(cp):
					continue
				crates.append({"p":cp,"v":Vector2.ZERO,"thrown":false})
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
				enemy_defeats.append({
					"p": enemies[j]["p"], "kind": enemies[j]["kind"],
					"dir": signf(v.x), "start": elapsed,
				})
				enemies.remove_at(j)
				score += 100
				hit = true
				break
		if not hit and not boss.is_empty() and bool(boss["active"]) and int(boss["hp"])>0 and Rect2(p-Vector2(6,6),Vector2(12,12)).intersects(boss_bounds()):
			if bool(boss["vulnerable"]) and float(boss["stun"])<=0:
				boss["hp"] = int(boss["hp"])-1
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
			crates.remove_at(i)
		else:
			c["p"] = p
			c["v"] = v

func enter_door(runner: Runner = null) -> void:
	if runner == null:
		runner = lead
	for d in doors:
		if runner.pos.distance_to(Vector2(d["p"]))>25:
			continue
		if not bonus_id.is_empty() and not main_snapshot.is_empty():
			var s = main_snapshot.duplicate(true)
			main_snapshot.clear()
			load_stage(stage_index,"",s["pos"])
			enemies.assign(s["enemies"])
			crates.assign(s["crates"])
			bonuses.assign(s["bonuses"])
			checkpoint = s["checkpoint"]
			used_checkpoints = s.get("used_checkpoints",{})
			boss = s["boss"]
			elapsed = float(s["elapsed"])
			carrying = bool(s["carrying"])
			if partner != null:
				partner.carrying = bool(s.get("partner_carrying",false))
			immunity = 0.8
			show_message("Возвращение")
			return
		for link in level["links"]:
			if str(link["from"])==str(d["room"]) and str(link["type"])=="optional":
				main_snapshot = {"used_checkpoints":used_checkpoints.duplicate(),"pos":pos,"enemies":enemies.duplicate(true),"crates":crates.duplicate(true),"bonuses":bonuses.duplicate(),"checkpoint":checkpoint,"boss":boss.duplicate(true),"elapsed":elapsed,"carrying":carrying}
				main_snapshot["partner_carrying"] = partner != null and partner.carrying
				load_stage(stage_index,str(link["to"]))
				show_message("Секретная комната")
				return

func next_stage() -> void:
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
	dialogue_index += 1
	if dialogue_index >= dialogue_lines.size():
		dialogue_lines = []
		var go = dialogue_next
		dialogue_next = false
		if go:
			advance_stage()

func advance_stage() -> void:
	if stage_index==11:
		finished = true
		score += 1000
		save_progress()
		return
	hp = mini(3,hp+1)
	main_snapshot.clear()
	load_stage(stage_index+1)
	if save_progress() == OK:
		show_message(str(level["title"]))

func tick_markers(up_edge: bool, partner_up: bool = false) -> bool:
	for i in range(bonuses.size()-1,-1,-1):
		for runner in runners():
			if body(runner.pos).grow(4).has_point(bonuses[i]):
				score += 50
				bonuses.remove_at(i)
				break
	for runner in runners():
		var pressed_up = up_edge if runner == lead else partner_up
		for p in checkpoints:
			if runner.grounded and runner.pos.distance_to(p)<18 and checkpoint.distance_to(p)>3:
				checkpoint = p
				checkpoint_flash = 1.0
				if not used_checkpoints.has(p):
					used_checkpoints[p] = true
					runner.hp = mini(3,runner.hp+1)
				show_message("Контрольная точка")
		if pressed_up:
			var old_bonus = bonus_id
			enter_door(runner)
			if old_bonus != bonus_id:
				lead.prev_up = true
				if partner != null:
					partner.prev_up = true
				return true
		if bonus_id.is_empty() and (boss.is_empty() or int(boss["hp"])<=0):
			for p in exits:
				if runner.pos.distance_to(p)<24 and (runner.grounded or pressed_up):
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
func tick(dt: float, controls: Array, partner_controls: Array = []) -> void:
	if reset_requested:
		lives = 3
		main_snapshot.clear()
		load_stage(stage_index)
		immunity = 1.25
		show_message("Попробуй ещё раз")
		return
	if menu or editing or finished or pause_in_game:
		return
	if not dialogue_lines.is_empty():
		var pressed_now = bool(controls[2]) or bool(controls[3]) or bool(controls[4])
		if partner != null and not partner_controls.is_empty():
			pressed_now = pressed_now or bool(partner_controls[2]) or bool(partner_controls[3]) or bool(partner_controls[4])
		if pressed_now and not dialogue_pressed:
			advance_dialogue()
		dialogue_pressed = pressed_now
		return
	elapsed += dt
	while not enemy_defeats.is_empty() and elapsed-float(enemy_defeats[0]["start"])>=0.28:
		enemy_defeats.pop_front()
	checkpoint_flash = maxf(0,checkpoint_flash-dt)
	message_time = maxf(0,message_time-dt)
	for runner in runners():
		runner.immunity = maxf(0,runner.immunity-dt)
	tick_mechanisms(dt)
	var lead_step = tick_runner(lead,dt,controls)
	if lead_step < 0 and partner == null:
		return
	var partner_step = 0
	if partner != null:
		partner_step = tick_runner(partner,dt,partner_controls)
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
	if tick_markers(lead_step == 1,partner_step == 1):
		return
	var focus_x = pos.x-VIEW_W*0.42
	if partner != null:
		focus_x = (pos.x+partner.pos.x-VIEW_W)*0.5
	camera_x = clampf(focus_x,0,maxf(0,world_width-VIEW_W))

func tick_runner(runner: Runner, dt: float, controls: Array) -> int:
	if controls.is_empty():
		controls = [false,false,false,false,false,false]
	var direction = int(bool(controls[1]))-int(bool(controls[0]))
	var jump = bool(controls[2])
	var action = bool(controls[3])
	var up = bool(controls[4])
	var crouch = bool(controls[5])
	var recoiling = runner.recoil_time > 0.0
	runner.recoil_time = maxf(0.0,runner.recoil_time-dt)
	runner.cover = not recoiling and runner.carrying and runner.grounded and crouch
	if not recoiling:
		if direction!=0:
			runner.facing = direction
		runner.velocity.x = move_toward(runner.velocity.x,float(0 if runner.cover else direction)*SPEED,650*dt)
	runner.coyote = 0.095 if runner.grounded else maxf(0,runner.coyote-dt)
	runner.jump_buffer = 0.11 if not recoiling and jump and not runner.prev_jump else maxf(0,runner.jump_buffer-dt)
	if runner.jump_buffer>0 and runner.coyote>0 and not runner.cover and not recoiling:
		runner.velocity.y = JUMP
		runner.jump_buffer = 0.0
		runner.coyote = 0.0
		runner.grounded = false
	if not recoiling and not jump and runner.prev_jump and runner.velocity.y < -115:
		runner.velocity.y = -115
	runner.velocity.y += GRAVITY*dt
	move_h(runner.velocity.x*dt,runner)
	var airborne = not runner.grounded
	var falling_speed = runner.velocity.y
	move_v(runner.velocity.y*dt,runner)
	if airborne and runner.grounded and falling_speed >= 48.0 and music_bridge != null and music_cue >= 0:
		music_bridge.playEffect("land")
	runner.visual_throw = maxf(0.0,runner.visual_throw-dt)
	runner.visual_land = maxf(0.0,runner.visual_land-dt)
	if airborne and runner.grounded and falling_speed>=48.0:
		runner.visual_land = 5.0/50.0
	if not recoiling and action and not runner.prev_action:
		var had_crate = runner.carrying
		use_crate(up,runner)
		if had_crate and not runner.carrying:
			runner.visual_throw = 12.0/50.0
	var walking = runner.grounded and direction!=0 and not runner.cover and not recoiling
	runner.visual_walk = runner.visual_walk+dt if walking and runner.visual_walking else 0.0
	runner.visual_walking = walking
	runner.visual_crouch = crouch and runner.grounded
	runner.prev_action = action
	runner.prev_jump = jump
	var up_edge = up and not runner.prev_up
	runner.prev_up = up
	if runner.pos.y>245:
		damage(true,runner)
		return -1
	for p in pits:
		if body(runner.pos).intersects(p) and runner.pos.y>=p.position.y+3:
			damage(true,runner)
			return -1
	for m in mechanisms:
		if bool(m["active"]) and m["kind"] not in ["moving_platform","conveyor","wind_gust"] and body(runner.pos).intersects(m["rect"]):
			damage(false,runner)
	return int(up_edge)

func desired_music_cue() -> int:
	if not app_focused or pause_in_game or editing:
		return -1
	if finished:
		return 0x1a
	if menu:
		return 1
	if not bonus_id.is_empty():
		return 0x1c
	if not boss.is_empty():
		if int(boss["hp"])<=0:
			return 0x18 if stage_index==11 else 0x1b
		if bool(boss["active"]):
			return int(FIGHT_CUES.get(stage_index,0x1e)) if float(boss["timer"])>=0.5 else 0x0d
	if stage_index==0 and not dialogue_lines.is_empty() and not dialogue_next:
		return 0x02
	return int(STAGE_CUES[stage_index])

func stop_music() -> void:
	if music_bridge != null:
		music_bridge.stop()
	music_cue = -1

func sync_music(dt: float) -> void:
	if not classic_available():
		return
	music_poll -= dt
	if music_poll>0:
		return
	music_poll = 0.5
	if not music_checked:
		music_checked = true
		var java = Engine.get_singleton("JavaClassWrapper")
		music_bridge = java.wrap("org.rescuerangers.expansion.MusicSession")
	if music_bridge == null:
		return
	var desired = desired_music_cue()
	if desired<0:
		if music_cue>=0:
			stop_music()
		return
	if music_cue==desired and music_bridge.isPlaying():
		return
	var activity = Engine.get_singleton("AndroidRuntime").getActivity()
	if activity != null and music_bridge.play(activity,desired):
		music_cue = desired
	else:
		music_cue = -1
		music_poll = 4.0

func read_partner_input() -> Array:
	var pads = Input.get_connected_joypads()
	if pads.size()<2:
		return []
	var device = pads[1]
	var x = Input.get_joy_axis(device,JOY_AXIS_LEFT_X)
	var y = Input.get_joy_axis(device,JOY_AXIS_LEFT_Y)
	return [
		x < -0.25 or Input.is_joy_button_pressed(device,JOY_BUTTON_DPAD_LEFT),
		x > 0.25 or Input.is_joy_button_pressed(device,JOY_BUTTON_DPAD_RIGHT),
		Input.is_joy_button_pressed(device,JOY_BUTTON_A),
		Input.is_joy_button_pressed(device,JOY_BUTTON_X),
		y < -0.5 or Input.is_joy_button_pressed(device,JOY_BUTTON_DPAD_UP),
		y > 0.5 or Input.is_joy_button_pressed(device,JOY_BUTTON_DPAD_DOWN),
	]

func _physics_process(dt: float) -> void:
	var second = read_partner_input()
	if second.is_empty() and partner != null:
		if partner.carrying:
			use_crate(false,partner)
		partner = null
	elif partner == null and second.has(true) and not menu and not finished and not pause_in_game and dialogue_lines.is_empty():
		reset_partner()
		show_message("Второй игрок присоединился")
	tick(dt,read_input(),second)
	sync_music(dt)
	queue_redraw()

func load_controls() -> void:
	var cfg = ConfigFile.new()
	if cfg.load(CONTROLS_PATH)!=OK:
		return
	for i in range(6):
		var value = cfg.get_value("button",str(i),[])
		if value is Array and value.size()==3 and value[0] is Vector2:
			buttons[i] = Vector2(value[0]).clamp(Vector2(30,140),Vector2(930,510))
			radii[i] = clampf(float(value[1]),22,65)
			alphas[i] = clampf(float(value[2]),0.2,0.9)

func save_controls() -> void:
	var cfg = ConfigFile.new()
	for i in range(6):
		cfg.set_value("button",str(i),[buttons[i],radii[i],alphas[i]])
	cfg.save(CONTROLS_PATH)

func reset_controls() -> void:
	buttons = DEFAULT_BUTTONS.duplicate()
	radii = [39.0,39.0,40.0,40.0,28.0,28.0]
	alphas = [0.55,0.55,0.55,0.55,0.48,0.48]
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

func ui_click(p: Vector2) -> bool:
	if pause_in_game:
		if Rect2(340,318,280,50).has_point(p):
			pause_in_game = false
			editing = false
			menu = true
			dialogue_lines.clear()
			dialogue_next = false
		elif Rect2(820,7,44,46).has_point(p):
			pause_in_game = false
		fingers.clear()
		return true
	if not dialogue_lines.is_empty():
		advance_dialogue()
		return true
	if menu or finished:
		for i in range(4):
			if Rect2(245,214+i*59,470,49).has_point(p):
				menu_index = i
				activate_menu(i)
				break
		return true
	if Rect2(870,7,84,46).has_point(p):
		editing = not editing
		fingers.clear()
		drag.clear()
		save_controls()
		return true
	if editing:
		if Rect2(287,68,64,43).has_point(p):
			radii[selected_button] = maxf(22,float(radii[selected_button])-4)
		elif Rect2(358,68,64,43).has_point(p):
			radii[selected_button] = minf(65,float(radii[selected_button])+4)
		elif Rect2(429,68,125,43).has_point(p):
			alphas[selected_button] = 0.2 if float(alphas[selected_button])>=0.85 else minf(0.9,float(alphas[selected_button])+0.15)
		elif Rect2(561,68,116,43).has_point(p):
			reset_controls()
		else:
			return false
		save_controls()
		return true
	if Rect2(820,7,44,46).has_point(p):
		pause_in_game = not pause_in_game
		fingers.clear()
		return true
	return false

func _input(event: InputEvent) -> void:
	var menu_visible = menu or finished
	if event is InputEventKey and event.pressed and not event.echo:
		if not dialogue_lines.is_empty() and event.keycode == KEY_ENTER:
			if not pause_in_game:
				advance_dialogue()
			return
		if event.keycode == KEY_ESCAPE:
			if not menu_visible:
				pause_in_game = not pause_in_game
			fingers.clear()
		elif menu_visible and event.keycode == KEY_ENTER:
			activate_menu(menu_index)
		elif menu_visible and event.keycode == KEY_UP:
			menu_index = posmod(menu_index-1,4)
		elif menu_visible and event.keycode == KEY_DOWN:
			menu_index = posmod(menu_index+1,4)
		elif menu_visible and event.keycode == KEY_C:
			dale = not dale
	if event is InputEventJoypadButton and event.pressed and not menu_visible and event.button_index==JOY_BUTTON_START:
		pause_in_game = not pause_in_game
		fingers.clear()
		return
	if event is InputEventJoypadButton and event.pressed and menu_visible:
		if event.button_index == JOY_BUTTON_A or event.button_index == JOY_BUTTON_START:
			activate_menu(menu_index)
		elif event.button_index == JOY_BUTTON_DPAD_UP:
			menu_index = posmod(menu_index-1,4)
		elif event.button_index == JOY_BUTTON_DPAD_DOWN:
			menu_index = posmod(menu_index+1,4)
		elif event.button_index == JOY_BUTTON_X:
			dale = not dale
	if event is InputEventScreenTouch:
		var p = event.position
		if not event.pressed:
			fingers.erase(event.index)
			drag.erase(event.index)
			if editing:
				save_controls()
			return
		pad_active = false
		if ui_click(p):
			return
		if editing:
			for i in range(6):
				if p.distance_to(Vector2(buttons[i]))<=float(radii[i])+12:
					selected_button = i
					drag[event.index] = i
					break
		else:
			fingers[event.index] = p
	elif event is InputEventScreenDrag:
		if editing and drag.has(event.index):
			buttons[int(drag[event.index])] = event.position.clamp(Vector2(30,140),Vector2(930,510))
		elif fingers.has(event.index):
			fingers[event.index] = event.position
	elif event is InputEventMouseButton and event.pressed and event.button_index==MOUSE_BUTTON_LEFT:
		# Touch presses already reach this scene as InputEventScreenTouch.
		if event.device != InputEvent.DEVICE_ID_EMULATION and (menu_visible or pause_in_game or not dialogue_lines.is_empty()):
			ui_click(event.position)

func sprite(id: int, destination: Rect2, tint: Color = Color.WHITE) -> void:
	draw_texture_rect_region(OBJECT_ART,destination,Rect2(id*48,0,48,48),tint)

# Dedicated pixel poses: no collision geometry or animation-dependent hitboxes.
func draw_enemy_projectile(p: Vector2, effect: String, color: String) -> void:
	match effect:
		"pastry":
			px(Rect2(p-Vector2(4,2),Vector2(9,5)),"#754846")
			px(Rect2(p-Vector2(3,3),Vector2(7,3)),"#e8ba81")
			px(Rect2(p-Vector2(2,2),Vector2(4,1)),"#fff0c8")
		"cream", "flour", "steam", "echo", "wind":
			px(Rect2(p-Vector2(3,2),Vector2(7,5)),"#d1d6c9")
			px(Rect2(p-Vector2(2,3),Vector2(4,5)),"#fff1d0")
			px(Rect2(p+Vector2(2,-1),Vector2(2,2)),"#97b6bc")
		"bubble", "soap", "droplet":
			px(Rect2(p-Vector2(3,3),Vector2(7,7)),"#416b99")
			px(Rect2(p-Vector2(2,2),Vector2(5,5)),"#80c9d1")
			px(Rect2(p-Vector2(2,2),Vector2(2,2)),"#fff1d0")
		"ticket", "bag", "crate":
			px(Rect2(p-Vector2(3,3),Vector2(7,7)),"#754846")
			px(Rect2(p-Vector2(2,2),Vector2(5,5)),"#e8ba81")
			px(Rect2(p-Vector2(1,1),Vector2(3,1)),"#fff0c8")
		"nut", "wrench", "cog", "scrap", "fork", "hammer":
			px(Rect2(p-Vector2(3,3),Vector2(7,7)),"#354658")
			px(Rect2(p-Vector2(2,2),Vector2(5,5)),"#a4bacd")
			px(Rect2(p-Vector2(1,1),Vector2(3,3)),"#354658")
		"tongue":
			px(Rect2(p-Vector2(4,1),Vector2(9,3)),"#b85c68")
			px(Rect2(p-Vector2(2,1),Vector2(5,1)),"#f1aba0")
		_:
			px(Rect2(p-Vector2(3,3),Vector2(7,7)),color)
			px(Rect2(p-Vector2(1,2),Vector2(4,3)),"#fff0bd")

func actor_sprite(id: int, destination: Rect2, frame: int, direction: int = 1, tint: Color = Color.WHITE) -> void:
	var row = clampi(frame,0,5) + (6 if direction<0 else 0)
	var source = Rect2(id*48,row*48,48,48)
	if id<4:
		source = Rect2(id*48+8,row*48+20,32,28)
	draw_texture_rect_region(ACTOR_MOTION_ART,destination,source,tint)

func px(r: Rect2, c: String) -> void:
	draw_rect(r,Color(c))

func flame(p: Vector2, width: int, seed: int) -> void:
	for i in range(0,width,5):
		var h = 3+int(absf(sin(elapsed*8+float(i+seed)*0.91))*8)
		px(Rect2(p+Vector2(i,-h),Vector2(4,h)),"#9f4c38")
		px(Rect2(p+Vector2(i+1,-h+2),Vector2(2,maxi(2,h-2))),"#e38c43")
		px(Rect2(p+Vector2(i+1,-2),Vector2(2,2)),"#f7c96a")

func fan_anim(center: Vector2, radius: float, seed: int) -> void:
	var angle = floorf(PalHero.pal_time(elapsed)*50.0/5.0)*0.314159+float(seed)
	for j in range(4):
		var a = angle+float(j)*PI/2
		for n in range(4, int(radius)-4, 3):
			var p = (center+Vector2(cos(a),sin(a))*float(n)).round()
			px(Rect2(p-Vector2(3,3),Vector2(7,7)),"#887769")
			px(Rect2(p-Vector2(2,2),Vector2(4,4)),"#b09a7d")
	px(Rect2(center-Vector2(3,3),Vector2(7,7)),"#493c40")
	px(Rect2(center-Vector2(2,2),Vector2(3,3)),"#d1ae77")

# Decorative animations are clipped against authored solid/hazard tiles.
# Physics stays at 60 Hz. Visual phases are sampled on the original PAL clock.
func decor_px(room: Dictionary, r: Rect2, color: String) -> void:
	if r.position.x<0 or r.end.x>256 or r.position.y<0 or r.end.y>208:
		return
	var rows: Array = room["screen"]["rows"]
	for yy in range(floori(r.position.y/16.0),floori((r.end.y-0.01)/16.0)+1):
		for xx in range(floori(r.position.x/16.0),floori((r.end.x-0.01)/16.0)+1):
			if str(rows[yy]).substr(xx,1) in ["#","=","~"]:
				return
	px(Rect2(r.position+Vector2(float(room["offset"]),0),r.size),color)

func decor_flames(room: Dictionary, x: int, y: int, width: int, tick_no: int) -> void:
	for j in range(0,width-3,8):
		var h = [2,4,3,5][posmod(floori(tick_no/5.0)+j/8,4)]
		decor_px(room,Rect2(x+j,y-h,4,h),"#b53120")
		decor_px(room,Rect2(x+j+1,y-h+1,2,h-1),"#ffb65c")
		if h>=4:
			decor_px(room,Rect2(x+j+1,y-2,2,2),"#ffe4a0")

func decor_rotor(room: Dictionary, x: int, y: int, radius: int, tick_no: int, light: String) -> void:
	var phase = floori(tick_no/5.0)%8
	for spoke in range(4):
		var angle = (phase+spoke*4)*PI/8.0
		for n in range(4,radius-3,3):
			var q = (Vector2(x,y)+Vector2.from_angle(angle)*n).round()
			decor_px(room,Rect2(q-Vector2(2,2),Vector2(4,4)),light)
	decor_px(room,Rect2(x-2,y-2,5,5),"#382337")
	decor_px(room,Rect2(x-1,y-1,2,2),light)

func draw_decor(room: Dictionary) -> void:
	var i = int(room["original_index"])
	var t = floori(PalHero.pal_time(elapsed)*50.0+0.00001)
	var phase = floori(t/8.0)%4
	match stage_index:
		0:
			match i:
				3:
					decor_flames(room,24,162,84,t)
					decor_flames(room,148,162,84,t+4)
				4:
					decor_flames(room,97,162,62,t+2)
				5:
					for x in [18,157]:
						var swing = [-3,0,3,0][phase]
						decor_px(room,Rect2(x+52+swing,110,3,35),"#a8c4c6")
						decor_px(room,Rect2(x+42+swing,138,20,3),"#ffe7b5")
				6:
					decor_rotor(room,63,80,24,t,"#ffcaac")
					decor_rotor(room,193,80,24,t+5,"#ffcaac")
		1:
			for x in [43,220]:
				var cycle = posmod(t+x,85)
				if cycle<28:
					decor_px(room,Rect2(x,40+floori(cycle*1.8),1,3),"#c5e1c3")
		2:
			if phase==0 or phase==2:
				decor_px(room,Rect2(34+(i*19)%120,37,2,2),"#c0dfff")
		3:
			for x in [41,220]:
				var cycle = posmod(t+x,60)
				if cycle<24:
					decor_px(room,Rect2(x,90+cycle*2,2,3),"#b5f0d7")
		4:
			if i in [1,8]:
				for x in [28,152]:
					decor_px(room,Rect2(x+phase*8,125,4,6),"#eef5d5")
			elif phase%2==0:
				decor_px(room,Rect2(32,136,7,3),"#ff8170")
		5:
			# Short, discrete reflections within carriage windows, not floating ribbons.
			if i not in [7,8]:
				for x in [24,151]:
					var xx = x+posmod(phase*15+i*3,62)
					decor_px(room,Rect2(xx,85,11,2),"#c0dfff")
		6:
			if i in [2,5]:
				decor_px(room,Rect2(123,37,3,48),"#f7d8a5")
				decor_px(room,Rect2(125,87,6,6),"#95553d")
			elif i!=4:
				decor_rotor(room,54,130,24,t,"#f7d8a5")
				decor_rotor(room,207,122,28,t+10,"#dc9261")
		7:
			if i in [2,3]:
				for x in [35,173]:
					decor_px(room,Rect2(x,36,7,7),"#ff8170" if phase<2 else "#b53120")
			elif i not in [4,8]:
				decor_rotor(room,65,95,11,t,"#8db4c4")
				decor_rotor(room,191,95,11,t+3,"#8db4c4")
		8:
			for x in [25,151]:
				var yy = 133+phase*2
				decor_px(room,Rect2(x+8,yy,5,3),"#e8efa0")
		9:
			if i in [4,7]:
				var angle = floori(t/25.0)%60*TAU/60.0
				for n in range(5,45,2):
					var q = (Vector2(128,96)+Vector2.from_angle(angle)*n).round()
					decor_px(room,Rect2(q,Vector2(2,2)),"#915d36")
			elif i in [2,5]:
				decor_rotor(room,51,87,25,t,"#d9a64e")
				decor_rotor(room,206,87,25,t+3,"#d9a64e")
			else:
				decor_rotor(room,57,95,32,t,"#d9a64e")
				decor_rotor(room,184,75,25,t+3,"#d9a64e")
		10:
			for x in [65,192]:
				decor_px(room,Rect2(x-10+phase*4,89,6,2),"#ffffff")
		11:
			if i in [4,5]:
				decor_flames(room,37,143,49,t)
				decor_flames(room,165,143,49,t+3)
			elif i in [7,8]:
				decor_rotor(room,128,99,17,t,"#d99b58")
				for x in [24,154]:
					decor_px(room,Rect2(x+phase*7,135,4,5),"#b8e3d6")

func draw_mechanism(m: Dictionary) -> void:
	var vt = PalHero.pal_time(elapsed)
	var r: Rect2 = m["rect"]
	var p = r.position.round()
	var kind = str(m["kind"])
	match kind:
		"moving_platform","conveyor":
			px(Rect2(p,r.size),"#302b39")
			px(Rect2(p+Vector2(0,1),Vector2(r.size.x,2)),"#dbaf71")
			px(Rect2(p+Vector2(1,3),Vector2(r.size.x-2,2)),"#8a6c58")
			var shift = int(vt*18)%8 if kind=="conveyor" else 0
			for i in range(2,int(r.size.x)-2,8):
				px(Rect2(p+Vector2((i+shift)%int(r.size.x),3),Vector2(3,2)),"#f4d5a0")
		"steam_valve":
			px(Rect2(p+Vector2(2,12),Vector2(12,4)),"#926247")
			if bool(m["active"]):
				var frame = int(vt*12)%2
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
				var dx = int(vt*16)%3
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
				px(Rect2(p+Vector2(i,1+int(absf(sin(vt*6+i)))*2),Vector2(6,2)),"#a4d5cd")
		"wind_gust":
			if bool(m["active"]) or bool(m["warning"]):
				for j in range(4):
					var xx = fposmod(vt*50+j*13,36)
					px(Rect2(p+Vector2(xx,8+j*13),Vector2(10,2)),"#9bafbf")

func draw_room(room: Dictionary) -> void:
	var id = int(room["art"])
	var local = id%32
	var source = Rect2((local%8)*256, int(local/8)*240,256,240)
	var dest = Rect2(float(room["offset"]),0,256,240)
	draw_texture_rect_region(ROOM_ART[int(id/32)],dest,source)
	draw_decor(room)

func text_at(p: Vector2,s: String,n: int,c: Color = Color.WHITE) -> void:
	draw_string(font,p,s,HORIZONTAL_ALIGNMENT_LEFT,-1,n,c)

func draw_boss() -> void:
	if boss.is_empty():
		return
	if int(boss["hp"])<=0:
		if boss.has("defeated_at"):
			var age = elapsed-float(boss["defeated_at"])
			if age<0.7:
				var p: Vector2 = boss["p"]
				actor_sprite(int(BOSS_SPRITES[str(boss["kind"])]),Rect2(p.round()-Vector2(24,46),Vector2(48,48)),5,1,Color(1.0,0.94,0.8,1.0-age/0.7))
				for j in range(12):
					var angle = j*TAU/12
					var q = (p-Vector2(0,20)+Vector2.from_angle(angle)*(10+age*38)).round()
					px(Rect2(q,Vector2(2,2)), "#f7cf79" if j%2==0 else "#bd7953")
		return
	var p: Vector2 = boss["p"]
	var kind = str(boss["kind"])
	var u = float(boss["phase_time"])
	if kind=="mole" and bool(boss["active"]) and u<0.12:
		px(Rect2(p-Vector2(16,20),Vector2(32,6)),"#906448")
	else:
		var tint = Color.WHITE
		if float(boss["stun"])>0.0:
			tint = Color("#fff3c9") if floori(PalHero.pal_time(elapsed)*50.0/2.0)%2==0 else Color("#dc845f")
		elif bool(boss["vulnerable"]) and floori(PalHero.pal_time(elapsed)*50.0/4.0)%2==0:
			tint = Color("#fff1c0")
		var frame = floori(PalHero.pal_time(float(boss["timer"]))*50.0/8.0)%2
		if bool(boss["attack"]):
			frame = 3
		elif bool(boss["active"]) and not bool(boss["vulnerable"]):
			frame = 2
		if float(boss["stun"])>0.0:
			frame = 4
		var look = -1 if nearest_runner(p).pos.x < p.x else 1
		actor_sprite(int(BOSS_SPRITES[kind]),Rect2(p.round()-Vector2(24,46),Vector2(48,48)),frame,look,tint)
	if bool(boss["active"]):
		for i in range(int(boss["max_hp"])):
			px(Rect2(p.x-22+i*6,p.y-52,5,3),"#d9614e" if i<int(boss["hp"]) else "#453141")
		if not bool(boss["vulnerable"]) and not bool(boss["attack"]):
			px(Rect2(p.x-1,p.y-58,3,7),"#f4d16e")
		if kind=="fat_cat" and u>=0.52 and u<0.82:
			var home: Vector2 = boss["home"]
			for side in [-1,1]:
				var w = home+Vector2(side*(u-0.52)*250,-10)
				px(Rect2(w-Vector2(8,0),Vector2(16,10)),"#bb5d43")
				px(Rect2(w-Vector2(5,2),Vector2(10,4)),"#e9b05f")

func draw_crate_at(destination: Rect2) -> void:
	if box_texture != null:
		draw_texture_rect(box_texture,destination,false)
	else:
		sprite(8,destination)

func draw_player(runner: Runner, use_dale: bool) -> void:
	if runner.cover:
		draw_crate_at(Rect2(runner.pos.round()-Vector2(8,16),Vector2(16,16)))
		return
	if runner.immunity>0 and floori(PalHero.pal_time(elapsed)*50.0/4.0)%2==1:
		return
	var frame = 0
	if runner.visual_throw>0:
		frame = 11
	elif not runner.grounded:
		frame = 10 if runner.carrying else 5
	elif runner.visual_crouch or (runner.visual_land>0 and not runner.carrying and not runner.visual_walking):
		frame = 4
	elif runner.visual_walking or absf(runner.velocity.x)>12:
		frame = PalHero.walk_pose(runner.visual_walk,runner.carrying)
	elif runner.carrying:
		frame = 6
	var src = Rect2(frame*40,40 if use_dale else 0,40,40)
	if hero_texture!=null:
		if runner.facing==1:
			draw_texture_rect_region(hero_texture,Rect2(runner.pos.round()-Vector2(20,32),Vector2(40,40)),src)
		else:
			draw_set_transform(Vector2((roundf(runner.pos.x)-camera_x)*2+world_left(),60+roundf(runner.pos.y)*2),0,Vector2(-2,2))
			draw_texture_rect_region(hero_texture,Rect2(-20,-32,40,40),src)
			draw_set_transform(Vector2(world_left()-camera_x*2,60),0,Vector2(2,2))
	if runner.carrying:
		draw_crate_at(Rect2(runner.pos.round()-Vector2(8,40),Vector2(16,16)))

func world_left() -> float:
	return maxf(0,(VIEW_W-world_width))

func _draw() -> void:
	if font==null:
		return
	draw_rect(Rect2(0,0,960,540),Color("#201e2b"))
	draw_set_transform(Vector2(world_left()-camera_x*2,60),0,Vector2(2,2))
	for room in rooms:
		var x = float(room["offset"])
		if x+256>=camera_x-2 and x<=camera_x+VIEW_W+2:
			draw_room(room)
	for p in pits:
		if p.position.x>=camera_x-16 and p.position.x<camera_x+VIEW_W:
			var x = p.position.x+int(fposmod(PalHero.pal_time(elapsed)*22,8))
			px(Rect2(x,p.position.y+2,7,2),"#80b8b2" if stage_index==3 else "#cf8753")
	for m in mechanisms:
		var r: Rect2 = m["rect"]
		if r.end.x>=camera_x-64 and r.position.x<=camera_x+VIEW_W+64:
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
		sprite(9,Rect2(p-Vector2(10,10+roundf(sin(PalHero.pal_time(elapsed)*4+p.x)*2)),Vector2(20,20)))
	for e in enemies:
		var p: Vector2 = e["p"]
		var kind = int(e["kind"])
		var frame = ThemedEnemies.pose(stage_index,kind,float(e.get("anim_clock",0.0)),bool(e.get("warning",false)),float(e.get("attack_time",0.0)),float(e.get("recovery_time",0.0)),bool(e.get("moving",true)))
		ThemedEnemies.draw(self,stage_index,kind,Rect2(p.round()-Vector2(16,26),Vector2(32,28)),frame,int(e["dir"]))
		if bool(e.get("warning",false)):
			px(Rect2(p.x-1,p.y-29,3,6),"#f4cd74")
			px(Rect2(p.x-1,p.y-21,3,2),"#f4cd74")
	for effect in enemy_defeats:
		var age = clampf((elapsed-float(effect["start"]))/0.28,0.0,1.0)
		var p: Vector2 = effect["p"]
		p += Vector2(float(effect["dir"])*age*17,-sin(age*PI)*13)
		ThemedEnemies.draw(self,stage_index,int(effect["kind"]),Rect2(p.round()-Vector2(16,26),Vector2(32,28)),5,
			-1 if float(effect["dir"])<0 else 1, Color(1.0,0.84,0.56,1.0-age))
		for j in range(4):
			var q = (Vector2(effect["p"])-Vector2(0,10)+Vector2.from_angle(j*PI/2+0.4)*(3+age*15)).round()
			if age<0.85:
				px(Rect2(q,Vector2(2,2)),"#eab66f")
	for c in crates:
		draw_crate_at(Rect2(Vector2(c["p"]).round()-Vector2(8,8),Vector2(16,16)))
	for shot in shots:
		var p: Vector2 = Vector2(shot["p"]).round()
		var color = "#c29a68" if str(shot["kind"])=="rock" else ("#a5bac1" if str(shot["kind"])=="bolt" else "#f38b43")
		draw_enemy_projectile(p,str(shot.get("effect","")),color)
	draw_boss()
	draw_player(lead,dale)
	if partner != null:
		draw_player(partner,not dale)
	draw_set_transform(Vector2.ZERO)
	draw_hud()
	if not pad_active or editing:
		draw_controls()
	if menu or finished:
		draw_menu()
	if not dialogue_lines.is_empty():
		draw_dialogue()
	if pause_in_game:
		draw_rect(Rect2(0,60,960,480),Color(0.1,0.08,0.14,0.65))
		text_at(Vector2(390,245),"ПАУЗА",42,Color("#ffe3a0"))
		text_at(Vector2(255,290),"Нажмите Ⅱ или START для продолжения",24)
		px(Rect2(340,318,280,50),"#6b4c42")
		text_at(Vector2(412,350),"Главное меню",22)

func draw_dialogue() -> void:
	var line: Array = dialogue_lines[dialogue_index]
	px(Rect2(80,370,800,132),"#251f2b")
	px(Rect2(80,370,800,4),"#d0a36d")
	px(Rect2(80,498,800,4),"#d0a36d")
	text_at(Vector2(102,400),str(line[0]),23,Color("#efbd7c"))
	text_at(Vector2(102,443),str(line[1]),26,Color("#fff0cc"))
	text_at(Vector2(605,483),"Далее ▶  %d/%d"%[dialogue_index+1,dialogue_lines.size()],17,Color("#cdb69a"))

func draw_hud() -> void:
	px(Rect2(0,0,960,60),"#262331")
	px(Rect2(0,56,960,4),"#a8774b")
	for i in range(3):
		var x = 14+i*30
		var c = "#e36b58" if i<hp else "#57414c"
		px(Rect2(x,19,10,10),c)
		px(Rect2(x+12,19,10,10),c)
		px(Rect2(x+3,28,16,6),c)
		px(Rect2(x+7,34,8,5),c)
	text_at(Vector2(110,36),"×%d  %06d"%[lives,score],22,Color("#f5d6a0"))
	if partner != null:
		text_at(Vector2(253,35),"P2  %d/3" % partner.hp,18,Color("#f5d6a0"))
	text_at(Vector2(270,25),str(level.get("stage",""))+"  "+str(level.get("title","")),20,Color("#f9e3b2"))
	text_at(Vector2(270,46),"Дейл" if dale else "Чип",17,Color("#c1b6a4"))
	var room_no = clampi(int(pos.x/256),0,maxi(0,rooms.size()-1))
	if not rooms.is_empty():
		text_at(Vector2(363,46),str(rooms[room_no]["screen"]["name"]),16,Color("#c1b6a4"))
	px(Rect2(820,8,44,44),"#584755")
	text_at(Vector2(832,37),"Ⅱ",22)
	px(Rect2(870,8,84,44),"#65503f")
	text_at(Vector2(876,37),"Кнопки",16)
	if message_time>0 and not menu:
		px(Rect2(220,70,520,32),"#352d3b")
		text_at(Vector2(233,92),message,18,Color("#ffe3aa"))

func draw_controls() -> void:
	var labels = ["◀","▶","A","B","↑","↓"]
	for i in range(6):
		var p: Vector2 = buttons[i]
		var r = float(radii[i])
		var alpha = float(alphas[i])
		var c = Color(0.15,0.12,0.20,alpha)
		if down(i):
			c = Color(0.68,0.40,0.23,alpha)
		draw_circle(p,r,c)
		draw_arc(p,r,0,TAU,32,Color(1,0.88,0.68,alpha),2,true)
		if editing and selected_button==i:
			draw_arc(p,r+4,0,TAU,32,Color("#f8ce81"),3,true)
		var s = str(labels[i])
		var n = int(r*0.75)
		var w = font.get_string_size(s,HORIZONTAL_ALIGNMENT_LEFT,-1,n).x
		text_at(p+Vector2(-w/2,n*0.33),s,n,Color(1,0.96,0.83,0.93))
	if editing:
		px(Rect2(280,64,405,55),"#393141")
		text_at(Vector2(309,100),"−",27)
		text_at(Vector2(379,100),"+",27)
		text_at(Vector2(439,99),"Прозр. %d%%"%int(float(alphas[selected_button])*100),17)
		text_at(Vector2(578,99),"Сброс",19)
		text_at(Vector2(260,143),"Перетащите кнопку. Повторно «Кнопки» — играть.",19)

func draw_menu() -> void:
	draw_rect(Rect2(0,0,960,540),Color(0.10,0.08,0.14,0.90))
	text_at(Vector2(227,111),"CHIP ’N DALE",56,Color("#eec47c"))
	text_at(Vector2(232,154),"RESCUE RANGERS 2",36,Color("#f8dfaf"))
	text_at(Vector2(250,193),"Операция «Золотой ход»",31,Color("#dfad6d"))
	if finished:
		text_at(Vector2(316,202),"Кампания завершена!",24,Color("#f5d9a1"))
	for i in range(4):
		var y = 214+i*59
		px(Rect2(245,y,470,49),"#6b4c42" if i!=1 or has_save else "#403543")
		px(Rect2(245,y,470,3),"#d4a36a" if menu_index==i else "#927458")
		if menu_index==i:
			px(Rect2(245,y,5,49),"#f6d29a")
		var title = ["Золотой ход — новая игра","Продолжить","Герой: "+("Дейл" if dale else "Чип"),"Оригинальная кампания"][i]
		text_at(Vector2(273,y+32),title,24,Color("#f9e3b2"))
	text_at(Vector2(245,485),menu_notice if not menu_notice.is_empty() else "12 новых уровней • 4 босса • оригинальная игра",16,Color("#c3ac99"))

extends Node2D

# Original test course, not an extracted ROM level. Screen units are logical pixels.
const W = 960.0
const H = 540.0
const SPEED = 280.0
const GRAVITY = 1580.0
const JUMP = -620.0
const SIZE = Vector2(34, 52)
const GOAL = Vector2(2400, 420)
const START = Vector2(70, 400)
const SAVE = "user://touch.cfg"
var solids: Array[Rect2] = [
	Rect2(0, 450, 580, 110), Rect2(665, 450, 520, 110),
	Rect2(1270, 450, 510, 110), Rect2(1860, 450, 700, 110),
	Rect2(240, 352, 155, 20), Rect2(440, 290, 100, 20),
	Rect2(735, 350, 130, 20), Rect2(965, 300, 150, 20),
	Rect2(1350, 350, 150, 20), Rect2(1550, 300, 130, 20),
	Rect2(1950, 350, 150, 20), Rect2(2180, 285, 140, 20)
]
var buttons: Array[Vector2] = [Vector2(70,465), Vector2(160,465), Vector2(815,465), Vector2(905,410)]
var radius = 37.0
var opacity = 0.65
var fingers: Dictionary = {}
var dragging: Dictionary = {}
var editing = false
var pos = START
var vel = Vector2.ZERO
var facing = 1
var grounded = false
var coyote = 0.0
var buffer = 0.0
var prev_jump = false
var prev_action = false
var carrying = false
var crates: Array[Dictionary] = []
var enemies: Array[Dictionary] = []
var coins: Array[Vector2] = []
var score = 0
var hp = 3
var inv = 0.0
var cam = 0.0
var checkpoint = START
var won = false
var time = 0.0
var font: Font
var pad_active = false

func _ready() -> void:
	font = ThemeDB.fallback_font
	load_layout()
	reset_level()

func reset_level() -> void:
	pos = START
	vel = Vector2.ZERO
	checkpoint = START
	hp = 3
	score = 0
	carrying = false
	won = false
	inv = 0.0
	grounded = false
	coyote = 0.0
	buffer = 0.0
	prev_jump = false
	prev_action = false
	cam = 0.0
	crates = []
	enemies = []
	coins = []
	for x in [180, 810, 1410, 1960]:
		crates.append({"p": Vector2(x, 432), "v": Vector2.ZERO, "thrown": false})
	for x in [460, 1030, 1620, 2220]:
		enemies.append({"p": Vector2(x, 431), "home": float(x), "dir": -1})
	for p in [Vector2(300,320),Vector2(485,258),Vector2(790,318),Vector2(1020,268),Vector2(1400,318),Vector2(1610,268),Vector2(2020,318),Vector2(2240,253)]:
		coins.append(p)

func save_layout() -> void:
	var cfg = ConfigFile.new()
	cfg.set_value("layout", "buttons", buttons)
	cfg.set_value("layout", "radius", radius)
	cfg.set_value("layout", "opacity", opacity)
	cfg.save(SAVE)

func load_layout() -> void:
	var cfg = ConfigFile.new()
	if cfg.load(SAVE) != OK:
		return
	var arr = cfg.get_value("layout", "buttons", [])
	if arr is Array and arr.size() == 4:
		for i in range(4):
			if arr[i] is Vector2:
				buttons[i] = arr[i].clamp(Vector2(50,90),Vector2(910,490))
	radius = clampf(float(cfg.get_value("layout", "radius", 37.0)), 24.0, 60.0)
	opacity = clampf(float(cfg.get_value("layout", "opacity", 0.65)), 0.25, 1.0)

func _input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		var p = event.position
		if event.pressed:
			pad_active = false
			if Rect2(880, 12, 72, 54).has_point(p):
				editing = not editing
				fingers.clear()
				dragging.clear()
				save_layout()
				return
			if won:
				reset_level()
				return
			if editing:
				if Rect2(290, 70, 60, 50).has_point(p):
					radius = maxf(24, radius - 4)
				elif Rect2(360, 70, 60, 50).has_point(p):
					radius = minf(60, radius + 4)
				elif Rect2(430, 70, 110, 50).has_point(p):
					opacity = 0.25 if opacity >= 0.99 else minf(1, opacity + 0.15)
				elif Rect2(550, 70, 120, 50).has_point(p):
					buttons = [Vector2(70,465),Vector2(160,465),Vector2(815,465),Vector2(905,410)]
					radius = 37
					opacity = 0.65
				else:
					for i in range(4):
						if p.distance_to(buttons[i]) <= radius + 18:
							dragging[event.index] = i
							break
				save_layout()
			else:
				fingers[event.index] = p
		else:
			fingers.erase(event.index)
			dragging.erase(event.index)
			if editing:
				save_layout()
	elif event is InputEventScreenDrag:
		if dragging.has(event.index):
			buttons[dragging[event.index]] = event.position.clamp(Vector2(60,135), Vector2(900,480))
		elif fingers.has(event.index):
			fingers[event.index] = event.position

func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_PAUSED or what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		fingers.clear()
		dragging.clear()
		prev_jump = false
		prev_action = false
		if is_node_ready():
			save_layout()

func pressed(i: int) -> bool:
	for p in fingers.values():
		if p.distance_to(buttons[i]) <= radius + 9:
			return true
	return false

func body_rect(p: Vector2) -> Rect2:
	return Rect2(p - Vector2(SIZE.x/2, SIZE.y), SIZE)

func _physics_process(dt: float) -> void:
	time += dt
	if editing:
		queue_redraw()
		return
	if Input.is_physical_key_pressed(KEY_R):
		reset_level()
	if won:
		queue_redraw()
		return
	var left = pressed(0) or Input.is_physical_key_pressed(KEY_LEFT) or Input.is_physical_key_pressed(KEY_A)
	var right = pressed(1) or Input.is_physical_key_pressed(KEY_RIGHT) or Input.is_physical_key_pressed(KEY_D)
	var jump = pressed(2) or Input.is_physical_key_pressed(KEY_SPACE)
	var action = pressed(3) or Input.is_physical_key_pressed(KEY_X)
	var pads = Input.get_connected_joypads()
	if pads.size() > 0:
		var id = pads[0]
		var axis = Input.get_joy_axis(id, JOY_AXIS_LEFT_X)
		var pl = axis < -0.22 or Input.is_joy_button_pressed(id, JOY_BUTTON_DPAD_LEFT)
		var pr = axis > 0.22 or Input.is_joy_button_pressed(id, JOY_BUTTON_DPAD_RIGHT)
		var pj = Input.is_joy_button_pressed(id, JOY_BUTTON_A)
		var pa = Input.is_joy_button_pressed(id, JOY_BUTTON_X)
		if pl or pr or pj or pa:
			pad_active = true
		left = left or pl
		right = right or pr
		jump = jump or pj
		action = action or pa
	else:
		pad_active = false
	var direction = int(right) - int(left)
	if direction != 0:
		facing = direction
	vel.x = move_toward(vel.x, direction * SPEED, 2200 * dt)
	coyote = 0.10 if grounded else maxf(0, coyote - dt)
	buffer = 0.12 if jump and not prev_jump else maxf(0, buffer - dt)
	if buffer > 0 and coyote > 0:
		vel.y = JUMP
		buffer = 0
		coyote = 0
		grounded = false
	if not jump and prev_jump and vel.y < -250:
		vel.y = -250
	prev_jump = jump
	vel.y += GRAVITY * dt
	move_player(dt)
	if action and not prev_action:
		use_crate()
	prev_action = action
	inv = maxf(0, inv - dt)
	update_objects(dt)
	if pos.x > 1310 and grounded and pos.y >= 449 and checkpoint.x < 1000:
		checkpoint = Vector2(1310,450)
	if pos.y > 590:
		hurt(true)
	if pos.x >= GOAL.x and pos.y > 340:
		won = true
	cam = clampf(pos.x - 350, 0, 1600)
	queue_redraw()

func move_player(dt: float) -> void:
	pos.x = clampf(pos.x + vel.x * dt, 18, 2540)
	for s in solids:
		if body_rect(pos).intersects(s):
			if vel.x > 0:
				pos.x = s.position.x - SIZE.x/2
			elif vel.x < 0:
				pos.x = s.end.x + SIZE.x/2
			vel.x = 0
	pos.y += vel.y * dt
	grounded = false
	for s in solids:
		if body_rect(pos).intersects(s):
			if vel.y > 0:
				pos.y = s.position.y
				grounded = true
			elif vel.y < 0:
				pos.y = s.end.y + SIZE.y
			vel.y = 0

func hurt(fall: bool) -> bool:
	if inv > 0 and not fall:
		return false
	hp -= 1
	if hp <= 0:
		reset_level()
		return true
	inv = 1.2
	if fall:
		pos = checkpoint
		vel = Vector2.ZERO
		carrying = false
	else:
		vel = Vector2(-facing * 180,-330)
	return false

func use_crate() -> void:
	if carrying:
		crates.append({"p": pos + Vector2(facing * 40, -42), "v": Vector2(facing * 550, -140), "thrown": true})
		carrying = false
		return
	for i in range(crates.size()):
		if not crates[i]["thrown"] and pos.distance_to(crates[i]["p"] + Vector2(0,18)) < 78:
			crates.remove_at(i)
			carrying = true
			break

func update_objects(dt: float) -> void:
	for i in range(enemies.size()-1,-1,-1):
		var e = enemies[i]
		var p: Vector2 = e["p"]
		p.x += int(e["dir"]) * 72 * dt
		if absf(p.x-float(e["home"])) > 65:
			e["dir"] = -int(e["dir"])
		e["p"] = p
		if body_rect(pos).intersects(Rect2(p-Vector2(19,15),Vector2(38,34))):
			if hurt(false):
				return
	for i in range(crates.size()-1,-1,-1):
		var c = crates[i]
		var p: Vector2 = c["p"]
		var v: Vector2 = c["v"]
		if bool(c["thrown"]):
			v.y += GRAVITY * dt
			p += v * dt
			var hit = false
			for j in range(enemies.size()-1,-1,-1):
				if p.distance_to(enemies[j]["p"]) < 40:
					enemies.remove_at(j)
					score += 100
					hit = true
					break
			if hit or p.y > 610 or p.x < 0 or p.x > 2560:
				crates.remove_at(i)
				continue
			for s in solids:
				if s.intersects(Rect2(p-Vector2(15,15),Vector2(30,30))):
					hit = true
					break
			if hit:
				crates.remove_at(i)
				continue
			c["p"] = p
			c["v"] = v
	for i in range(coins.size()-1,-1,-1):
		if body_rect(pos).grow(12).has_point(coins[i]):
			score += 20
			coins.remove_at(i)

func txt(p: Vector2, s: String, n: int, color: Color = Color.WHITE) -> void:
	draw_string(font,p,s,HORIZONTAL_ALIGNMENT_LEFT,-1,n,color)

func _draw() -> void:
	draw_rect(Rect2(0,0,W,H), Color("#b9e8dc"))
	draw_circle(Vector2(770,90),55,Color("#fff1ae"))
	for i in range(-1,9):
		var x = i * 190.0 - fmod(cam*0.18,190.0)
		draw_circle(Vector2(x,395),155,Color("#9ac6a0"))
		draw_circle(Vector2(x+60,430),125,Color("#83b69a"))
	for i in range(-1,10):
		var x = i * 145.0 - fmod(cam*0.42,145.0)
		draw_rect(Rect2(x,225,18,240),Color("#8e735a"))
		draw_circle(Vector2(x+9,220),68,Color("#5c9e78"))
		draw_circle(Vector2(x-28,207),38,Color("#78b789"))
	draw_set_transform(Vector2(-cam,0))
	for s in solids:
		draw_rect(s,Color("#88604c"))
		draw_rect(Rect2(s.position,Vector2(s.size.x,11)),Color("#347d65"))
		draw_rect(Rect2(s.position+Vector2(0,11),Vector2(s.size.x,4)),Color("#a4ca76"))
		for i in range(int(s.size.x/42)):
			draw_line(s.position+Vector2(i*42,20),s.position+Vector2(i*42+12,minf(s.size.y,42)),Color("#a27759"),2)
	for p in coins:
		draw_circle(p,10,Color("#f5bf4a"))
		draw_arc(p,7,0,TAU,20,Color("#ffeb9f"),2,true)
	for e in enemies:
		var p: Vector2 = e["p"]
		draw_circle(p,19,Color("#514760"))
		draw_circle(p+Vector2(-7,-6),5,Color("#f5eee4"))
		draw_circle(p+Vector2(7,-6),5,Color("#f5eee4"))
		draw_circle(p+Vector2(-7,-6),2,Color("#232232"))
		draw_circle(p+Vector2(7,-6),2,Color("#232232"))
	for c in crates:
		draw_crate(c["p"])
	draw_rect(Rect2(1290,385,5,65),Color("#805637"))
	draw_colored_polygon(PackedVector2Array([Vector2(1295,385),Vector2(1340,395),Vector2(1295,410)]),Color("#f6c95b"))
	draw_rect(Rect2(GOAL.x-5,335,10,115),Color("#805637"))
	draw_colored_polygon(PackedVector2Array([Vector2(GOAL.x+5,335),Vector2(GOAL.x+85,350),Vector2(GOAL.x+5,382)]),Color("#e4a857"))
	if inv <= 0 or int(time*12)%2 == 0:
		draw_hero()
	if carrying:
		draw_crate(pos+Vector2(0,-70))
	draw_set_transform(Vector2.ZERO)
	draw_rect(Rect2(0,0,W,58),Color(0.06,0.17,0.2,0.85))
	txt(Vector2(18,36),"HP "+str(hp)+"    SCORE "+str(score),24)
	txt(Vector2(390,35),"FOREST TRIAL",22)
	draw_rect(Rect2(880,12,72,42),Color("#34616a"))
	txt(Vector2(890,39),"EDIT",20)
	if not pad_active or editing:
		for i in range(4):
			var p = buttons[i]
			draw_circle(p,radius,Color(0.08,0.18,0.23,opacity))
			draw_arc(p,radius,0,TAU,40,Color(1,1,1,opacity),2,true)
			var names = ["<",">","JUMP","THROW"]
			txt(p+Vector2(-13 if i<2 else -28,7),names[i],20 if i<2 else 16)
	if editing:
		draw_rect(Rect2(270,63,420,65),Color("#284c55"))
		txt(Vector2(303,105),"-",28)
		txt(Vector2(373,105),"+",28)
		txt(Vector2(448,103),"OP "+str(int(opacity*100)),18)
		txt(Vector2(570,103),"RESET",20)
		txt(Vector2(250,158),"Drag controls. Tap EDIT to play.",22,Color("#183f44"))
	if won:
		draw_rect(Rect2(0,0,W,H),Color(0.07,0.13,0.18,0.85))
		txt(Vector2(315,235),"STAGE CLEAR!",42)
		txt(Vector2(355,285),"Score: "+str(score),24)
		txt(Vector2(320,335),"Tap screen / press R to replay",20)

func draw_crate(p: Vector2) -> void:
	draw_rect(Rect2(p-Vector2(17,17),Vector2(34,34)),Color("#e3aa65"))
	draw_rect(Rect2(p-Vector2(17,17),Vector2(34,34)),Color("#865336"),false,3)
	draw_line(p-Vector2(13,13),p+Vector2(13,13),Color("#a06b41"),3)
	draw_line(p+Vector2(-13,13),p+Vector2(13,-13),Color("#a06b41"),3)

func draw_hero() -> void:
	var p = pos
	var sway = sin(time*15)*5 if absf(vel.x)>20 and grounded else 0.0
	draw_circle(p+Vector2(-facing*20,-28),19,Color("#a96e46"))
	draw_circle(p+Vector2(-facing*25,-34),12,Color("#d49c63"))
	draw_circle(p+Vector2(0,-22),16,Color("#b9804c"))
	draw_circle(p+Vector2(facing*4,-20),10,Color("#f1d0a0"))
	draw_circle(p+Vector2(-10,-50),8,Color("#9b6540"))
	draw_circle(p+Vector2(10,-50),8,Color("#9b6540"))
	draw_circle(p+Vector2(0,-41),17,Color("#c38a52"))
	draw_circle(p+Vector2(facing*10,-36),10,Color("#f2d5a5"))
	draw_circle(p+Vector2(facing*7,-45),5,Color.WHITE)
	draw_circle(p+Vector2(facing*9,-45),2.5,Color("#232d30"))
	draw_circle(p+Vector2(facing*18,-39),4,Color("#503428"))
	draw_line(p+Vector2(-8,-11),p+Vector2(-9+sway,-2),Color("#79503a"),7,true)
	draw_line(p+Vector2(8,-11),p+Vector2(9-sway,-2),Color("#79503a"),7,true)

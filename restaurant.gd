extends "res://game.gd"

# A hand-authored visual adaptation of the observed entry screen. NOT a full ROM map.
const ROOM = preload("res://art/restaurant.svg")
const HERO = preload("res://art/hero_atlas.svg")
const CRATE = preload("res://art/crate.svg")
const ROBOT = preload("res://art/robot.svg")
var dale = false
var switch_down = false

func reset_level() -> void:
	super.reset_level()
	solids = [Rect2(0,432,180,26), Rect2(144,360,396,26), Rect2(288,180,672,26), Rect2(288,253,108,107), Rect2(600,432,360,26)]
	pos = Vector2(56,432)
	checkpoint = pos
	crates.clear()
	for p in [Vector2(376,161),Vector2(414,161),Vector2(490,343),Vector2(665,415)]:
		crates.append({"p":p,"v":Vector2.ZERO,"thrown":false})
	enemies.clear()
	enemies.append({"p":Vector2(785,161),"home":785.0,"dir":-1})
	coins.clear()
	for p in [Vector2(222,331),Vector2(343,219),Vector2(450,147),Vector2(590,147),Vector2(680,147),Vector2(850,147)]:
		coins.append(p)

func _input(event: InputEvent) -> void:
	if event is InputEventScreenTouch and event.pressed and not editing and Rect2(685,9,180,48).has_point(event.position):
		dale = not dale
		fingers.clear()
		return
	super._input(event)

func _physics_process(dt: float) -> void:
	var swap = Input.is_physical_key_pressed(KEY_C)
	for pad in Input.get_connected_joypads():
		swap = swap or Input.is_joy_button_pressed(pad,JOY_BUTTON_BACK)
	if swap and not switch_down and not editing:
		dale = not dale
	switch_down = swap
	super._physics_process(dt)
	cam = 0.0
	pos.x = clampf(pos.x,18,942)
	if pos.x > 900 and absf(pos.y-180)<8.0 and grounded:
		won = true

# One-way raised platforms: the player can jump through the shelf from below.
# Descending crossing is swept, avoiding side blocking and tunneling.
func move_player(dt: float) -> void:
	pos.x = clampf(pos.x + vel.x * dt,18,942)
	var previous_y = pos.y
	var next_y = previous_y + vel.y * dt
	grounded = false
	if vel.y >= 0:
		var landing = INF
		for s in solids:
			if pos.x + SIZE.x/2 > s.position.x and pos.x - SIZE.x/2 < s.end.x and previous_y <= s.position.y + 0.001 and next_y >= s.position.y:
				landing = minf(landing,s.position.y)
		if landing < INF:
			next_y = landing
			vel.y = 0
			grounded = true
	pos.y = next_y

func draw_hero() -> void:
	var f = 0
	if carrying:
		f = 4
	elif not grounded:
		f = 2
	elif absf(vel.x) > 20:
		f = [1,3,1,0][int(time*12)%4]
	var src = Rect2(f*144,144 if dale else 0,144,144)
	draw_set_transform(pos,0.0,Vector2(facing,1))
	draw_texture_rect_region(HERO,Rect2(-37,-79,74,79),src)
	draw_set_transform(Vector2.ZERO)

func draw_crate(p: Vector2) -> void:
	draw_texture_rect(CRATE,Rect2(p-Vector2(18,18),Vector2(36,36)),false)

func _draw() -> void:
	draw_texture_rect(ROOM,Rect2(0,0,W,H),false)
	for c in crates:
		draw_crate(c["p"])
	for e in enemies:
		var p: Vector2 = e["p"]
		draw_texture_rect(ROBOT,Rect2(p-Vector2(24,27),Vector2(48,48)),false)
	for p in coins:
		draw_circle(p,9,Color("#d99b37"))
		draw_circle(p-Vector2(1,2),6,Color("#ffdd72"))
		draw_arc(p,9,0,TAU,24,Color("#895a32"),1.8,true)
	if inv <= 0 or int(time*12)%2 == 0:
		draw_hero()
	if carrying:
		draw_crate(pos+Vector2(0,-88))
	draw_rect(Rect2(0,0,W,58),Color(0.13,0.22,0.23,0.87))
	txt(Vector2(18,36),"HP "+str(hp)+"    "+str(score),24)
	txt(Vector2(304,35),"RESTAURANT",23)
	draw_rect(Rect2(685,12,180,42),Color("#855638"))
	txt(Vector2(695,39),"DALE / CHIP" if dale else "CHIP / DALE",18)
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
		txt(Vector2(270,235),"RESTAURANT TRIAL CLEAR",32)
		txt(Vector2(355,285),"Score: "+str(score),24)
		txt(Vector2(320,335),"Tap screen / press R to replay",20)

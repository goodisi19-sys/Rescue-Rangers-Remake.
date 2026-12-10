extends "res://game.gd"

# A hand-authored visual adaptation of the observed entry screen. NOT a full ROM map.
const ROOM = preload("res://art/restaurant.svg")
const HERO = preload("res://art/hero_atlas.svg")
const CRATE = preload("res://art/crate.svg")
const ROBOT = preload("res://art/robot.svg")
var dale = false
var switch_down = false
var direction_fingers: Dictionary = {}
var up_control = Vector2(740,420)
var down_control = Vector2(740,500)
var cover = false
var aim_up = false
var audio_player: AudioStreamPlayer
var music_dialog: FileDialog
const AUDIO_FILE = "user://restaurant_music.ogg"

func _ready() -> void:
	super._ready()
	audio_player = AudioStreamPlayer.new()
	audio_player.volume_db = -12.0
	add_child(audio_player)
	music_dialog = FileDialog.new()
	music_dialog.file_mode = FileDialog.FILE_MODE_OPEN_FILE
	music_dialog.access = FileDialog.ACCESS_FILESYSTEM
	music_dialog.use_native_dialog = true
	music_dialog.add_filter("*.ogg","Ogg Vorbis")
	music_dialog.file_selected.connect(import_music)
	add_child(music_dialog)
	if FileAccess.file_exists(AUDIO_FILE):
		play_local_music()

func play_local_music() -> bool:
	var stream = AudioStreamOggVorbis.load_from_file(AUDIO_FILE)
	if stream == null:
		return false
	stream.loop = true
	audio_player.stream = stream
	audio_player.play()
	return true

func import_music(path: String) -> void:
	var source = FileAccess.open(path,FileAccess.READ)
	if source == null or source.get_length() > 32*1024*1024:
		return
	var bytes = source.get_buffer(source.get_length())
	source.close()
	var stream = AudioStreamOggVorbis.load_from_buffer(bytes)
	if stream == null:
		return
	var target = FileAccess.open(AUDIO_FILE,FileAccess.WRITE)
	if target == null:
		return
	target.store_buffer(bytes)
	target.close()
	play_local_music()


func directional(which: int) -> bool:
	return direction_fingers.values().has(which)

func use_crate() -> void:
	if carrying and aim_up:
		crates.append({"p":pos+Vector2(0,-90),"v":Vector2(0,-780),"thrown":true})
		carrying = false
	else:
		super.use_crate()

func hurt(fall: bool) -> bool:
	if cover and not fall:
		return false
	return super.hurt(fall)

func _notification(what: int) -> void:
	super._notification(what)
	if what == NOTIFICATION_APPLICATION_PAUSED or what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		direction_fingers.clear()
		cover = false
		aim_up = false


func reset_level() -> void:
	super.reset_level()
	cover = false
	aim_up = false
	direction_fingers.clear()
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
	if event is InputEventScreenTouch:
		if not event.pressed and direction_fingers.has(event.index):
			direction_fingers.erase(event.index)
			return
		if event.pressed and not editing:
			if Rect2(560,9,112,48).has_point(event.position):
				if is_instance_valid(music_dialog):
					music_dialog.popup_centered_ratio(0.8)
				return
			if event.position.distance_to(up_control) < 30:
				direction_fingers[event.index] = 0
				return
			if event.position.distance_to(down_control) < 30:
				direction_fingers[event.index] = 1
				return
	elif event is InputEventScreenDrag and direction_fingers.has(event.index):
		if event.position.distance_to(up_control)<30:
			direction_fingers[event.index] = 0
		elif event.position.distance_to(down_control)<30:
			direction_fingers[event.index] = 1
		else:
			direction_fingers[event.index] = -1
		return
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
	aim_up = directional(0) or Input.is_physical_key_pressed(KEY_UP)
	var down = directional(1) or Input.is_physical_key_pressed(KEY_DOWN)
	for pad in Input.get_connected_joypads():
		aim_up = aim_up or Input.is_joy_button_pressed(pad,JOY_BUTTON_DPAD_UP) or Input.get_joy_axis(pad,JOY_AXIS_LEFT_Y)<-0.65
		down = down or Input.is_joy_button_pressed(pad,JOY_BUTTON_DPAD_DOWN) or Input.get_joy_axis(pad,JOY_AXIS_LEFT_Y)>0.65
	cover = carrying and grounded and down and not editing
	super._physics_process(dt)
	if cover and (not carrying or not grounded):
		cover = false
	cam = 0.0
	pos.x = clampf(pos.x,18,942)
	if pos.x > 900 and absf(pos.y-180)<8.0 and grounded:
		won = true

# One-way raised platforms: the player can jump through the shelf from below.
# Descending crossing is swept, avoiding side blocking and tunneling.
func move_player(dt: float) -> void:
	if cover:
		vel.x = 0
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
	if cover:
		draw_texture_rect(CRATE,Rect2(pos-Vector2(26,52),Vector2(52,52)),false)
	else:
		if inv <= 0 or int(time*12)%2 == 0:
			draw_hero()
		if carrying:
			draw_crate(pos+Vector2(0,-88))
	draw_rect(Rect2(0,0,W,58),Color(0.13,0.22,0.23,0.87))
	txt(Vector2(18,36),"HP "+str(hp)+"    "+str(score),24)
	txt(Vector2(304,35),"RESTAURANT",23)
	draw_rect(Rect2(560,12,112,42),Color("#855638"))
	txt(Vector2(568,39),"MUSIC",18)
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
	if not pad_active and not editing:
		for i in range(2):
			var center = up_control if i==0 else down_control
			draw_circle(center,27,Color(0.08,0.18,0.23,0.85 if directional(i) else 0.58))
			draw_arc(center,27,0,TAU,32,Color(1,1,1,0.7),2,true)
			txt(center+Vector2(-16,6),"UP" if i==0 else "DN",16)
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

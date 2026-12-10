extends "res://game.gd"

# Partial restaurant reconstruction: 59 observed NES tile columns, adapted for native gameplay.
# This is not the original complete level or measured original physics.
const ROOM = preload("res://art/restaurant.svg")
const ROOM_WIDTH = 1062.0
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
const CONTROL_FILE = "user://restaurant_controls.cfg"
# Optional isolated path for tests; set before entering the scene tree.
var layout_file_override: String = ""

func control_path() -> String:
	return CONTROL_FILE if layout_file_override.is_empty() else layout_file_override
const DEFAULT_CENTERS = [Vector2(70,465),Vector2(160,465),Vector2(815,465),Vector2(905,410),Vector2(740,420),Vector2(740,500)]
var sizes: Array[float] = [37.0,37.0,37.0,37.0,27.0,27.0]
var alphas: Array[float] = [0.65,0.65,0.65,0.65,0.58,0.58]
var selected_control = 0

func center_of(i: int) -> Vector2:
	if i < 4:
		return buttons[i]
	return up_control if i == 4 else down_control

func set_center(i: int, p: Vector2) -> void:
	var r = sizes[i]
	var safe = p.clamp(Vector2(r+4,165+r),Vector2(W-r-4,H-r-4))
	if i < 4:
		buttons[i] = safe
	elif i == 4:
		up_control = safe
	else:
		down_control = safe

func save_layout() -> void:
	if layout_file_override.is_empty():
		super.save_layout()
	var cfg = ConfigFile.new()
	for i in range(6):
		cfg.set_value("controls",str(i),[center_of(i),sizes[i],alphas[i]])
	cfg.save(control_path())

func load_layout() -> void:
	if layout_file_override.is_empty():
		super.load_layout()
	var cfg = ConfigFile.new()
	if cfg.load(control_path()) != OK:
		return
	for i in range(6):
		var data = cfg.get_value("controls",str(i),[])
		if data is Array and data.size() == 3 and data[0] is Vector2 and (data[1] is float or data[1] is int) and (data[2] is float or data[2] is int):
			sizes[i] = clampf(float(data[1]),22,60)
			alphas[i] = clampf(float(data[2]),0.25,1.0)
			set_center(i,data[0])

func reset_controls() -> void:
	for i in range(6):
		sizes[i] = 37.0 if i < 4 else 27.0
		alphas[i] = 0.65 if i < 4 else 0.58
		set_center(i,DEFAULT_CENTERS[i])
	selected_control = 0
	save_layout()

func pressed(i: int) -> bool:
	for p in fingers.values():
		if p.distance_to(center_of(i)) <= sizes[i]+6:
			return true
	return false

func edit_touch(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		var p = event.position
		if not event.pressed:
			dragging.erase(event.index)
			save_layout()
			return
		if Rect2(880,12,72,54).has_point(p):
			editing = false
			dragging.clear()
			fingers.clear()
			direction_fingers.clear()
			save_layout()
			return
		if Rect2(280,70,65,50).has_point(p):
			sizes[selected_control] = maxf(22,sizes[selected_control]-4)
		elif Rect2(350,70,65,50).has_point(p):
			sizes[selected_control] = minf(60,sizes[selected_control]+4)
		elif Rect2(420,70,125,50).has_point(p):
			alphas[selected_control] = 0.25 if alphas[selected_control]>=0.99 else minf(1,alphas[selected_control]+0.15)
		elif Rect2(550,70,120,50).has_point(p):
			reset_controls()
		else:
			var best = INF
			for i in range(6):
				var dist = p.distance_to(center_of(i))
				if dist <= sizes[i]+12 and dist < best:
					best = dist
					selected_control = i
			if best < INF:
				dragging[event.index] = selected_control
		set_center(selected_control,center_of(selected_control))
		save_layout()
	elif event is InputEventScreenDrag and dragging.has(event.index):
		set_center(int(dragging[event.index]),event.position)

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
		if is_instance_valid(audio_player):
			audio_player.stream_paused = true
	elif what == NOTIFICATION_APPLICATION_RESUMED or what == NOTIFICATION_APPLICATION_FOCUS_IN:
		if is_instance_valid(audio_player):
			audio_player.stream_paused = false

func reset_level() -> void:
	super.reset_level()
	cover = false
	aim_up = false
	direction_fingers.clear()
	solids = [Rect2(0,432,180,26), Rect2(144,360,396,26), Rect2(288,180,774,26), Rect2(288,253,108,107), Rect2(540,432,180,26), Rect2(792,432,180,26), Rect2(1008,360,54,26)]
	pos = Vector2(56,432)
	checkpoint = pos
	crates.clear()
	for p in [Vector2(378,162),Vector2(414,162),Vector2(594,126),Vector2(594,162),Vector2(954,162),Vector2(990,162),Vector2(954,378),Vector2(954,414)]:
		crates.append({"p":p,"v":Vector2.ZERO,"thrown":false})
	enemies.clear()
	enemies.append({"p":Vector2(785,161),"home":785.0,"dir":-1})
	coins.clear()
	for p in [Vector2(222,331),Vector2(343,219),Vector2(450,147),Vector2(590,147),Vector2(680,147),Vector2(850,147)]:
		coins.append(p)

func _input(event: InputEvent) -> void:
	if is_instance_valid(music_dialog) and music_dialog.visible:
		return
	if editing:
		edit_touch(event)
		return
	if event is InputEventScreenTouch and event.pressed and Rect2(880,12,72,54).has_point(event.position):
		editing = true
		fingers.clear()
		dragging.clear()
		direction_fingers.clear()
		return
	if event is InputEventScreenTouch:
		if not event.pressed and direction_fingers.has(event.index):
			direction_fingers.erase(event.index)
			return
		if event.pressed and not editing:
			if Rect2(560,9,112,48).has_point(event.position):
				if is_instance_valid(music_dialog):
					music_dialog.popup_centered_ratio(0.8)
				return
			if event.position.distance_to(up_control) <= sizes[4]+3:
				direction_fingers[event.index] = 0
				return
			if event.position.distance_to(down_control) <= sizes[5]+3:
				direction_fingers[event.index] = 1
				return
	elif event is InputEventScreenDrag and direction_fingers.has(event.index):
		if event.position.distance_to(up_control)<=sizes[4]+3:
			direction_fingers[event.index] = 0
		elif event.position.distance_to(down_control)<=sizes[5]+3:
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
	if is_instance_valid(music_dialog) and music_dialog.visible:
		fingers.clear()
		direction_fingers.clear()
		queue_redraw()
		return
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
	cam = clampf(pos.x-W*0.5,0.0,ROOM_WIDTH-W)
	pos.x = clampf(pos.x,18,ROOM_WIDTH-18)
	if pos.x > 1020 and absf(pos.y-180)<8.0 and grounded:
		won = true

# One-way raised platforms: the player can jump through the shelf from below.
# Descending crossing is swept, avoiding side blocking and tunneling.
func move_player(dt: float) -> void:
	if cover:
		vel.x = 0
	pos.x = clampf(pos.x + vel.x * dt,18,ROOM_WIDTH-18)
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
	draw_set_transform(pos-Vector2(cam,0),0.0,Vector2(facing,1))
	draw_texture_rect_region(HERO,Rect2(-45,-94,90,96),src,Color.WHITE,false,true)
	draw_set_transform(Vector2(-cam,0))

func draw_hero_shadow() -> void:
	if not grounded:
		return
	draw_set_transform(pos-Vector2(cam,0)+Vector2(0,1),0.0,Vector2(1.0,0.22))
	draw_circle(Vector2.ZERO,23,Color(0.12,0.09,0.07,0.30),true,-1,true)
	draw_set_transform(Vector2(-cam,0))

func draw_health_heart(p: Vector2, filled: bool) -> void:
	var color = Color("#d9434e") if filled else Color("#4c5556")
	var edge = Color("#ffe4c1") if filled else Color("#788584")
	var points = PackedVector2Array([p+Vector2(-13,-3),p+Vector2(-12,-9),p+Vector2(-7,-12),p+Vector2(0,-8),p+Vector2(7,-12),p+Vector2(12,-9),p+Vector2(13,-3),p+Vector2(9,4),p+Vector2(0,12),p+Vector2(-9,4)])
	draw_colored_polygon(points,color)
	points.append(points[0])
	draw_polyline(points,edge,1.8,true)
	if filled:
		draw_line(p+Vector2(-9,-5),p+Vector2(-6,-8),Color("#fff0d6"),2,true)

func draw_crate(p: Vector2) -> void:
	draw_texture_rect(CRATE,Rect2(p-Vector2(18,18),Vector2(36,36)),false)

func _draw() -> void:
	draw_set_transform(Vector2(-cam,0))
	draw_texture_rect(ROOM,Rect2(0,0,ROOM_WIDTH,H),false)
	for c in crates:
		draw_crate(c["p"])
	for e in enemies:
		var p: Vector2 = e["p"]
		draw_texture_rect(ROBOT,Rect2(p-Vector2(24,27),Vector2(48,48)),false)
	for p in coins:
		draw_circle(p,9,Color("#d99b37"))
		draw_circle(p-Vector2(1,2),6,Color("#ffdd72"))
		draw_arc(p,9,0,TAU,24,Color("#895a32"),1.8,true)
	draw_hero_shadow()
	if cover:
		draw_texture_rect(CRATE,Rect2(pos-Vector2(26,52),Vector2(52,52)),false)
	else:
		if inv <= 0 or int(time*12)%2 == 0:
			draw_hero()
		if carrying:
			draw_crate(pos+Vector2(0,-103))
	draw_set_transform(Vector2.ZERO)
	draw_rect(Rect2(0,0,W,58),Color(0.10,0.16,0.17,0.75))
	draw_line(Vector2(0,57),Vector2(W,57),Color("#dab27c"),1.5,true)
	for i in range(3):
		draw_health_heart(Vector2(25+i*32,28),i<hp)
	txt(Vector2(123,36),"%05d" % score,23,Color("#ffe8bc"))
	txt(Vector2(304,35),"RESTAURANT",23,Color("#fff3d4"))
	draw_rect(Rect2(560,12,112,42),Color("#855638"))
	txt(Vector2(568,39),"MUSIC",18)
	draw_rect(Rect2(685,12,180,42),Color("#855638"))
	txt(Vector2(695,39),"DALE / CHIP" if dale else "CHIP / DALE",18)
	draw_rect(Rect2(880,12,72,42),Color("#34616a"))
	txt(Vector2(890,39),"EDIT",20)
	if not pad_active or editing:
		for i in range(6):
			var p = center_of(i)
			var r = sizes[i]
			var alpha = alphas[i]
			var active = pressed(i) if i<4 else directional(i-4)
			var fill = Color(0.65,0.35,0.15,alpha) if active and not editing else Color(0.08,0.18,0.23,alpha)
			draw_circle(p,r,fill)
			draw_arc(p,r,0,TAU,40,Color(1,1,1,alpha),2,true)
			if editing and selected_control == i:
				draw_arc(p,r+3,0,TAU,40,Color("#ffd37c"),3,true)
			var names = ["<",">","JUMP","THROW","UP","DN"]
			var name_text: String = names[i]
			var n = int(clampf(r*0.43,11,20))
			var width = font.get_string_size(name_text,HORIZONTAL_ALIGNMENT_LEFT,-1,n).x
			txt(p+Vector2(-width/2, n*0.3),name_text,n)
	if editing:
		draw_rect(Rect2(270,63,420,65),Color("#284c55"))
		txt(Vector2(303,105),"-",28)
		txt(Vector2(373,105),"+",28)
		txt(Vector2(448,103),"OP "+str(int(alphas[selected_control]*100)),18)
		txt(Vector2(570,103),"RESET",20)
		txt(Vector2(220,158),"Select or drag any button. EDIT to play.",22,Color("#183f44"))
	if won:
		draw_rect(Rect2(0,0,W,H),Color(0.07,0.13,0.18,0.85))
		txt(Vector2(270,235),"RESTAURANT TRIAL CLEAR",32)
		txt(Vector2(355,285),"Score: "+str(score),24)
		txt(Vector2(320,335),"Tap screen / press R to replay",20)

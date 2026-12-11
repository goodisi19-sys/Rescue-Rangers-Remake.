extends SceneTree
# Visual fixtures: use the actual campaign renderer, not a mockup or playthrough.
const GAME = preload("res://pixel/campaign.tscn")
const ART = preload("res://pixel/art/actors_pixel_v2.svg")
const OUT = "res://build/actor-visual/"
var g

func _initialize() -> void:
	call_deferred("run")

func capture(path: String) -> bool:
	g.queue_redraw()
	await process_frame
	await RenderingServer.frame_post_draw
	var im = root.get_texture().get_image()
	return im != null and not im.is_empty() and im.save_png(OUT+path)==OK

func run() -> void:
	root.size = Vector2i(960,540)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	var im = ART.get_image()
	if im==null or im.get_size()!=Vector2i(384,576):
		push_error("Unexpected actor texture dimensions")
		quit(1)
		return
	for id in range(8):
		var hashes = {}
		for frame in range(6):
			var src = Rect2i(id*48,frame*48,48,48)
			var pose = im.get_region(src)
			if pose.get_used_rect().size.x<10 or pose.get_used_rect().size.y<10:
				push_error("Empty actor frame")
				quit(1)
				return
			hashes[hash(pose.get_data())] = true
		if hashes.size()<4:
			push_error("Insufficient independent animation poses")
			quit(1)
			return
	g = GAME.instantiate()
	root.add_child(g)
	await process_frame
	g.set_physics_process(false)
	g.menu = false
	g.pad_active = true
	g.load_stage(0)
	g.camera_x = 0.0
	g.pos = Vector2(30,g.surface_at(30,120))
	# Deliberate actor arrangement to inspect legibility at normal in-game scale.
	g.enemies.clear()
	for id in range(4):
		var x = 70.0+id*88.0
		var p = Vector2(x,g.surface_at(x,100))
		g.enemies.append({"p":p,"home":p,"kind":id,"dir":1 if id%2==0 else -1,"phase":float(id),"fire":0.0,"warning":false})
	for frame in range(4):
		g.elapsed = 1.0+float(frame)*0.12
		for e in g.enemies:
			e.warning = frame==2
			e.fire = 3.0 if frame==3 else 0.0
		if not await capture("enemies-%d.png"%frame):
			quit(1)
			return
	for i in [2,5,8,11]:
		g.load_stage(i)
		var b = g.boss
		g.camera_x = clampf(float(b.arena)-100.0,0.0,maxf(0.0,g.world_width-480.0))
		g.pos = Vector2(float(b.arena)-20.0,g.surface_at(float(b.arena)-20.0,120))
		b.active = true
		for frame in range(4):
			b.attack = frame==2
			b.vulnerable = frame==0 or frame==3
			b.stun = 0.35 if frame==3 else 0.0
			b.phase_time = 0.6 if frame==0 or frame==3 else 0.3 if frame==2 else 0.15
			g.elapsed = 1.0+float(frame)*0.13
			if not await capture("boss-%02d-%d.png"%[i+1,frame]):
				quit(1)
				return
	print("ACTOR VISUAL CAPTURE: 20 frames")
	quit(0)

extends SceneTree
# Visual QA fixtures only. Actual stage marker distribution is checked before
# arranging four portraits on the real campaign renderer.
const GAME = preload("res://pixel/campaign.tscn")
const THEMES = preload("res://pixel/themed_enemies.gd")
const OUT = "res://build/themed-visual/"
var g

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	root.size = Vector2i(960,540)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	var hashes = {}
	for atlas in THEMES.ART:
		var im = atlas.get_image()
		if im == null or im.get_size()!=Vector2i(512,448):
			push_error("Theme atlas dimensions")
			quit(1)
			return
		for col in range(16):
			var portrait = im.get_region(Rect2i(col*32,0,32,28))
			if portrait.get_used_rect().size.x<10 or portrait.get_used_rect().size.y<10:
				push_error("Empty thematic enemy")
				quit(1)
				return
			hashes[hash(portrait.get_data())] = true
			for row in range(16):
				var pose = im.get_region(Rect2i(col*32,row*28,32,28))
				if pose.get_used_rect().size.x<8 or pose.get_used_rect().size.y<8:
					push_error("Empty thematic animation")
					quit(1)
					return
	if hashes.size()!=48:
		push_error("Duplicate thematic designs")
		quit(1)
		return
	for stage in range(12):
		for role in range(4):
			var ticks = 4 if role==3 else 6 if stage in [1,3,7,9,11] and role==0 else 8
			for i in range(4):
				if THEMES.pose(stage,role,(i*ticks+1)/50.0,false,0.0,0.0,true)!=[0,1,0,6][i]:
					push_error("Incorrect native walk cadence")
					quit(1)
					return
			if THEMES.pose(stage,role,0.0,true,0.0,0.0,true)!=2 or THEMES.pose(stage,role,0.0,false,0.2,0.0,true)!=3 or THEMES.pose(stage,role,0.0,false,0.0,0.1,true)!=7:
				push_error("Incorrect attack state animation")
				quit(1)
				return
	g = GAME.instantiate()
	root.add_child(g)
	await process_frame
	g.set_physics_process(false)
	g.menu = false
	g.pad_active = true
	var used = 0
	for stage in range(12):
		g.load_stage(stage)
		var present = {}
		for e in g.enemies:
			present[int(e.kind)] = true
		if present.size()!=4:
			push_error("Insufficient authored enemy variety")
			quit(1)
			return
		used += present.size()
		print("THEMED stage=",stage+1," actual roles=",present.keys())
		g.camera_x = 0.0
		g.pos = Vector2(30,g.surface_at(30,120))
		g.enemies.clear()
		for role in range(4):
			var x = 68.0+role*90.0
			var p = Vector2(x,g.surface_at(x,100))
			g.enemies.append({"p":p,"home":p,"kind":role,"dir":1 if role%2==0 else -1,"phase":float(role),"fire":0.0,"warning":false})
		for frame in range(6):
			g.elapsed = 1.0+frame*0.16
			for e in g.enemies:
				e.warning = frame==2
				e.fire = 3.0 if frame==3 else 0.0
				e["attack_time"] = 0.2 if frame==3 else 0.0
				e["recovery_time"] = 0.10 if frame==5 else 0.0
				e["anim_clock"] = (0.25 if int(e.kind)==3 else 0.49) if frame==4 else (0.09 if int(e.kind)==3 else 0.17) if frame==1 else 0.0
			g.queue_redraw()
			await process_frame
			await RenderingServer.frame_post_draw
			var im = root.get_texture().get_image()
			if im == null or im.is_empty() or im.save_png(OUT+"stage-%02d-pose-%d.png"%[stage+1,frame])!=OK:
				quit(1)
				return
	print("THEMED QA PASSED: 48 distinct designs, ",used," roles used in authored main rooms, 768 populated atlas cells, 72 runtime frames")
	quit(0)

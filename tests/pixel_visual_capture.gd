extends SceneTree
const GAME = preload("res://pixel/campaign.tscn")
func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	root.size = Vector2i(960,540)
	var g = GAME.instantiate()
	root.add_child(g)
	await process_frame
	g.set_physics_process(false)
	g.menu = false
	g.pad_active = true
	g.screen_mode = 1
	g.apply_screen_mode()
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://build/pixel-visual"))
	var count = 0
	for i in range(12):
		var all: Array = g.data["levels"][i]["screens"]
		for s in all:
			g.load_stage(i,str(s["id"]) if s["role"]=="bonus" else "")
			var room: Dictionary = {}
			for r in g.rooms:
				if r["screen"]["id"]==s["id"]:
					room = r
					break
			if room.is_empty():
				push_error("Missing visual room "+str(s["id"]))
				quit(1)
				return
			var x = float(room["offset"])+128
			g.pos = Vector2(x,g.surface_at(x,100))
			g.camera_x = clampf(x-240,0,maxf(0,g.world_width-480))
			g.elapsed = 1.3
			g.queue_redraw()
			await process_frame
			await RenderingServer.frame_post_draw
			var im = root.get_texture().get_image()
			if im==null or im.is_empty():
				push_error("Empty frame")
				quit(1)
				return
			var path = "res://build/pixel-visual/%02d-%s.png"%[i+1,str(s["id"])]
			if im.save_png(path)!=OK:
				push_error("Cannot save "+path)
				quit(1)
				return
			count += 1
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://build/reward-visual"))
	g.load_stage(1,"B01")
	g.pos = g.monty_pos-Vector2(25,0)
	g.hp = 2
	g.max_hp = 3
	g.tick_markers(false)
	g.queue_redraw()
	await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("res://build/reward-visual/monty.png")
	g.reward_summary = {"rr":63,"badge":true,"badges":1,"max_hp":3}
	g.badges = 1
	g.bonus_round.begin()
	g.bonus_round.step(1.0/60.0,[false,false,false,false,false,false])
	g.bonus_round.step(1.0/60.0,[false,false,false,true,false,false])
	g.queue_redraw()
	await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("res://build/reward-visual/red-ball.png")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://build/interface-visual"))
	g.load_stage(0)
	g.pad_active = false
	g.touch_mode = 1
	g.pos = Vector2(260,g.surface_at(260,100))
	g.camera_x = 0
	g.queue_redraw()
	await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("res://build/interface-visual/gameplay.png")
	g.open_settings()
	g.queue_redraw()
	await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("res://build/interface-visual/menu.png")
	g.activate_setting(5)
	g.queue_redraw()
	await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("res://build/interface-visual/layout.png")
	g.editing = false
	g.settings_open = false
	print("PIXEL VISUAL CAPTURE: "+str(count))
	quit(0 if count==121 else 1)

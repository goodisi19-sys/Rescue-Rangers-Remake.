extends RefCounted
const VERSION = 1
const BUILD = "golden-move-integrated-04acea7"
const FIELDS = ["pos","velocity","checkpoint","grounded","facing","coyote","jump_buffer","hp","lives","score","immunity","carrying","cover","dale","camera_x","elapsed","prev_jump","prev_action","prev_up","reset_requested","main_snapshot","used_checkpoints","gate_x","crates","enemies","bonuses","reward_items","monty_pos","collected_rewards","reward_stage","rr_count","badges","max_hp","reward_summary","reward_summary_time","pending_bonus_round","mechanisms","boss","shots","checkpoint_flash","message","message_time","dialogue_lines","dialogue_index","dialogue_next","dialogue_pressed","shown_final_intro","finished"]
const ROUND = ["active","clock","x","ball_x","ball_y","facing","holding","flying","result","result_time","prior_action","skip_latched"]
const ARRAYS = ["crates","enemies","bonuses","mechanisms","shots","dialogue_lines"]

static func capture(g) -> Dictionary:
	var state = {"version":VERSION,"build":BUILD,"stage":g.stage_index,"room":g.bonus_id,"fields":{},"round":{}}
	for key in FIELDS:
		var value = g.get(key)
		state.fields[key] = value.duplicate(true) if value is Array or value is Dictionary else value
	for key in ROUND:
		state.round[key] = g.bonus_round.get(key)
	return state

static func compatible(g, s: Variant) -> bool:
	if not s is Dictionary or s.get("version")!=VERSION or s.get("build")!=BUILD:
		return false
	if not s.get("stage") is int or int(s.stage)<0 or int(s.stage)>=12 or not s.get("room") is String:
		return false
	if not str(s.room).is_empty():
		var known = false
		for room in g.data["levels"][s.stage]["screens"]:
			if room["role"]=="bonus" and room["id"]==s.room:
				known = true
		if not known:
			return false
	if not s.get("fields") is Dictionary or not s.get("round") is Dictionary:
		return false
	for key in FIELDS:
		if not s.fields.has(key) or typeof(s.fields[key])!=typeof(g.get(key)):
			return false
	for key in ROUND:
		if not s.round.has(key) or typeof(s.round[key])!=typeof(g.bonus_round.get(key)):
			return false
	if not Vector2(s.fields.pos).is_finite() or not Vector2(s.fields.velocity).is_finite():
		return false
	if int(s.fields.max_hp)<3 or int(s.fields.max_hp)>5 or int(s.fields.hp)<0 or int(s.fields.hp)>int(s.fields.max_hp) or int(s.fields.lives)<0 or int(s.fields.lives)>9:
		return false
	for key in ["crates","enemies","mechanisms","shots"]:
		for item in s.fields[key]:
			if not item is Dictionary:
				return false
	for item in s.fields.bonuses:
		if not item is Vector2:
			return false
	return true

static func restore(g, s: Dictionary) -> bool:
	if not compatible(g,s):
		return false
	g.load_stage(int(s.stage),str(s.room))
	for key in FIELDS:
		var value = s.fields[key]
		if key in ARRAYS:
			var target: Array = g.get(key)
			target.assign(value.duplicate(true))
		else:
			g.set(key,value.duplicate(true) if value is Dictionary else value)
	for key in ROUND:
		g.bonus_round.set(key,s.round[key])
	g.menu = false
	g.settings_open = false
	g.editing = false
	g.pause_in_game = false
	g.fingers.clear()
	g.drag.clear()
	g.music_poll = 0.0
	g.queue_redraw()
	return true

static func write(g, path: String) -> bool:
	if g.menu or g.finished:
		return false
	var f = FileAccess.open(path+".tmp",FileAccess.WRITE)
	if f==null:
		return false
	f.store_var(capture(g),false)
	f.flush()
	var ok = f.get_error()==OK
	f.close()
	if not ok:
		DirAccess.remove_absolute(path+".tmp")
		return false
	return DirAccess.rename_absolute(path+".tmp",path)==OK

static func read(g, path: String) -> bool:
	var f = FileAccess.open(path,FileAccess.READ)
	if f==null or f.get_length()>4*1024*1024:
		return false
	var s = f.get_var(false)
	f.close()
	if not s is Dictionary:
		return false
	return restore(g,s)

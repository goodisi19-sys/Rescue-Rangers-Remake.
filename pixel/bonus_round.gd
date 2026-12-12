extends RefCounted
# One timed upward throw, three moving prizes. Uses regular gameplay controls.
const DURATION = 10.0
const FLOOR_Y = 365.0
const TARGET_Y = 154.0
const LEFT = 170.0
const RIGHT = 790.0
var active = false
var clock = 0.0
var x = 420.0
var ball_x = 480.0
var ball_y = FLOOR_Y-20.0
var facing = 1
var holding = false
var flying = false
var result = ""
var result_time = 0.0
var prior_action = true
var skip_latched = true

func begin() -> void:
	active = true
	clock = 0.0
	x = 420.0
	ball_x = 480.0
	ball_y = FLOOR_Y-20.0
	facing = 1
	holding = false
	flying = false
	result = ""
	result_time = 0.0
	prior_action = true
	skip_latched = true

func target_x(i: int) -> float:
	return LEFT+fposmod(90.0+float(i)*206.0+clock*145.0,RIGHT-LEFT)

func resolve(prize: String) -> void:
	if not result.is_empty():
		return
	result = prize
	flying = false
	holding = false
	result_time = 1.4

func step(dt: float, input: Array) -> String:
	if not active:
		return ""
	if not result.is_empty():
		result_time -= dt
		if result_time <= 0:
			active = false
			return result
		return ""
	clock += dt
	var action = bool(input[3])
	var up = bool(input[4])
	var edge = action and not prior_action
	var skip = up and not skip_latched
	prior_action = action
	skip_latched = up
	if skip and not flying:
		resolve("skip")
		return ""
	if not flying:
		if clock >= DURATION:
			resolve("miss")
			return ""
		var dir = int(bool(input[1]))-int(bool(input[0]))
		if dir!=0:
			facing = dir
		x = clampf(x+dir*235.0*dt,LEFT,RIGHT)
		if edge:
			if holding:
				holding = false
				flying = true
				ball_x = x
				ball_y = FLOOR_Y-58
			elif absf(x-ball_x)<=64:
				holding = true
		if holding:
			ball_x = x
			ball_y = FLOOR_Y-58
	else:
		var old = ball_y
		ball_y -= 410.0*dt
		# Swept vertical crossing avoids missing the prize between frames.
		if old>=TARGET_Y and ball_y<=TARGET_Y:
			for i in range(3):
				if absf(ball_x-target_x(i))<=29.0:
					resolve(["one","two","heart"][i])
					return ""
		if ball_y<92:
			resolve("miss")
	return ""

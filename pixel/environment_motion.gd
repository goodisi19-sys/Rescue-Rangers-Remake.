extends RefCounted

# Small room-scale effects stay above the playfield's usual footing.
const AMBER = Color(0.94, 0.72, 0.44, 0.52)
const STEEL = Color(0.57, 0.72, 0.76, 0.52)
const TEAL = Color(0.43, 0.70, 0.65, 0.55)
const COPPER = Color(0.88, 0.52, 0.39, 0.56)
const BEZEL = Color(0.12, 0.11, 0.15, 0.72)

static func draw(canvas: CanvasItem, stage: int, offset: float, room_index: int, elapsed: float) -> void:
	var age := elapsed + float(room_index) * 0.41
	match stage:
		0: _motes(canvas, offset, age, 62, AMBER)
		1: _drips(canvas, offset, age, 56, Color(0.64, 0.55, 0.62, 0.46))
		2: _motes(canvas, offset, age * 0.48, 30, STEEL)
		3: _drips(canvas, offset, age * 1.15, 101, TEAL)
		4: _indicators(canvas, offset, age, 88, AMBER)
		5: _ribbons(canvas, offset, age * 1.8, 63, STEEL)
		6: _indicators(canvas, offset, age * 0.72, 130, COPPER)
		7: _indicators(canvas, offset, age * 1.36, 90, AMBER)
		8: _indicators(canvas, offset, age * 1.44, 104, TEAL)
		9: _needle(canvas, offset, age, 174, 76, AMBER)
		10: _ribbons(canvas, offset, age * 0.64, 47, STEEL)
		11:
			_needle(canvas, offset, age * 1.32, 132, 112, COPPER)
			_indicators(canvas, offset, age * 0.88, 122, AMBER)

static func _motes(canvas: CanvasItem, offset: float, age: float, height: int, color: Color) -> void:
	for i in range(7):
		var x := 10 + posmod(i * 42 + floori(age * 8.0), 236)
		var y := height + posmod(i * 17 - floori(age * 5.0), 32)
		var size := 2 if posmod(floori(age * 3.0) + i, 4) == 3 else 1
		canvas.draw_rect(Rect2(offset + x, y, size, size), color)

static func _drips(canvas: CanvasItem, offset: float, age: float, height: int, color: Color) -> void:
	for i in range(3):
		var x := 37 + i * 87
		var cycle := fposmod(age * 0.83 + float(i) * 0.29, 1.0)
		if cycle < 0.69:
			var y := height + floori(cycle * cycle * 66.0)
			canvas.draw_rect(Rect2(offset + x, y, 1, 2), color)
		elif cycle < 0.91:
			var spread := 1 + floori((cycle - 0.69) * 37.0)
			canvas.draw_rect(Rect2(offset + x - spread, height + 32, spread * 2 + 1, 1), color)

static func _indicators(canvas: CanvasItem, offset: float, age: float, height: int, color: Color) -> void:
	for i in range(3):
		var x := 35 + i * 88
		var phase := posmod(floori(age * 5.0) + i * 2, 6)
		var muted := Color(color, color.a * 0.26)
		canvas.draw_rect(Rect2(offset + x - 1, height - 1, 14, 4), BEZEL)
		canvas.draw_rect(Rect2(offset + x, height, 12, 1), muted)
		canvas.draw_rect(Rect2(offset + x + phase * 2, height, 2, 2), color)

static func _ribbons(canvas: CanvasItem, offset: float, age: float, height: int, color: Color) -> void:
	for i in range(4):
		var x := 10 + posmod(19 + i * 61 - floori(age * 46.0), 228)
		var y := height + i * 9 + floori(sin(age * 3.0 + float(i)) * 3.0)
		canvas.draw_rect(Rect2(offset + x, y, 11 - i, 1), color)
		canvas.draw_rect(Rect2(offset + x + 3, y + 2, 5, 1), Color(color, color.a * 0.4))

static func _needle(canvas: CanvasItem, offset: float, age: float, x: int, y: int, color: Color) -> void:
	var direction := Vector2(sin(age * 2.4), -0.75).normalized()
	var hub := Vector2(offset + x, y)
	canvas.draw_rect(Rect2(hub - Vector2(9, 6), Vector2(19, 13)), BEZEL)
	canvas.draw_rect(Rect2(hub - Vector2(7, 9), Vector2(15, 18)), BEZEL)
	for dot in [Vector2(-7, -4), Vector2(-4, -7), Vector2(0, -8), Vector2(4, -7), Vector2(7, -4)]:
		canvas.draw_rect(Rect2(hub + dot, Vector2.ONE), Color(color, color.a * 0.44))
	for tick in range(2, 9):
		var point := (hub + direction * tick).round()
		canvas.draw_rect(Rect2(point, Vector2.ONE), color)
	canvas.draw_rect(Rect2(hub - Vector2.ONE, Vector2(3, 3)), color)

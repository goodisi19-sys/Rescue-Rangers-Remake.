extends RefCounted

const ART = preload("res://pixel/art/backdrops.png")
const WIDTH = 384
const HEIGHT = 240
const COLUMNS = 8

static func draw(canvas: CanvasItem, stage: int, camera_x: float, visible_width: float) -> void:
	var left := floori(camera_x)
	var width := ceili(visible_width)
	if width <= 0:
		return
	_draw_layer(canvas, stage * 2, left, width, floori(camera_x * 0.22))
	_draw_layer(canvas, stage * 2 + 1, left, width, floori(camera_x * 0.57))

static func _draw_layer(canvas: CanvasItem, slot: int, left: int, width: int, scroll: int) -> void:
	var origin := Vector2i((slot % COLUMNS) * WIDTH, floori(float(slot) / COLUMNS) * HEIGHT)
	var source_x := posmod(scroll, WIDTH)
	var remaining := width
	var screen_x := left
	while remaining > 0:
		var span := mini(remaining, WIDTH - source_x)
		var dest := Rect2(screen_x, 0, span, HEIGHT)
		var source := Rect2(origin.x + source_x, origin.y, span, HEIGHT)
		canvas.draw_texture_rect_region(ART, dest, source)
		remaining -= span
		screen_x += span
		source_x = 0

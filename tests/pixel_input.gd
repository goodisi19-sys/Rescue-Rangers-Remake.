extends SceneTree

const GAME = preload("res://pixel/campaign.tscn")

var failed := 0

func _initialize() -> void:
	call_deferred("run")

func check(condition: bool, label: String) -> void:
	if not condition:
		failed += 1
		push_error(label)

func tap(game: Node, position: Vector2) -> void:
	var touch := InputEventScreenTouch.new()
	touch.position = position
	touch.pressed = true
	game._input(touch)
	touch.pressed = false
	game._input(touch)

func click(game: Node, position: Vector2, device: int) -> void:
	var mouse := InputEventMouseButton.new()
	mouse.device = device
	mouse.position = position
	mouse.button_index = MOUSE_BUTTON_LEFT
	mouse.pressed = true
	game._input(mouse)

func run() -> void:
	var game = GAME.instantiate()
	root.add_child(game)
	game.set_physics_process(false)

	var character := Vector2(480, 346)
	game.dale = false
	tap(game, character)
	click(game, character, InputEvent.DEVICE_ID_EMULATION)
	check(game.dale, "One touchscreen tap must switch character once")
	click(game, character, 0)
	check(not game.dale, "A physical mouse must still switch character")

	game.menu = false
	game.begin_dialogue("intro", false)
	var dialogue := Vector2(480, 435)
	tap(game, dialogue)
	click(game, dialogue, InputEvent.DEVICE_ID_EMULATION)
	check(game.dialogue_index == 1, "One touchscreen tap must advance one dialogue line")

	var start := InputEventJoypadButton.new()
	start.button_index = JOY_BUTTON_START
	start.pressed = true
	game._input(start)
	check(game.pause_in_game, "Gamepad Start must pause during a dialogue")
	tap(game, Vector2(843, 30))
	check(not game.pause_in_game and game.dialogue_index == 1,
		"Touch resume must preserve the paused dialogue line")
	game._input(start)
	tap(game, Vector2(480, 340))
	check(game.menu and not game.pause_in_game and game.dialogue_lines.is_empty(),
		"Touch return to menu must close the paused dialogue")

	game.menu = false
	game.finished = true
	game.menu_index = 0
	game.dale = false
	var down := InputEventKey.new()
	down.keycode = KEY_DOWN
	down.pressed = true
	game._input(down)
	check(game.menu_index == 1, "Keyboard must navigate the menu after the finale")
	var dpad_down := InputEventJoypadButton.new()
	dpad_down.button_index = JOY_BUTTON_DPAD_DOWN
	dpad_down.pressed = true
	game._input(dpad_down)
	check(game.menu_index == 2, "Gamepad D-pad must navigate the menu after the finale")
	game._input(start)
	check(game.dale and not game.pause_in_game,
		"Gamepad Start must activate the completed campaign menu instead of pausing")

	game.queue_free()
	if failed == 0:
		print("PIXEL INPUT TESTS PASSED")
	quit(0 if failed == 0 else 1)

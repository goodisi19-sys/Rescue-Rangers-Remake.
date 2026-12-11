extends RefCounted
# Per-level enemy identities; slot maps to the existing proven combat role.
const NAMES = [["Пёс-печник","Крыса-пекарь","Кекс с начинкой","Мучной мотылёк"],["Погребной паук","Мышь-кладовщик","Жук-бочонок","Погребная летучая мышь"],["Крышный кот","Ворона с гайкой","Сторож-дымник","Ночная летучая мышь"],["Краб коллектора","Лягушка","Рыба-автомат","Канализационная стрекоза"],["Кот-контролёр","Крыса-кондуктор","Робот-охранник","Сигнальный дрон"],["Кот-охранник вагона","Мышь-проводник","Робот-уборщик","Вентиляционная оса"],["Куча металлолома","Крыса-механик","Робот-тележка","Ворона-сборщик"],["Механический паук","Робот-сварщик","Робот-погрузчик","Летающий инспектор"],["Робот-штурмовик","Робот-гранатомётчик","Мини-танк","Разведывательный дрон"],["Заводной жук","Часовой робот","Часовой молоток","Заводная кукушка"],["Кот-пилот","Птица-механик","Палубная турель","Винтовой дрон"],["Механический скорпион","Кот-инженер","Паровой робот","Искровой автомат"]]
const ART = [preload("res://pixel/art/themed_enemies_0.svg"),preload("res://pixel/art/themed_enemies_1.svg"),preload("res://pixel/art/themed_enemies_2.svg")]
static func draw(game: Node2D, stage: int, role: int, destination: Rect2, frame: int, direction: int, tint: Color = Color.WHITE) -> void:
	var s = clampi(stage,0,11)
	var column = (s%4)*4+clampi(role,0,3)
	var row = clampi(frame,0,7)+(8 if direction<0 else 0)
	game.draw_texture_rect_region(ART[s/4],destination,Rect2(column*32,row*28,32,28),tint)

# Eight native poses: idle, stride A, anticipation, release, hit, defeat,
# stride B, recovery. Walk/flight animation depends on local movement,
# not the overall level timer.
static func pose(stage: int, role: int, clock: float, warning: bool, attack_time: float, recovery_time: float, moving: bool) -> int:
	if warning:
		return 2
	if attack_time>0.0:
		return 3
	if recovery_time>0.0:
		return 7
	if not moving and role!=3:
		return 0
	var ticks = 4 if role==3 else 6 if stage in [1,3,7,9,11] and role==0 else 8
	return [0,1,0,6][floori(maxf(0.0,clock)*50.0/float(ticks)+0.00001)%4]

extends RefCounted
# Per-type tuning: patrol speed, attack speed, range X/Y, warning seconds,
# cooldown seconds, patrol radius, flying amplitude/frequency, projectile identity.
# Role geometry and damage remain shared; the profiles define distinct rhythms.
const PROFILES = [[[29,60,66,23,0.4,2.4,26,0,0,"charge"],[27,78,110,60,0.4,2.9,24,0,0,"pastry"],[26,87,104,52,0.38,2.9,22,0,0,"cream"],[39,24,108,58,0.38,3,28,8,2.7,"flour"]],[[35,54,54,23,0.35,2.4,25,0,0,"scuttle"],[29,74,112,60,0.4,2.8,25,0,0,"crate"],[25,90,105,50,0.36,2.7,21,0,0,"shell"],[44,25,115,60,0.36,2.9,29,10,3.3,"echo"]],[[31,67,72,24,0.35,2.5,26,0,0,"pounce"],[32,82,120,62,0.42,2.9,25,0,0,"nut"],[24,96,112,55,0.42,2.7,22,0,0,"soot"],[41,30,120,63,0.38,2.8,29,11,3.1,"echo"]],[[30,55,59,24,0.4,2.6,25,0,0,"claw"],[27,67,102,58,0.4,2.8,23,0,0,"tongue"],[29,91,112,54,0.36,2.7,24,0,0,"bubble"],[41,32,115,63,0.36,2.8,27,6,4.2,"droplet"]],[[33,63,64,24,0.35,2.6,25,0,0,"charge"],[31,79,115,60,0.38,2.8,25,0,0,"ticket"],[35,101,118,55,0.38,2.5,26,0,0,"pulse"],[36,21,105,62,0.4,3,25,5,2.4,"signal"]],[[31,62,66,24,0.4,2.6,24,0,0,"pounce"],[30,74,114,60,0.4,2.9,24,0,0,"bag"],[28,92,106,52,0.4,2.8,23,0,0,"soap"],[43,33,119,63,0.37,2.8,28,9,3.6,"sting"]],[[26,52,60,23,0.42,2.6,23,0,0,"ram"],[29,85,116,62,0.38,2.8,26,0,0,"wrench"],[34,99,118,54,0.38,2.5,27,0,0,"scrap"],[42,29,118,62,0.38,2.9,29,9,2.8,"nut"]],[[36,58,60,24,0.36,2.6,26,0,0,"scuttle"],[25,76,108,58,0.42,2.9,22,0,0,"weld"],[29,93,110,52,0.4,2.7,24,0,0,"fork"],[36,22,110,62,0.4,3,26,5,2.6,"signal"]],[[33,64,68,24,0.35,2.6,26,0,0,"ram"],[29,84,118,62,0.42,2.9,25,0,0,"grenade"],[28,104,124,55,0.38,2.5,25,0,0,"shell"],[42,30,120,64,0.38,2.8,28,8,3.1,"pulse"]],[[33,57,58,23,0.38,2.6,24,0,0,"scuttle"],[28,76,112,61,0.42,2.8,23,0,0,"cog"],[25,90,105,52,0.44,2.8,22,0,0,"hammer"],[40,27,115,62,0.42,2.9,26,10,2.5,"cog"]],[[33,65,68,24,0.38,2.6,26,0,0,"charge"],[30,83,118,62,0.4,2.8,25,0,0,"wrench"],[24,105,124,55,0.4,2.7,22,0,0,"shell"],[39,30,118,63,0.38,2.8,28,6,3.4,"wind"]],[[34,60,62,23,0.37,2.6,25,0,0,"claw"],[29,84,118,62,0.42,2.8,25,0,0,"wrench"],[26,94,112,54,0.42,2.8,23,0,0,"steam"],[42,31,120,64,0.38,2.8,27,8,3.8,"pulse"]]]
static func profile(stage: int, role: int) -> Array:
	return PROFILES[clampi(stage,0,11)][clampi(role,0,3)]

static func gravity_for(effect: String, role: int) -> float:
	if role!=1:
		return 0.0
	match effect:
		"pastry", "ticket", "bag", "cog": return 205.0
		"grenade", "crate", "wrench", "nut": return 250.0
		"tongue", "weld": return 170.0
		_: return 230.0

static func projectile(effect: String, role: int, speed: float, aim: float) -> Vector2:
	if role==1:
		var lift = -105.0
		if effect in ["pastry","ticket","bag"]: lift = -92.0
		elif effect in ["grenade","crate","nut"]: lift = -115.0
		elif effect in ["tongue","weld"]: lift = -73.0
		return Vector2(aim*speed,lift)
	if role==2:
		return Vector2(aim*speed,0)
	var fall = 80.0
	if effect in ["flour","echo","wind"]: fall = 68.0
	elif effect in ["sting","pulse"]: fall = 91.0
	return Vector2(aim*speed,fall)

extends RefCounted
# Exact stock action-associated commands verified on Europe PAL.
# Landing is a conservative association of $72; no invented jump cue.
const CUES = {"collect":0x22,"throw":0x24,"damage":0x25,"impact":0x2d,"confirm":0x32,"pickup":0x52,"land":0x72}
const PRIORITY = {0:0,0x32:1,0x72:2,0x52:3,0x24:4,0x22:5,0x2d:6,0x25:7}
static func cue(event: String) -> int:
	return int(CUES.get(event,0))
static func choose(current: int, incoming: int) -> int:
	return incoming if int(PRIORITY.get(incoming,0))>=int(PRIORITY.get(current,0)) else current

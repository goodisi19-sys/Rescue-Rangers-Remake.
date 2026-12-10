"""Host reference for one-shot campaign dialogue event dispatch.

Runtime integration must persist seen scene IDs and story flags and invoke
this contract only after the corresponding gameplay event is confirmed.
"""
def dispatch(manifest, scene_id, stage, flags, seen):
    scenes = {scene["id"]: scene for scene in manifest["scenes"]}
    if len(scenes) != len(manifest["scenes"]):
        raise ValueError("Duplicate scene ID")
    scene = scenes.get(scene_id)
    if scene is None:
        raise ValueError("Unknown scene")
    if scene.get("stage") != stage:
        raise ValueError("Scene belongs to another stage")
    if scene_id in seen or not set(scene.get("requires", [])) <= set(flags):
        return None
    return {"offset": scene["offset"], "length": scene["length"],
            "scene_id": scene_id, "sets": tuple(scene.get("sets", []))}

def complete(pending, flags, seen):
    """Commit story effects only after the dialogue has completed."""
    if pending is None:
        return frozenset(flags), frozenset(seen)
    return (frozenset(flags) | frozenset(pending["sets"]),
            frozenset(seen) | {pending["scene_id"]})

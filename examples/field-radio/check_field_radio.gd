extends SceneTree
## Headless measurement of the imported FieldRadio.glb. See GODOT.md.
## Copy this file into a Godot project next to FieldRadio.glb, import the
## GLB once with default settings, then run:
##   godot --headless --path <project> --script check_field_radio.gd
## Prints the node tree, mesh AABB, and per-surface material, triangle
## count and AABB data, then quits 0 (pass) or 2 (fail).

const EXPECTED_SIZE_M := Vector3(0.3625, 0.29915, 0.16145)  # X width, Y height, Z depth
const TOL_M := 0.0015
var failures: Array[String] = []


func _init() -> void:
	call_deferred("run")


func fmt(v: Vector3) -> String:
	return "(%.5f, %.5f, %.5f)" % [v.x, v.y, v.z]


func check(label: String, ok: bool) -> void:
	print("CHECK %s: %s" % [label, "PASS" if ok else "FAIL"])
	if not ok:
		failures.append(label)


func walk(node: Node, depth: int) -> void:
	var extra := ""
	if node is Node3D:
		var n3 := node as Node3D
		var euler_deg: Vector3 = n3.global_transform.basis.get_euler() * (180.0 / PI)
		extra = " pos=%s rot_deg=%s scale=%s" % [
			fmt(n3.global_position),
			fmt(euler_deg),
			fmt(n3.global_transform.basis.get_scale())]
	print("NODE %s%s:%s%s" % ["  ".repeat(depth), node.name, node.get_class(), extra])
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		var aabb: AABB = mi.mesh.get_aabb()
		var global_aabb: AABB = mi.global_transform * aabb
		print("  MESH_AABB_LOCAL pos=%s size=%s" % [fmt(aabb.position), fmt(aabb.size)])
		print("  MESH_AABB_GLOBAL pos=%s size=%s" % [fmt(global_aabb.position), fmt(global_aabb.size)])
		print("  MESH_AABB_GLOBAL_CM size=%s min=%s max=%s" % [
			fmt(global_aabb.size * 100.0),
			fmt(global_aabb.position * 100.0),
			fmt((global_aabb.position + global_aabb.size) * 100.0)])
		check("size_matches_blender_reference", global_aabb.size.distance_to(EXPECTED_SIZE_M) <= TOL_M)
		check("pivot_at_base_min_y_is_zero", absf(global_aabb.position.y) <= TOL_M)
		check("root_at_origin", (mi.global_position - Vector3.ZERO).length() <= TOL_M)
		for s in mi.mesh.get_surface_count():
			var mat: Material = mi.mesh.surface_get_material(s)
			var mat_name := "<none>"
			var albedo := ""
			if mat != null:
				mat_name = mat.resource_name
				if mat is StandardMaterial3D:
					var sm := mat as StandardMaterial3D
					albedo = " albedo=%s metallic=%.3f roughness=%.3f" % [
						str(sm.albedo_color), sm.metallic, sm.roughness]
			var surf_arrays: Array = mi.mesh.surface_get_arrays(s)
			var index_array: PackedInt32Array = surf_arrays[Mesh.ARRAY_INDEX]
			var vert_array: PackedVector3Array = surf_arrays[Mesh.ARRAY_VERTEX]
			var tri_count: int = index_array.size() / 3 if index_array.size() > 0 else vert_array.size() / 3
			var saabb: AABB = surface_aabb(mi.mesh, s)
			var gsaabb: AABB = mi.global_transform * saabb
			print("  SURFACE %d material='%s' tris=%d pos=%s size=%s end=%s%s" % [
				s, mat_name, tri_count, fmt(gsaabb.position), fmt(gsaabb.size),
				fmt(gsaabb.position + gsaabb.size), albedo])
			if mat_name == "Tangerine":
				check("tangerine_grip_reaches_top", absf(gsaabb.position.y + gsaabb.size.y - EXPECTED_SIZE_M.y) <= TOL_M)
			if mat_name == "Display":
				check("display_on_front_positive_z", gsaabb.position.z > 0.05)
	for child in node.get_children():
		walk(child, depth + 1)


func surface_aabb(mesh: Mesh, s: int) -> AABB:
	# ArrayMesh has no surface_get_aabb() in this build; compute from vertices.
	var arrays: Array = mesh.surface_get_arrays(s)
	var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var lo := Vector3(INF, INF, INF)
	var hi := Vector3(-INF, -INF, -INF)
	for v in verts:
		lo = lo.min(v)
		hi = hi.max(v)
	return AABB(lo, hi - lo)


func run() -> void:
	print("GODOT_VERSION:", Engine.get_version_info()["string"])
	var packed: PackedScene = load("res://FieldRadio.glb")
	check("glb_loads_as_packed_scene", packed != null)
	if packed == null:
		quit(2)
		return
	var inst: Node = packed.instantiate()
	root.add_child(inst)
	walk(inst, 0)
	print("RESULT:", "PASS" if failures.is_empty() else "FAIL %s" % str(failures))
	quit(0 if failures.is_empty() else 2)

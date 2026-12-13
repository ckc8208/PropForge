extends SceneTree
## Headless measurement of the imported FieldRadio.glb. See GODOT.md.
## Copy this file into a Godot project next to FieldRadio.glb, import the
## GLB once with default settings, then run:
##   godot --headless --path <project> --script check_field_radio.gd
## Pass another GLB in the project after `--` to check a variant:
##   godot --headless --path <project> --script check_field_radio.gd -- res://NoMesh.glb
## Prints the node tree, mesh AABB, and per-surface material, triangle
## count and AABB data, then quits 0 (pass) or 2 (fail).

const DEFAULT_GLB := "res://FieldRadio.glb"
const EXPECTED_SIZE_M := Vector3(0.3625, 0.29915, 0.16145)  # X width, Y height, Z depth
const EXPECTED_MIN_M := Vector3(-0.18125, 0.0, -0.06725)
const EXPECTED_TRIANGLES := 21280
const TOL_M := 0.0015
const TOL_ROT := 0.001  # radians
const EXPECTED_MATERIALS := {
	"Lagoon enamel": 1700,
	"Brass": 4320,
	"Ivory": 3408,
	"Graphite": 3952,
	"Rubber": 3128,
	"Display": 108,
	"Sea glass": 1188,
	"Tangerine": 1096,
	"Steel": 2380,
}
var failures: Array[String] = []
var meshes: Array[MeshInstance3D] = []
var material_tris := {}
var surface_aabbs := {}


func _init() -> void:
	call_deferred("run")


func fmt(v: Vector3) -> String:
	return "(%.5f, %.5f, %.5f)" % [v.x, v.y, v.z]


func check(label: String, ok: bool) -> void:
	print("CHECK %s: %s" % [label, "PASS" if ok else "FAIL"])
	if not ok:
		failures.append(label)


func transform_ok(label: String, node: Node3D) -> void:
	var basis := node.transform.basis
	check("%s_position_at_origin" % label, node.position.length() <= TOL_M)
	check("%s_rotation_identity" % label, basis.get_rotation_quaternion().get_angle() <= TOL_ROT)
	check("%s_scale_identity" % label, basis.get_scale().distance_to(Vector3.ONE) <= 0.001)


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
		meshes.append(mi)
		var aabb: AABB = mi.mesh.get_aabb()
		var global_aabb: AABB = mi.global_transform * aabb
		print("  MESH_AABB_LOCAL pos=%s size=%s" % [fmt(aabb.position), fmt(aabb.size)])
		print("  MESH_AABB_GLOBAL pos=%s size=%s" % [fmt(global_aabb.position), fmt(global_aabb.size)])
		print("  MESH_AABB_GLOBAL_CM size=%s min=%s max=%s" % [
			fmt(global_aabb.size * 100.0),
			fmt(global_aabb.position * 100.0),
			fmt((global_aabb.position + global_aabb.size) * 100.0)])
		check("size_matches_blender_reference", global_aabb.size.distance_to(EXPECTED_SIZE_M) <= TOL_M)
		# A parent can move the mesh without changing its local transform or size.
		check("global_min_matches_reference", global_aabb.position.distance_to(EXPECTED_MIN_M) <= TOL_M)
		check("pivot_at_base_min_y_is_zero", absf(global_aabb.position.y) <= TOL_M)
		transform_ok("mesh", mi)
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
			material_tris[mat_name] = material_tris.get(mat_name, 0) + tri_count
			var saabb: AABB = surface_aabb(mi.mesh, s)
			var gsaabb: AABB = mi.global_transform * saabb
			surface_aabbs[mat_name] = gsaabb
			print("  SURFACE %d material='%s' tris=%d pos=%s size=%s end=%s%s" % [
				s, mat_name, tri_count, fmt(gsaabb.position), fmt(gsaabb.size),
				fmt(gsaabb.position + gsaabb.size), albedo])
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


func check_materials() -> void:
	check("exactly_one_mesh", meshes.size() == 1)
	check("material_count", material_tris.size() == EXPECTED_MATERIALS.size())
	var total := 0
	for name in material_tris:
		total += material_tris[name]
	check("total_triangles", total == EXPECTED_TRIANGLES)
	for name in EXPECTED_MATERIALS:
		var present: bool = material_tris.has(name)
		check("material_%s_present" % name, present)
		if present:
			check("triangles_%s" % name, material_tris[name] == EXPECTED_MATERIALS[name])
	if surface_aabbs.has("Tangerine"):
		var grip: AABB = surface_aabbs["Tangerine"]
		check("tangerine_grip_reaches_top", absf(grip.position.y + grip.size.y - EXPECTED_SIZE_M.y) <= TOL_M)
	if surface_aabbs.has("Display"):
		var display: AABB = surface_aabbs["Display"]
		check("display_on_front_positive_z", display.position.z > 0.05)


func run() -> void:
	print("GODOT_VERSION:", Engine.get_version_info()["string"])
	var glb_path := DEFAULT_GLB
	for arg in OS.get_cmdline_user_args():
		if arg.ends_with(".glb"):
			glb_path = arg
	print("GLB:", glb_path)
	var packed: PackedScene = load(glb_path)
	check("glb_loads_as_packed_scene", packed != null)
	if packed == null:
		quit(2)
		return
	var inst: Node = packed.instantiate()
	root.add_child(inst)
	if inst is Node3D:
		transform_ok("root", inst as Node3D)
	else:
		check("root_is_node3d", false)
	walk(inst, 0)
	check_materials()
	print("RESULT:", "PASS" if failures.is_empty() else "FAIL %s" % str(failures))
	quit(0 if failures.is_empty() else 2)

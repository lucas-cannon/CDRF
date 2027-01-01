"""Tests of format 4.0 that wait while CDRF is rebuilt as a thin core with schemas.

They are skipped, not deleted: the build Action that brings a part back rewrites its tests in the new form and takes
its lines out of `WAITING`. An Action is named by its Hash in the owner's work graph.
"""
SECOND = "couplings, tendons and soft parts: the second version, no build Action yet"
GONE = "slider-cranks are not in the new form"
OPEN = "no build Action has it: whether it comes back is the owner's to decide"


def replaced(by: str) -> str:
    return f"format 4.0; the new form's test is in {by}"


CORE, HASH, SCHEMAS, GRAPH, FRAMES, BODIES = (replaced(f"tests/{f}.py") for f in (
    "test_core", "test_space_hash", "test_schemas", "test_graph", "test_frames", "test_bodies"))
JOINTS, DRIVES = replaced("tests/test_joints.py"), replaced("tests/test_drives_sensors.py")
MJCF, SETS = replaced("tests/test_to_mjcf.py"), replaced("tests/test_sets.py")
SIMULATOR = f"settings for one simulator: {OPEN}"
ROOT = "naming a root is not in the new form: a robot is built out from its anchored nodes (tests/test_frames.py)"

# file → reason, or file → {test: reason}, where "*" stands for the file's other tests
WAITING = {
    "test_batch": "many robots at once is not in the new form: build Action wx49h measures whether it is needed",
    "test_cli": {"*": replaced("tests/test_command_line.py"), "test_convert_writes_the_file_and_sidecar": MJCF,
                 "test_convert_defaults_to_the_inputs_name": MJCF, "test_convert_refuses_a_space_and_strict_losses_without_writing": MJCF},
    "test_convert": {"*": MJCF, "test_compliance_is_reported_on_rigid_and_jointed_edges": SECOND},
    "test_couplings": SECOND,
    "test_derive": f"derived spaces and imports: {OPEN}",
    "test_drives": {"*": MJCF, "test_a_followers_position_drive_moves_its_leader": SECOND,
                    "test_the_gripper_drives_its_anchor_joints": SECOND, "test_the_gripper_reaches_its_targets_with_mujocos_defaults": SECOND},
    "test_edit": f"the Python editing helpers: {OPEN}",
    "test_files": CORE,
    "test_graph_program": {
        "*": CORE,
        "test_rule_families_validate_and_resolve": "parent, children, subtree and depth: replaced in tests/test_frames.py; neighbors, "
            f"is_connected and is_tree: in tests/test_graph.py; drives and joints: in tests/test_drives_sensors.py; tags, paths, distance, ancestors, leaves, "
            f"degree, components and cycles: {OPEN}",
        "test_cycle_and_disconnected_topology_remain_queryable_but_not_rooted":
            "loops and separate pieces have roots in the new form, so depth is no longer refused there (tests/test_frames.py)",
        "test_welded_anchor_is_the_root_fallback_even_if_not_first": FRAMES,
        "test_joint_and_drive_counts_include_selected_anchors_and_passive_hinges": DRIVES,
        "test_graph_dependent_shape_defers_derived_mass_rules_at_space_defaults": BODIES,
        "test_graph_dependent_material_density_defers_derived_mass_validation": BODIES,
        "test_imported_formula_selectors_keep_declaring_space_ownership": f"imports: {OPEN}",
    },
    "test_hash": HASH,
    "test_light_check": CORE,
    "test_mjcf": {"*": MJCF,
                  "test_fixtures_compile_in_mujoco": f"{MJCF}, on walker and robots made there; the gripper waits for couplings, {SECOND}"},
    "test_namespaces": f"namespaces and imports: {OPEN}",
    "test_numeric_values": CORE,
    "test_prototype_parity": "format 4.0; its poses are in tests/test_frames.py, its bodies in tests/test_bodies.py, and joints are compared on walker in tests/test_joints.py",
    "test_references": f"parameters that name a type or a robot: {OPEN}",
    "test_resolve": {
        "*": BODIES,
        "test_primitive_mass_properties": None,
        "test_inertia_scaling_rules": f"a rule for how a stated inertia follows a scale: expressions say it in the new form (tests/test_bodies.py); as a rule: {OPEN}",
        "test_user_and_simulator_features": f"settings for one simulator on a type: {OPEN}",
        "test_drive_axis_is_mapped_into_the_joint_frame": "a drive has no axis in the new form: the joint it points at has it",
        "test_anchor_axis_is_in_the_world_frame": "an axis to the world is in the anchor's frame in the new form (tests/test_joints.py)",
        "test_initial_from_the_graph_overrides_the_type": JOINTS,
        "test_base_is_the_first_anchored_node": FRAMES, "test_poses_are_consistent_across_inverted_edges": FRAMES,
        "test_cycles_and_components": FRAMES, "test_the_graph_root_is_the_base": ROOT,
        "test_a_bad_root_is_refused": ROOT, "test_root_false_keeps_the_hash": ROOT,
        "test_format_only_elements_resolve": SECOND,
        "test_imports_qualify_names_and_read_their_own_parameters": f"imports: {OPEN}",
    },
    "test_rigid_merge": {"*": MJCF, "test_merge_controls_require_booleans": SETS},
    "test_root_selection": ROOT,
    "test_settings": {"*": SIMULATOR, "test_the_integrator_is_written_and_compiles": MJCF, "test_settings_change_the_space_hash": SETS,
                      "test_collision_bits_make_shapes_touch_exactly_when_the_groups_say": MJCF},
    "test_slider_cranks": GONE,
    "test_structural_constraints": GRAPH,
    "test_tags": f"tags: {OPEN}",
    "test_tendons": SECOND,
    "test_validate": {
        "*": CORE,
        "test_space_rule": "format 4.0; the rules of bodies are in tests/test_bodies.py, those of joints and drives in tests/test_joints.py and tests/test_drives_sensors.py, the core's own in tests/test_core.py",
        "test_graph_rule": GRAPH,
        "test_where_filter": f"'where' on an edge type: {OPEN}",
        "test_a_reference_names_only_existing_node_types": f"parameters that name a type: {OPEN}",
        "test_a_graph_sets_no_reference": f"parameters that name a type: {OPEN}",
        "test_a_reference_round_trips": f"parameters that name a type: {OPEN}",
        "test_hyperedge_rule": SECOND, "test_hyperedge_joint_index_and_site_must_exist": SECOND,
        "test_coupling_rule": SECOND, "test_couplings_may_chain_and_branch": SECOND,
        "test_a_ratio_that_is_0_at_its_defaults_is_refused_only_in_a_graph": SECOND,
        "test_missing_drive": DRIVES,
        "test_import_must_hash_to_its_pin": f"imports: {OPEN}",
        "test_import_and_graph_space_found_by_search": f"imports: {OPEN}",
    },
    "test_zero_offset": {
        "*": JOINTS,
        "test_serial_offsets_preserve_kinematics": MJCF,
        "test_anchor_offsets_preserve_existing_pivots_in_series": "a joint to the world has no zero offset in the new form: the anchor's pose says it",
        "test_offset_does_not_shift_position_targets_or_spring_rest": MJCF, "test_omitted_and_zero_offsets_have_identical_output": MJCF,
    },
}


def reason(file: str, test: str):
    """Why a test waits, or `None` when it doesn't."""
    entry = WAITING.get(file)
    return entry.get(test, entry.get("*")) if isinstance(entry, dict) else entry

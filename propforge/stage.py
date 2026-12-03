# SPDX-License-Identifier: GPL-3.0-or-later
"""Temporary scene staging and evaluated-mesh snapshots."""

import math
from contextlib import contextmanager

import bpy

class _Stage:
    """Own every temporary ID explicitly: never delete objects by name/prefix."""
    def __init__(self, context):
        self.context = context
        self.window = context.window
        self.original_scene = context.scene
        self.original_layer = context.view_layer
        self.owned = []
        self.scene = bpy.data.scenes.new("__PropReview_Temporary__")
        self.layer = self.scene.view_layers[0]
        self.scene.frame_set(self.original_scene.frame_current,
                             subframe=self.original_scene.frame_subframe)

    def own(self, collection, item):
        self.owned.append((collection, item))
        return item

    def object(self, name, data):
        obj = self.own(bpy.data.objects, bpy.data.objects.new(name, data))
        self.scene.collection.objects.link(obj)
        return obj

    def activate(self):
        if self.window:
            self.window.scene = self.scene
            self.window.view_layer = self.layer

    def close(self):
        if self.window and self.window.scene == self.scene:
            self.window.scene = self.original_scene
            self.window.view_layer = self.original_layer
        # Objects must release their meshes/materials before other IDs are freed.
        for collection, item in reversed(self.owned):
            if collection == bpy.data.objects:
                collection.remove(item, do_unlink=True)
        bpy.data.scenes.remove(self.scene, do_unlink=True)
        for collection, item in reversed(self.owned):
            if collection != bpy.data.objects:
                collection.remove(item, do_unlink=True)
        self.owned.clear()


@contextmanager
def _temporary_stage(context):
    stage = _Stage(context)
    try:
        yield stage
    finally:
        stage.close()


def _snapshot(context, src, stage):
    """Copy the displayed result, without changing modifiers on the original."""
    depsgraph = context.evaluated_depsgraph_get()
    # new_from_object does not include unrealized instance-only geometry.
    for instance in depsgraph.object_instances:
        parent = instance.parent
        if instance.is_instance and parent and parent.original == src:
            raise RuntimeError("Realize this object's instances first (Geometry Nodes: Realize Instances).")
    evaluated = src.evaluated_get(depsgraph)
    matrix = evaluated.matrix_world.copy()
    if any(not math.isfinite(value) for row in matrix for value in row):
        raise RuntimeError("The object has an invalid transform. Fix its location, rotation or scale.")
    mesh = bpy.data.meshes.new_from_object(
        evaluated, preserve_all_data_layers=True, depsgraph=depsgraph)
    stage.own(bpy.data.meshes, mesh)
    if not mesh.vertices or not mesh.polygons:
        raise RuntimeError("The selected object has no evaluated mesh faces.")
    if any(not all(math.isfinite(c) for c in v.co) for v in mesh.vertices):
        raise RuntimeError("The mesh contains invalid vertex coordinates.")
    obj = stage.object("__PropReview_Model__", mesh)
    obj.matrix_world = matrix
    obj.color = evaluated.color
    obj.pass_index = evaluated.pass_index
    # Preserve object-linked material overrides, without modifying any material.
    for i, slot in enumerate(evaluated.material_slots):
        if i < len(obj.material_slots):
            obj.material_slots[i].link = 'OBJECT'
            obj.material_slots[i].material = slot.material
    return obj, matrix

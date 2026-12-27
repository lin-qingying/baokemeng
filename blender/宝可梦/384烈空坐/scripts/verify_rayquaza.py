"""回读裂空座源工程和 GLB，检查骨架、动作、蒙皮及往返几何误差。"""
import json
import math
import struct
from pathlib import Path
import bpy
import numpy as np
from mathutils.kdtree import KDTree

HERE = Path(__file__).resolve().parents[1]


def read_glb():
    """直接检查 GLB 二进制结构，防止导出器静默漏掉动作或蒙皮。"""
    raw = (HERE / 'rayquaza.glb').read_bytes()
    magic, version, length = struct.unpack_from('<III', raw)
    assert magic == 0x46546C67 and version == 2 and length == len(raw)
    size, kind = struct.unpack_from('<II', raw, 12)
    assert kind == 0x4E4F534A
    gltf = json.loads(raw[20:20 + size])
    offset = 20 + size
    binary_size, binary_kind = struct.unpack_from('<II', raw, offset)
    assert binary_kind == 0x004E4942
    binary = raw[offset + 8:offset + 8 + binary_size]

    def accessor(index):
        acc = gltf['accessors'][index]
        view = gltf['bufferViews'][acc['bufferView']]
        widths = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
        types = {5121: np.uint8, 5123: np.dtype('<u2'), 5125: np.dtype('<u4'), 5126: np.dtype('<f4')}
        dtype = types[acc['componentType']]
        width = widths[acc['type']]
        begin = view.get('byteOffset', 0) + acc.get('byteOffset', 0)
        stride = view.get('byteStride', np.dtype(dtype).itemsize * width)
        return np.ndarray((acc['count'], width), dtype=dtype, buffer=binary, offset=begin,
                          strides=(stride, np.dtype(dtype).itemsize)).copy()

    assert len(gltf['meshes']) == len(gltf['skins']) == 1
    assert len(gltf['materials']) == 16
    joints = gltf['skins'][0]['joints']
    names = [gltf['nodes'][index]['name'] for index in joints]
    assert len(joints) == 39
    assert not any(n.startswith(('IK.', 'Target.', 'Pole.')) for n in names)
    assert not gltf.get('cameras')
    assert not any('KHR_lights_punctual' in node.get('extensions', {}) for node in gltf['nodes'])
    triangles = vertices = 0
    maximum_weight_error = 0.
    for primitive in gltf['meshes'][0]['primitives']:
        attrs = primitive['attributes']
        assert {'POSITION', 'NORMAL', 'TEXCOORD_0', 'JOINTS_0', 'WEIGHTS_0'} <= set(attrs)
        pos = accessor(attrs['POSITION'])
        normal = accessor(attrs['NORMAL'])
        weights = accessor(attrs['WEIGHTS_0'])
        joint = accessor(attrs['JOINTS_0'])
        assert np.isfinite(pos).all() and np.isfinite(normal).all() and np.isfinite(weights).all()
        assert weights.min() >= 0 and weights.max() <= 1
        assert joint.min() >= 0 and joint.max() < len(joints)
        maximum_weight_error = max(maximum_weight_error, float(np.max(np.abs(weights.sum(axis=1) - 1))))
        assert maximum_weight_error < 2e-6
        triangles += len(accessor(primitive['indices'])) // 3
        vertices += len(pos)
    assert triangles == json.loads((HERE/'meta.json').read_text(encoding='utf-8'))['export']['triangles']
    clips = {action['name']: action for action in gltf['animations']}
    assert set(clips) == {'Idle', 'Fly', 'Attack'}
    durations = {}
    for name, action in clips.items():
        durations[name] = max(float(accessor(sampler['input'])[-1, 0]) for sampler in action['samplers'])
        assert abs(durations[name] - {'Idle': 4., 'Fly': 2.5, 'Attack': 3.}[name]) < 1e-6
        for sampler in action['samplers']:
            assert np.isfinite(accessor(sampler['output'])).all()
    return {'bytes': len(raw), 'triangles': triangles, 'vertices_with_uv_and_normal_splits': vertices,
            'joints': len(joints), 'materials': len(gltf['materials']), 'actions_s': durations,
            'maximum_weight_error': maximum_weight_error}


def points(objects):
    """读取当前动作求值后的世界空间顶点，涵盖细分、蒙皮及根骨位移。"""
    deps = bpy.context.evaluated_depsgraph_get()
    result = []
    for obj in objects:
        ev = obj.evaluated_get(deps)
        mesh = ev.to_mesh()
        result.extend(obj.matrix_world @ v.co for v in mesh.vertices)
        ev.to_mesh_clear()
    return result


def main():
    report = read_glb()
    bpy.ops.wm.open_mainfile(filepath=str(HERE / 'rayquaza.blend'))
    source_scene = bpy.context.scene
    source_rig = bpy.data.objects['Rayquaza.Rig']
    source_objects = list(bpy.data.collections['模型 · Creature'].all_objects)
    source_objects = [o for o in source_objects if o.type == 'MESH']
    assert len(source_objects) == 134
    assert len(source_rig.data.bones) == 49
    source_actions = {a.name: a for a in bpy.data.actions}
    assert set(source_actions) == {'Idle', 'Fly', 'Attack'}
    assert source_rig['ik_fk'] == 0
    closure = 0.
    for name, frames in [('Idle', 96), ('Fly', 60), ('Attack', 72)]:
        source_rig.animation_data.action = source_actions[name]
        source_rig.animation_data.action_slot = source_actions[name].slots[0]
        source_scene.frame_set(1)
        first = {b.name: b.matrix.copy() for b in source_rig.pose.bones if b.bone.use_deform}
        source_scene.frame_set(frames + 1)
        closure = max(closure, max(abs(b.matrix[i][j] - first[b.name][i][j])
                    for b in source_rig.pose.bones if b.bone.use_deform for i in range(4) for j in range(4)))
    assert closure < 3e-6
    source_rig.animation_data.action = None
    source_scene.frame_set(1)

    imported_scene = bpy.data.scenes.new('GLB 回读验收')
    bpy.context.window.scene = imported_scene
    existing = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=str(HERE / 'rayquaza.glb'))
    imported_rig = next(o for o in imported_scene.objects if o.type == 'ARMATURE')
    # 只选绑定到导入骨架的模型网格，排除导入器生成的骨骼显示辅助网格。
    imported_objects = [o for o in imported_scene.objects if o.type == 'MESH'
                        and any(m.type == 'ARMATURE' and m.object == imported_rig for m in o.modifiers)]
    imported_actions = {a.name.split('.')[0]: a for a in set(bpy.data.actions) - existing}
    assert set(imported_actions) == set(source_actions)
    imported_rig.animation_data.use_nla=False
    expected = set(json.loads((HERE / 'meta.json').read_text(encoding='utf-8'))['source']['deform_bones'])
    actual = set(imported_rig.data.bones.keys())
    print('IMPORT_COUNTS', len(imported_objects), len(actual), sorted(actual - expected))
    assert len(imported_objects) == 1 and expected == actual
    errors = {}
    for name, frames in [('Idle', [1, 25, 49, 73, 97]), ('Fly', [1, 16, 31, 46, 61]), ('Attack', [1, 19, 37, 55, 73])]:
        maximum = 0.
        for frame in frames:
            bpy.context.window.scene = source_scene
            source_rig.animation_data.action = source_actions[name]
            source_rig.animation_data.action_slot = source_actions[name].slots[0]
            source_scene.frame_set(frame)
            a = points(source_objects)
            source_matrices={b.name:b.matrix@b.bone.matrix_local.inverted() for b in source_rig.pose.bones if b.bone.use_deform}
            tree = KDTree(len(a))
            for i, p in enumerate(a):tree.insert(p, i)
            tree.balance()
            bpy.context.window.scene = imported_scene
            imported_rig.animation_data.action = imported_actions[name]
            imported_rig.animation_data.action_slot = imported_actions[name].slots[0]
            imported_scene.frame_set(frame)
            z = points(imported_objects)
            stride = max(1, len(z) // 4096)
            sampled=z[::stride]
            nearest=[tree.find(p) for p in sampled]
            value=max(p[2] for p in nearest)
            maximum=max(maximum,value)
            bone_error=max(max(abs((bone.matrix@bone.bone.matrix_local.inverted())[i][j]-source_matrices[bone.name][i][j]) for i in range(4) for j in range(4)) for bone in imported_rig.pose.bones)
            print('ROUND_TRIP',name,frame,value,'BONES',bone_error)
            if value>.0002:
                at=max(range(len(nearest)),key=lambda i:nearest[i][2])
                print('DIFFERENCE',tuple(sampled[at]),tuple(nearest[at][0]),'RIG',imported_rig.matrix_world)
            assert all(math.isfinite(v) for p in z for v in p)
        errors[name] = maximum
        assert maximum < .0002, (name, maximum)
    report['source_round_trip_max_vertex_error_m'] = errors
    report['cycle_closure_matrix_error'] = closure
    report['source_parts'] = len(source_objects)
    report['source_bones'] = 49
    (HERE / 'validation.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('RAYQUAZA_VERIFIED', json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':main()

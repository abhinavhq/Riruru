"""Fit selected donor primitives to the existing humanoid bind pose."""
import numpy as np
from build_composite_riruru import world

def graft(lib, donor, mesh_index, materials, name):
    source_node = next(i for i,n in enumerate(donor.doc['nodes']) if n.get('mesh')==mesh_index)
    skin = donor.doc['skins'][donor.doc['nodes'][source_node]['skin']]
    extensions=donor.doc['extensions']
    if 'VRM' in extensions:
        source_humans = {b['node']:b['bone'] for b in extensions['VRM']['humanoid']['humanBones']}
    else:
        source_humans = {value['node']:key for key,value in extensions['VRMC_vrm']['humanoid']['humanBones'].items()}
    target_humans = {b['bone']:b['node'] for b in lib.doc['extensions']['VRM']['humanoid']['humanBones']}
    joints = list(dict.fromkeys(target_humans.values()))
    extra_nodes = {}
    mapped = []
    transforms = []
    for joint in skin['joints']:
        ancestor=joint
        while ancestor not in source_humans and ancestor in donor.parents:
            ancestor=donor.parents[ancestor]
        bone=source_humans.get(ancestor,'hips')
        target=target_humans.get(bone,target_humans['hips'])
        if joint != ancestor:
            relative = np.linalg.inv(world(donor,ancestor)) @ world(donor,joint)
            node = {'name':name + ' ' + donor.doc['nodes'][joint].get('name',str(joint)), 'matrix':relative.T.reshape(-1).tolist()}
            extra = lib.append('nodes',node)
            lib.doc['nodes'][target].setdefault('children',[]).append(extra)
            lib.parents[extra] = target
            extra_nodes[joint] = extra
            joints.append(extra)
            mapped.append(len(joints)-1)
        else:
            mapped.append(joints.index(target))
        transforms.append(world(lib,target) @ np.linalg.inv(world(donor,ancestor)) @ world(donor,source_node))
    for source, target in extra_nodes.items():
        parent = donor.parents.get(source)
        if parent not in extra_nodes: continue
        old_parent = lib.parents[target]
        lib.doc['nodes'][old_parent]['children'].remove(target)
        new_parent = extra_nodes[parent]
        lib.doc['nodes'][new_parent].setdefault('children',[]).append(target)
        lib.parents[target] = new_parent
        relative = np.linalg.inv(world(donor,parent)) @ world(donor,source)
        lib.doc['nodes'][target]['matrix'] = relative.T.reshape(-1).tolist()
    secondary = lib.doc['extensions']['VRM'].setdefault('secondaryAnimation',{})
    colliders = secondary.setdefault('colliderGroups',[])
    collision_indices=[]
    for key, radius in [('leftHand',.045),('rightHand',.045),('leftLowerArm',.055),('rightLowerArm',.055),('leftUpperLeg',.085),('rightUpperLeg',.085)]:
        node=target_humans.get(key)
        if node is None: continue
        collision_indices.append(len(colliders))
        colliders.append({'node':node,'colliders':[{'offset':{'x':0,'y':0,'z':0},'radius':radius}]})
    for source,target in extra_nodes.items():
        label=donor.doc['nodes'][source].get('name','')
        if 'Skirt' in label and label.endswith('0'):
            secondary.setdefault('boneGroups',[]).append({
                'comment':'Riruru skirt '+label,'bones':[target],'colliderGroups':collision_indices,
                'stiffiness':.75,'gravityPower':.12,'gravityDir':{'x':0,'y':-1,'z':0},
                'dragForce':.55,'hitRadius':.008})
    primitives=[]
    for original in donor.doc['meshes'][mesh_index]['primitives']:
        if original['material'] not in materials:continue
        primitive=lib.primitive(donor,original)
        attrs=original['attributes']
        points=donor.array(attrs['POSITION'])
        weights=donor.array(attrs['WEIGHTS_0'])
        joint_ids=donor.array(attrs['JOINTS_0']).astype(int)
        positions=np.zeros_like(points)
        for lane in range(4):
            matrices=np.array(transforms)[joint_ids[:,lane]]
            transformed=np.einsum('nij,nj->ni',matrices,np.column_stack([points,np.ones(len(points))]))[:,:3]
            positions+=transformed*weights[:,lane,None]
        normals = donor.array(attrs['NORMAL'])
        fitted_normals = np.zeros_like(normals)
        for lane in range(4):
            matrices = np.array(transforms)[joint_ids[:,lane], :3, :3]
            rotated = np.einsum('nij,nj->ni', np.linalg.inv(matrices).transpose(0,2,1), normals)
            fitted_normals += rotated * weights[:,lane,None]
        fitted_normals /= np.maximum(np.linalg.norm(fitted_normals,axis=1,keepdims=True),1e-8)
        primitive['attributes']['NORMAL'] = lib.acc(fitted_normals, 'VEC3')
        primitive['attributes'].pop('TANGENT', None)
        primitive['attributes']['POSITION']=lib.acc(positions,'VEC3')
        primitive['attributes']['JOINTS_0']=lib.acc(np.array(mapped)[joint_ids],'VEC4',5123)
        # Keep only vertices referenced by this garment's triangles.
        indices = donor.array(original['indices']).reshape(-1).astype(int)
        used, remapped = np.unique(indices, return_inverse=True)
        for key, accessor in list(primitive['attributes'].items()):
            values = lib.array(accessor)[used]
            component = lib.doc['accessors'][accessor]['componentType']
            shape = lib.doc['accessors'][accessor]['type']
            primitive['attributes'][key] = lib.acc(values, shape, component)
        primitive['indices'] = lib.acc(remapped.reshape(-1,1),'SCALAR',5125,indices=True)
        primitive.pop('targets',None)
        primitives.append(primitive)
    inverse=np.array([np.linalg.inv(world(lib,j)).T.reshape(-1) for j in joints],dtype=np.float32)
    # Library's accessor helper omits MAT4, so write this standard accessor directly.
    index=lib.append('accessors',{'bufferView':lib.block(inverse.tobytes()),'componentType':5126,'count':len(joints),'type':'MAT4'})
    skin_index=lib.append('skins',{'joints':joints,'inverseBindMatrices':index})
    return lib.node(name,primitives,skin=skin_index)

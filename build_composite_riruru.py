"""Build a local Riruru composite on the Raiden formal rig."""
from copy import deepcopy
from pathlib import Path
import json, struct
import numpy as np
from build_studio_assets import Document, Library

SOURCE = Path('D:/vrm models')
OUT = Path('client/models/riruru-composite.vrm')

def world(doc, index):
    node = doc.doc['nodes'][index]
    if 'matrix' in node:
        matrix = np.array(node['matrix']).reshape(4,4).T
    else:
        x,y,z,w = node.get('rotation',[0,0,0,1])
        matrix = np.eye(4)
        matrix[:3,:3] = [[1-2*y*y-2*z*z,2*x*y-2*z*w,2*x*z+2*y*w],
                          [2*x*y+2*z*w,1-2*x*x-2*z*z,2*y*z-2*x*w],
                          [2*x*z-2*y*w,2*y*z+2*x*w,1-2*x*x-2*y*y]]
        matrix[:3,:3] *= node.get('scale',[1,1,1])
        matrix[:3,3] = node.get('translation',[0,0,0])
    return world(doc,doc.parents[index]) @ matrix if index in doc.parents else matrix

def build():
    lib = Library.__new__(Library)
    Document.__init__(lib,SOURCE/'4235247881317041326.vrm')
    lib.cache = {}
    lib.roots = lib.doc['scenes'][lib.doc.get('scene',0)]['nodes']
    base_vrm = lib.doc['extensions']['VRM']
    head = next(b['node'] for b in base_vrm['humanoid']['humanBones'] if b['bone']=='head')
    # Fit rigid donor pieces in the destination head's local coordinates.
    donor = Document(SOURCE/'2737602094802691905.vrm')
    donor_head = next(b['node'] for b in donor.doc['extensions']['VRM']['humanoid']['humanBones'] if b['bone']=='head')
    donor_mesh_node = next(i for i,n in enumerate(donor.doc['nodes']) if n.get('mesh')==1)
    transform = np.linalg.inv(world(donor,donor_head)) @ world(donor,donor_mesh_node)
    primitives=[]
    for original in donor.doc['meshes'][1]['primitives']:
        if original['material'] not in (16,17):
            continue
        pr = lib.primitive(donor,original)
        points=donor.array(original['attributes']['POSITION'])
        positions=(transform @ np.column_stack([points,np.ones(len(points))]).T).T[:,:3]
        pr['attributes']['POSITION']=lib.acc(positions,'VEC3')
        normals=donor.array(original['attributes']['NORMAL']) @ np.linalg.inv(transform[:3,:3])
        normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-8)
        pr['attributes']['NORMAL']=lib.acc(normals,'VEC3')
        for key in ('JOINTS_0','WEIGHTS_0'):pr['attributes'].pop(key,None)
        pr.pop('targets',None)
        primitives.append(pr)
    lib.node('Riruru fitted glasses',primitives,parent=head)
    from composite_graft import graft
    # Preserve the original fitted formal outfit as an independently selectable wardrobe.
    original_body = next(n for n in lib.doc['nodes'] if n.get('mesh') == 0)
    formal_primitives = [deepcopy(p) for p in lib.doc['meshes'][0]['primitives'] if p['material'] in (0,1,2,3,4,5,6,7,11)]
    formal_node = lib.node('Riruru formal wardrobe',formal_primitives,skin=original_body.get('skin'),matrix=original_body.get('matrix'))
    lib.doc['nodes'][formal_node]['extras']={'orchidWardrobe':'formal'}
    # Replace formal footwear with the 2B donor's tall boots.
    lib.doc['meshes'][0]['primitives'] = [p for p in lib.doc['meshes'][0]['primitives'] if p['material'] not in (0,1,2,3,4,5,6,7,11)]
    graft(lib, Document(SOURCE/'8888430780845949651.vrm'), 1, {9,10,11}, 'Riruru gothic outfit and boots')
    for node in lib.doc['nodes']:
        if node.get('name') == 'Riruru gothic outfit and boots':
            node['extras']={'orchidWardrobe':'orchid'}
    bob_node = graft(lib, Document(SOURCE/'8888430780845949651.vrm'), 2, {13}, 'Riruru silver bob')
    lib.doc['nodes'][bob_node]['extras']={'orchidHair':'bob'}
    sneakers = graft(lib, Document('riruru-original-wine.vrm'), 0, {2}, 'Riruru canvas sneakers')
    lib.doc['nodes'][sneakers]['extras']={'orchidFootwear':'sneakers'}
    # Retain the Raiden formal rose and add the orchid hair ornament.
    graft(lib, Document(SOURCE/'1347496417698417678.vrm'), 0, {16}, 'Riruru orchid ornament')
    # Use the sixth reference's face width-to-height ratio for a subtle jaw refinement.
    reference = Document(SOURCE/'7676592839582261599.vrm')
    ref_primitive = reference.doc['meshes'][0]['primitives'][0]
    ref_points = reference.array(ref_primitive['attributes']['POSITION'])
    used = np.unique(reference.array(ref_primitive['indices']))
    size = np.ptp(ref_points[used],axis=0)
    ratio = float(np.clip((size[0]/size[1])/.86,.97,1.03))
    face = lib.doc['meshes'][1]
    seen = {}
    for primitive in face['primitives']:
        original = primitive['attributes']['POSITION']
        if original not in seen:
            points=lib.array(original)
            influence=np.clip((1.58-points[:,1])/.12,0,1)
            points[:,0]*=1+(ratio-1)*influence
            seen[original]=lib.acc(points,'VEC3')
        primitive['attributes']['POSITION']=seen[original]
    # Purple-eye color direction follows the second reference while retaining original facial UVs.
    iris = lib.doc['materials'][24]
    iris.setdefault('pbrMetallicRoughness',{})['baseColorFactor']=[.95,.83,1,1]
    base_vrm['materialProperties'][24].setdefault('vectorProperties',{})['_Color']=[.95,.83,1,1]
    jewelry=Document('riruru-wine-companion.vrm')
    source_bones=jewelry.doc['extensions']['VRMC_vrm']['humanoid']['humanBones']
    target_bones={b['bone']:b['node'] for b in base_vrm['humanoid']['humanBones']}
    for source_index,bone_name,asset_id in [(194,'upperChest','locket'),(195,'head','earrings'),(187,'leftIndexProximal','rings')]:
        source_bone=source_bones[bone_name]['node']
        target_bone=target_bones.get(bone_name,target_bones['chest'])
        source_node=jewelry.doc['nodes'][source_index]
        transform=np.linalg.inv(world(jewelry,source_bone)) @ world(jewelry,source_index)
        parts=[]
        for original in jewelry.doc['meshes'][source_node['mesh']]['primitives']:
            part=lib.primitive(jewelry,original)
            points=jewelry.array(original['attributes']['POSITION'])
            positions=(transform @ np.column_stack([points,np.ones(len(points))]).T).T[:,:3]
            part['attributes']['POSITION']=lib.acc(positions,'VEC3')
            normals=jewelry.array(original['attributes']['NORMAL']) @ np.linalg.inv(transform[:3,:3])
            normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-8)
            part['attributes']['NORMAL']=lib.acc(normals,'VEC3')
            for key in ['JOINTS_0','WEIGHTS_0']:part['attributes'].pop(key,None)
            parts.append(part)
        attachment=lib.node('Riruru '+asset_id,parts,parent=target_bone)
        lib.doc['nodes'][attachment]['extras']={'orchidAccessory':asset_id}
    # Split the shared iris primitive while preserving vertex order and facial targets.
    eye_mesh = lib.doc['meshes'][2]
    split = []
    for primitive in eye_mesh['primitives']:
        points=lib.array(primitive['attributes']['POSITION'])
        triangles=lib.array(primitive['indices']).reshape(-1,3)
        for side,positive in [('Left',True),('Right',False)]:
            mask = points[triangles,0].mean(axis=1) > 0
            chosen=triangles[mask if positive else ~mask]
            if not len(chosen): continue
            part=deepcopy(primitive)
            part['indices']=lib.acc(chosen.reshape(-1,1),'SCALAR',5125,indices=True)
            material=deepcopy(lib.doc['materials'][primitive['material']])
            material['name']='Riruru '+side+' Iris'
            part['material']=lib.append('materials',material)
            properties=base_vrm['materialProperties']
            while len(properties)<=part['material']:
                properties.append({'name':'PBR material','shader':'VRM_USE_GLTFSHADER','renderQueue':-1,'floatProperties':{},'vectorProperties':{},'textureProperties':{},'keywordMap':{},'tagMap':{}})
            properties[part['material']]=deepcopy(properties[24])
            properties[part['material']]['name']=material['name']
            split.append(part)
    eye_mesh['primitives']=split
    # Give the torso fabric a small clearance from the underlying skin.
    for node in lib.doc['nodes']:
        if node.get('name') != 'Riruru gothic outfit and boots': continue
        for primitive in lib.doc['meshes'][node['mesh']]['primitives']:
            material = lib.doc['materials'][primitive['material']].get('name','')
            if 'Tops' not in material: continue
            points = lib.array(primitive['attributes']['POSITION'])
            mask = (points[:,1] > .9) & (points[:,1] < 1.5)
            points[mask,0] *= 1.012
            points[mask,2] *= 1.025
            primitive['attributes']['POSITION']=lib.acc(points,'VEC3')
    # An opaque fitted underlayer closes the original costume's bodice and waist cutouts.
    for node in list(lib.doc['nodes']):
        if node.get('name') != 'Riruru gothic outfit and boots': continue
        for primitive in lib.doc['meshes'][node['mesh']]['primitives']:
            label = lib.doc['materials'][primitive['material']].get('name','')
            if 'Body_00_SKIN' not in label: continue
            points = lib.array(primitive['attributes']['POSITION'])
            triangles = lib.array(primitive['indices']).reshape(-1,3)
            selected = np.all((points[triangles,1] > .98) & (points[triangles,1] < 1.43)
                              & (np.abs(points[triangles,0]) < .24),axis=1)
            triangles = triangles[selected]
            if not len(triangles): continue
            shell = deepcopy(primitive)
            fitted = points.copy()
            fitted[:,0] *= 1.008
            fitted[:,2] *= 1.012
            shell['attributes']['POSITION'] = lib.acc(fitted,'VEC3')
            shell['indices'] = lib.acc(triangles.reshape(-1,1),'SCALAR',5125,indices=True)
            shell['material'] = lib.append('materials',{'name':'Riruru opaque bodice lining',
                'pbrMetallicRoughness':{'baseColorFactor':[.018,.012,.022,1],'roughnessFactor':.86,'metallicFactor':0},
                'alphaMode':'OPAQUE','doubleSided':False})
            lining = lib.node('Riruru bodice lining',[shell],skin=node['skin'])
            lib.doc['nodes'][lining]['extras']={'orchidWardrobe':'orchid'}
    # Keep original metadata and explicit source credits in the local derivative.
    base_vrm['meta']['title']='Riruru — Crimson Orchid'
    lib.doc.setdefault('asset',{}).setdefault('extras',{})['riruruComposite']={
      'base':'4235247881317041326.vrm',
      'glasses':'2737602094802691905.vrm',
      'authors':['taramiko','Mitsu','HoYoverse','Myxaq','Worldian','reiikuma','meovden'],
      'faceProportionReference':'7676592839582261599.vrm',
      'eyeColorReference':'4005814330648981107.vrm',
      'outfit':'8888430780845949651.vrm',
      'ornament':'1347496417698417678.vrm',
      'localDerivative':True}
    # Hair materials on this base occupy 8 and 9.
    for index in (8,9):
        mat=lib.doc['materials'][index]
        mat.setdefault('pbrMetallicRoughness',{})['baseColorFactor']=[1,.30,.48,1]
        props=base_vrm.get('materialProperties',[])
        if index<len(props):
            props[index].setdefault('vectorProperties',{})['_Color']=[1,.30,.48,1]
            props[index]['vectorProperties']['_ShadeColor']=[.45,.07,.15,1]
    raw=json.dumps(lib.doc,separators=(',',':'),ensure_ascii=False).encode()
    lib.doc['buffers'][0]['byteLength']=len(lib.bin)
    raw=json.dumps(lib.doc,separators=(',',':'),ensure_ascii=False).encode();raw+=b' '*(-len(raw)%4)
    binary=bytes(lib.bin);binary+=b'\0'*(-len(binary)%4)
    OUT.write_bytes(struct.pack('<III',0x46546c67,2,28+len(raw)+len(binary))+struct.pack('<II',len(raw),0x4e4f534a)+raw+struct.pack('<II',len(binary),0x004e4942)+binary)
    print(OUT,OUT.stat().st_size)

if __name__=='__main__':build()

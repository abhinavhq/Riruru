"""Assemble Riruru's native VRM 1.0 fitting library from her existing VRMs.

All positions use the source VRM's metre-scale T-pose. Garment patterns and
headwear are authored against that T-pose; the human and spring rigs are shared.
Run with the project's Python environment; Blender is optional for further edits.
"""
from collections import defaultdict
from copy import deepcopy
import io
import json
from pathlib import Path
import struct

import av
import numpy as np
from studio_face import premium_face


ROOT = Path(__file__).resolve().parent
MODELS = ROOT / "client" / "models"
ASSETS = ROOT / "client" / "studio" / "assets"
DTYPES = {5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
WIDTH = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


class Document:
    def __init__(self, filename):
        raw = (MODELS / filename).read_bytes()
        length = struct.unpack_from('<I', raw, 12)[0]
        self.doc = json.loads(raw[20:20 + length])
        self.bin = bytearray(raw[28 + length:])
        self.parents = {c: i for i, n in enumerate(self.doc['nodes']) for c in n.get('children', [])}

    def view(self, i):
        v = self.doc['bufferViews'][i]
        start = v.get('byteOffset', 0)
        return bytes(self.bin[start:start + v['byteLength']])

    def array(self, i):
        a = self.doc['accessors'][i]
        v = self.doc['bufferViews'][a['bufferView']]
        width = WIDTH[a['type']]
        dtype = np.dtype(DTYPES[a['componentType']])
        return np.ndarray((a['count'], width), dtype=dtype, buffer=self.bin,
                          offset=v.get('byteOffset', 0) + a.get('byteOffset', 0),
                          strides=(v.get('byteStride', width*dtype.itemsize), dtype.itemsize)).copy()


class Library(Document):
    def __init__(self):
        super().__init__('riruru-silver-ginkgo.vrm')
        self.base = Document('riruru-original-wine.vrm')
        self.wine = Document('riruru-wine-companion.vrm')
        self.noir = Document('riruru-nocturne.vrm')
        self.vrm = self.doc['extensions']['VRMC_vrm']
        self.bones = {k: n['node'] for k, n in self.vrm['humanoid']['humanBones'].items()}
        self.cache = {}
        self.roots = self.doc['scenes'][0]['nodes']
        self.roots[:] = [i for i in self.roots if i < 171]
        for n in self.doc['nodes'][:171]:
            if 'children' in n:
                n['children'] = [i for i in n['children'] if i < 171]
        self.doc['nodes'] = self.doc['nodes'][:171]
        self.doc['meshes'] = self.doc['meshes'][:3]

    def append(self, kind, obj):
        items = self.doc.setdefault(kind, [])
        items.append(obj)
        return len(items)-1

    def block(self, data, config=None):
        self.bin.extend(bytes(-len(self.bin) % 4))
        cfg = dict(config or {}, buffer=0, byteOffset=len(self.bin), byteLength=len(data))
        self.bin.extend(data)
        return self.append('bufferViews', cfg)

    def acc(self, values, shape, component=5126, indices=False):
        a = np.ascontiguousarray(values, dtype=DTYPES[component]).reshape(-1, WIDTH[shape])
        assert len(a) and np.isfinite(a).all()
        return self.append('accessors', dict(type=shape, count=len(a), componentType=component,
                           bufferView=self.block(a.tobytes(), {'target':34963 if indices else 34962}),
                           min=a.min(0).tolist(), max=a.max(0).tolist()))

    def resource(self, source, kind, i):
        key = (source, kind, i)
        if key in self.cache:
            return self.cache[key]
        item = deepcopy(source.doc[kind][i])
        if kind == 'bufferViews':
            index = self.block(source.view(i), item)
        else:
            if kind == 'accessors':
                if 'bufferView' in item:
                    item['bufferView'] = self.resource(source, 'bufferViews', item['bufferView'])
                for s in item.get('sparse', {}).values():
                    if isinstance(s, dict):
                        s['bufferView'] = self.resource(source, 'bufferViews', s['bufferView'])
            elif kind == 'images':
                item['bufferView'] = self.resource(source, 'bufferViews', item['bufferView'])
            elif kind == 'textures':
                item['source'] = self.resource(source, 'images', item['source'])
                if 'sampler' in item:
                    item['sampler'] = self.resource(source, 'samplers', item['sampler'])
            elif kind == 'materials':
                def textures(obj):
                    for k, v in obj.items():
                        if isinstance(v, dict):
                            if k.endswith('Texture') and 'index' in v:
                                v['index'] = self.resource(source, 'textures', v['index'])
                            else:
                                textures(v)
                textures(item)
            index = self.append(kind, item)
        self.cache[key] = index
        return index

    def primitive(self, source, primitive, material=None):
        pr = deepcopy(primitive)
        for attrs in [pr['attributes'], *pr.get('targets', [])]:
            for key in attrs:
                attrs[key] = self.resource(source, 'accessors', attrs[key])
        pr['indices'] = self.resource(source, 'accessors', pr['indices'])
        pr['material'] = material if material is not None else self.resource(source, 'materials', pr['material'])
        return pr

    def node(self, name, primitives, slot=None, option=None, skin=None, parent=None, matrix=None, hide=None, mesh_info=None):
        mesh = dict(mesh_info or {}, name=name, primitives=primitives)
        node = dict(name=name, mesh=self.append('meshes', mesh))
        if slot:
            node['extras'] = {'studio': {'slot':slot, 'option':option}}
        if hide:
            node.setdefault('extras', {})['studioHideWhen'] = hide
        if skin is not None:
            node['skin'] = skin
        if matrix is not None:
            node['matrix'] = matrix
        idx = self.append('nodes', node)
        if parent is None or parent == -1:
            self.roots.append(idx)
        else:
            self.doc['nodes'][parent].setdefault('children', []).append(idx)
        return idx

    def donor_node(self, source, i, slot, option, overrides=None, rename=None):
        n = source.doc['nodes'][i]
        parent = source.parents.get(i, n.get('extras', {}).get('wardrobeParent'))
        assert parent is None or parent < 171
        mesh = source.doc['meshes'][n['mesh']]
        prims = [self.primitive(source, pr, (overrides or {}).get(pr['material'])) for pr in mesh['primitives']]
        info = {k: mesh[k] for k in ('weights', 'extras') if k in mesh}
        return self.node(rename or n['name'], prims, slot, option, n.get('skin'), parent, n.get('matrix'), mesh_info=info)

    def mat(self, name, color, roughness, metallic=0, glow=None):
        mat = dict(name=name, doubleSided=True, pbrMetallicRoughness={
            'baseColorFactor':[*color, 1], 'metallicFactor':metallic, 'roughnessFactor':roughness})
        if glow is not None:
            mat['emissiveFactor'] = glow
        return self.append('materials', mat)

    def grid(self, rows, material, bone, skin_id=0):
        verts = np.asarray(rows, dtype=float)
        nr, nc, _ = verts.shape
        k = np.arange((nr-1)*nc).reshape(nr-1,nc)[:, :-1].ravel()
        faces = np.stack([k,k+nc,k+1,k+1,k+nc,k+nc+1],axis=1).reshape(-1,3)
        points = verts.reshape(-1,3)
        valid = np.linalg.norm(np.cross(points[faces[:,1]]-points[faces[:,0]],points[faces[:,2]]-points[faces[:,0]]),axis=1)>1e-11
        faces = faces[valid]
        norms = normals(points, faces)
        joint = self.doc['skins'][skin_id]['joints'].index(self.bones[bone])
        uv = np.stack(np.meshgrid(np.linspace(0,1,nc),np.linspace(0,1,nr)),axis=-1).reshape(-1,2)
        attrs = dict(POSITION=self.acc(points,'VEC3'),NORMAL=self.acc(norms,'VEC3'),TEXCOORD_0=self.acc(uv,'VEC2'),
                     JOINTS_0=self.acc(np.tile([joint,0,0,0],(len(points),1)), 'VEC4', 5123),
                     WEIGHTS_0=self.acc(np.tile([1,0,0,0],(len(points),1)), 'VEC4'))
        return dict(attributes=attrs, indices=self.acc(faces,'SCALAR',5123,True), material=material)

    def texture(self, name, pixels):
        codec = av.CodecContext.create('png', 'w')
        codec.height, codec.width = pixels.shape[:2]
        codec.pix_fmt = 'rgba'
        frame = av.VideoFrame.from_ndarray(np.ascontiguousarray(pixels),format='rgba')
        data = b''.join(bytes(p) for p in codec.encode(frame)+codec.encode(None))
        idx = self.append('images',dict(name=name,mimeType='image/png',bufferView=self.block(data)))
        return self.append('textures',dict(source=idx))

    def pixels(self, material):
        ti = self.doc['materials'][material]['pbrMetallicRoughness']['baseColorTexture']['index']
        im = self.doc['images'][self.doc['textures'][ti]['source']]
        with av.open(io.BytesIO(self.view(im['bufferView']))) as reader:
            return next(reader.decode(video=0)).to_ndarray(format='rgba')

    def replace_texture(self, material, index):
        m = self.doc['materials'][material]
        m['pbrMetallicRoughness']['baseColorTexture'] = {'index':index}
        toon = m.get('extensions', {}).get('VRMC_materials_mtoon')
        if toon and 'shadeMultiplyTexture' in toon:
            toon['shadeMultiplyTexture'] = {'index': index}


def normals(points, faces):
    result = np.zeros_like(points)
    cross = np.cross(points[faces[:,1]]-points[faces[:,0]],points[faces[:,2]]-points[faces[:,0]])
    for i in range(3):
        np.add.at(result,faces[:,i],cross)
    n = np.linalg.norm(result,axis=1)
    result[n<1e-9] = [0,1,0]
    return result / np.linalg.norm(result,axis=1)[:,None]


def tube(path, radius, segments=9):
    path = np.array(path, dtype=float)
    result, last = [], None
    for i, pt in enumerate(path):
        axis = path[min(i+1,len(path)-1)] - path[max(0,i-1)]
        axis /= max(np.linalg.norm(axis), 1e-9)
        a = np.eye(3)[np.argmin(abs(axis))] if last is None else last.copy()
        a -= axis*np.dot(axis,a)
        a /= max(np.linalg.norm(a),1e-9)
        last = a
        b = np.cross(axis,a)
        result.append([pt+radius*(a*np.cos(t)+b*np.sin(t)) for t in np.linspace(0,2*np.pi,segments)])
    return result


def catalog():
    def options(items):
        return [dict(id=k, label=v) for k,v in items]
    empty = [('none','None')]
    slots = dict(
        hair=[('bob','Silver bob'),('long-wine','Wine layers'),('shoulder','Shoulder-length lob'),
              ('straight','Long straight'),('wolf','Wolf cut'),('hime','Hime cut'),
              ('ponytail','High ponytail'),('messy','Tousled layers'),('sideswept','Side part')],
        bangs=empty+[('swept','Swept fringe'),('blunt','Straight blunt fringe'),('curtain','Curtain fringe')],
        top=empty+[('jersey','Fitted jersey'),('hoodie','Oversized hoodie'),('knit','Cable-knit sweater'),('layered','Layered overshirt')],
        jacket=empty+[('moto','Leather moto'),('denim','Indigo denim'),('cardigan','Open cardigan'),('tech','Circuit jacket')],
        bottom=empty+[('pleated','Knife-pleat skirt'),('cargo','Charcoal cargo pants'),('wide','Wide-leg denim'),('techwear','Techwear trousers')],
        dress=empty+[('ginkgo','Embroidered gothic dress'),('slip','Bias-cut satin dress')],
        footwear=[('thigh-boots','Thigh-high leather boots'),('platforms','Platform combat boots'),('sneakers','Low-top sneakers')],
        gloves=empty+[('satin','Black satin gloves')], stockings=empty+[('sheer','Sheer thigh-highs')],
        accessory=[('blindfold','Satin blindfold'),('headband','Black headband'),('brooch','Amethyst brooch'),
                   ('locket','Silver heart locket'),('necklace','Vintage necklace'),('rings','Gothic signet rings'),
                   ('choker','Velvet choker'),('earrings','Garnet earrings'),('cuffs','Silver ear cuffs'),
                   ('bracelets','Stacked bracelets'),('clips','Crossed hairpins'),('glasses','Oval glasses'),
                   ('chain','Waist chain'),('nails','Burgundy lacquer'),('liner','Winged eyeliner'),
                   ('freckles','Freckles'),('beauty-mark','Beauty mark')])
    def look(top='none',jacket='none',bottom='none',dress='none',footwear='platforms',
             gloves='none',stockings='none',accessory=()):
        return dict(top=top,jacket=jacket,bottom=bottom,dress=dress,footwear=footwear,
                    gloves=gloves,stockings=stockings,accessory=list(accessory))
    collections = {
        'gothic':look(dress='ginkgo',footwear='thigh-boots',gloves='satin',accessory=['blindfold','headband','brooch']),
        'alternative':look('jersey','moto','pleated',stockings='sheer',accessory=['locket','necklace','rings','earrings','choker','nails']),
        'streetwear':look('hoodie',bottom='wide',footwear='sneakers',accessory=['bracelets']),
        'casual':look('knit',bottom='pleated',footwear='sneakers',accessory=['necklace','clips']),
        'cyberpunk':look('jersey','tech','techwear',accessory=['cuffs','chain','rings']),
    }
    return {'slots':{k:options(v) for k,v in slots.items()},'collections':collections,
            'presets':{'gothic-automata':dict(collections['gothic'],hair='bob',bangs='swept'),
                       'crimson-noir':dict(collections['alternative'],hair='long-wine',bangs='blunt'),
                       'midnight-elegance':look(dress='slip',accessory=['necklace','rings','earrings']) | dict(hair='hime',bangs='blunt'),
                       'soft-cherry':dict(collections['casual'],hair='shoulder',bangs='curtain'),
                       'cyber-noir':dict(collections['cyberpunk'],hair='wolf',bangs='swept')}}


def build_body(lib):
    src = lib.base
    body = src.doc['meshes'][0]['primitives']
    skin = lib.primitive(src,body[0],0)
    q = lib.array(skin['attributes']['POSITION'])
    f = lib.array(skin['indices']).reshape(-1,3)
    c = q[f].mean(1)
    x,y = abs(c[:,0]), c[:,1]
    pants = ['techwear','cargo','wide']
    dresses = ['ginkgo','slip']
    tops = ['hoodie','knit','layered','jersey']
    hidden = [
        ('hands', x>.515, {'gloves':['satin']}),
        ('forearms', x>.332, {'top':['hoodie','knit','layered'],'jacket':['moto','denim','cardigan','tech']}),
        ('upper arms', (x>.128)&(y>1.19), {'dress':['ginkgo'],'top':['hoodie','knit','layered'],'jacket':['moto','denim','cardigan','tech']}),
        ('feet', y<.105, {'footwear':['thigh-boots','platforms','sneakers']}),
        ('ankles', y<.218, {'bottom':pants,'footwear':['thigh-boots','platforms']}),
        ('shins', y<.635, {'bottom':pants,'footwear':['thigh-boots']}),
        ('knees', y<.700, {'bottom':pants}),
        ('thighs', y<.913, {'dress':dresses,'bottom':pants+['pleated']}),
        ('hips', y<.975, {'dress':dresses,'bottom':pants+['pleated']}),
        ('torso', (y<1.308)&(x<.19), {'top':tops,'dress':dresses}),
    ]
    remain = np.ones(len(f),dtype=bool)
    for name, region, hide in hidden:
        mask = remain & region
        if mask.any():
            pr = dict(skin,indices=lib.acc(f[mask],'SCALAR',5123,True))
            lib.node('Skin · '+name,[pr],skin=0,hide=hide)
            remain &= ~mask
            if name == 'hands':
                # Same vertices and same weights prevent glove/hand interpenetration.
                lib.node('Tailored satin gloves',[dict(pr, material=21)],'gloves','satin',0)
    core = dict(skin,indices=lib.acc(f[remain],'SCALAR',5123,True))
    lib.doc['meshes'][0]['primitives'] = [core,lib.primitive(src,body[3],4)]

    # Preserve baseline coverage when a user removes a full-body garment.
    shorts = lib.primitive(src,body[1],1)
    lib.node('Foundation shorts',[shorts],skin=0,hide={'dress':dresses,'bottom':pants+['pleated']})
    base_top = lib.base.doc['meshes'][lib.base.doc['nodes'][171]['mesh']]['primitives'][0]
    jersey = lib.mat('Midnight fitted jersey',[.022,.017,.029],.87)
    pr = lib.primitive(src,base_top,jersey)
    lib.node('Foundation camisole',[pr],skin=0,hide={'dress':dresses,'top':tops})
    lib.node('Fitted black jersey',[pr],'top','jersey',0)
    stocking = lib.mat('Smoke voile',[.08,.060,.079],.67)
    mask = (y>.108)&(y<.723)
    expanded = dict(skin['attributes'])
    expanded['POSITION'] = lib.acc(q+lib.array(expanded['NORMAL'])*.0014,'VEC3')
    pr = dict(attributes=expanded,indices=lib.acc(f[mask],'SCALAR',5123,True),material=stocking)
    lib.node('Smoke thigh-high stockings',[pr],'stockings','sheer',0,
             hide={'bottom':pants,'footwear':['thigh-boots']})

    # Store iris color independently on each side while retaining all 57 face morphs.
    face = lib.doc['meshes'][1]['primitives']
    iris = next(p for p in face if p['material']==6)
    positions = lib.array(iris['attributes']['POSITION'])
    faces = lib.array(iris['indices']).reshape(-1,3)
    image = lib.pixels(6)
    rgb = image[:,:,:3].astype(float)
    lum = rgb@np.array([.30,.59,.11])
    # Retain fine pupil detail and glints when the studio changes hue.
    values = np.clip((lum/255)**.58*255,0,255).astype(np.uint8)
    image[:,:,:3] = values[:,:,None]
    lib.replace_texture(6,lib.texture('Neutral iris detail',image))
    lib.doc['materials'][6]['name'] = 'EyeIris_Left'
    right = deepcopy(lib.doc['materials'][6])
    right['name'] = 'EyeIris_Right'
    side = positions[faces,0].mean(1)>0
    new_iris = dict(iris,material=lib.append('materials',right),indices=lib.acc(faces[~side],'SCALAR',5123,True))
    iris['indices'] = lib.acc(faces[side],'SCALAR',5123,True)
    face.append(new_iris)
    # Use the higher-detail face painting from Riruru's existing companion edition.
    painted = lib.wine.doc['materials'][7]['pbrMetallicRoughness']['baseColorTexture']['index']
    lib.replace_texture(7,lib.resource(lib.wine,'textures',painted))


def hair_and_fringe(lib):
    src = lib.base
    source = src.doc['meshes'][2]['primitives'][0]
    pr = lib.primitive(src,source,12)
    q = lib.array(pr['attributes']['POSITION'])
    faces = lib.array(pr['indices']).reshape(-1,3)
    # Preserve authored strand islands. Detach the short front locks to make the
    # fringe independent from the outer cut and keep UV detail on all variants.
    parents = np.arange(len(q))
    def find(i):
        while i != parents[i]:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i
    for a,b,c in faces:
        root = find(a)
        parents[find(b)] = root
        parents[find(c)] = root
    groups = defaultdict(list)
    for i in range(len(q)):
        groups[find(i)].append(i)
    fringe = np.zeros(len(q),dtype=bool)
    for ids in groups.values():
        tips = q[ids]
        end = tips[np.argmin(tips[:,1])]
        if end[1]>1.389 and end[2]>.023 and tips[:,1].mean()<1.595:
            fringe[ids] = True
    visible_faces = faces[~fringe[faces[:,0]]]
    source_indices = lib.acc(visible_faces,'SCALAR',5123,True)
    hair_skin = lib.doc['skins'][2]['joints']
    head = hair_skin.index(lib.bones['head'])
    dt = lib.array(pr['attributes']['WEIGHTS_0'])
    joint_map = lib.array(pr['attributes']['JOINTS_0'])
    for entry in catalog()['slots']['hair']:
        name = entry['id']
        p = q.copy()
        x,y,z = q.T
        low = np.maximum(1.439-y,0)
        t = np.clip(low/.34,0,1)
        side_lock = np.clip((z+.09)/.18,0,1)
        if name=='bob':
            p[:,0] *= 1-.21*t
            p[:,2] *= 1-.25*t
            p[:,1] += low*.80
        elif name=='shoulder':
            p[:,1] += low*.52
            p[:,0] *= 1-.09*t
            p[:,2] += .010*t*np.cos(x*37)
        elif name=='straight':
            p[:,0] *= 1-.12*t
            p[:,2] -= .037*t*side_lock
            p[:,1] -= .055*t
        elif name=='wolf':
            p[:,1] += low*(.27+.40*side_lock)
            p[:,0] += .020*t*np.sin(x*76+z*73)*np.sign(x)
            p[:,2] += .021*t*np.cos(x*53-z*41)
        elif name=='hime':
            p[:,1] += low*(.035+.76*side_lock**2)
            p[:,0] *= 1-.10*t
        elif name=='ponytail':
            # Gather the existing sheets into a high nape tie, then fan the tail.
            a = np.clip((1.545-y)/.130,0,1)
            gather = a*(.77-.25*t)
            p[:,0] *= 1-gather
            p[:,2] = z*(1-gather)+(-.230+.030*t)*gather
            p[:,1] += .123*a
        elif name=='messy':
            p[:,1] += low*(.50+.11*np.sin(55*x-19*z))
            p[:,0] += .020*t*np.sin(y*22+z*50)
            p[:,2] += .024*t*np.cos(y*26+x*44)
        elif name=='sideswept':
            a = np.clip((1.60-y)/.21,0,1)
            p[:,0] += a*.018
            p[:,1] += low*(.42+.11*np.tanh(x*24))
            p[:,2] += t*.020*np.sin(x*27)
        attrs = dict(pr['attributes'],POSITION=lib.acc(p,'VEC3'))
        if name!='long-wine':
            # Follow a reduced portion of the original spring rotations for shorter
            # hair. Full-length styles retain Riruru's normal chain weighting.
            power = {'bob':.12,'shoulder':.45,'wolf':.52,'hime':.63,'ponytail':.55,
                     'messy':.36,'sideswept':.41,'straight':.93}[name]
            mixed = dt.copy()*power
            joints = joint_map.copy()
            ix = np.argmin(mixed,axis=1)
            rows = np.arange(len(mixed))
            mixed[rows,ix] += 1-power
            joints[rows,ix] = head
            attrs.update(WEIGHTS_0=lib.acc(mixed,'VEC4'),JOINTS_0=lib.acc(joints,'VEC4',5123))
        new_pr = dict(pr,attributes=attrs,indices=source_indices)
        if name=='bob':
            lib.doc['nodes'][2]['extras'] = {'studio':{'slot':'hair','option':'bob'}}
            lib.doc['meshes'][2]['primitives'] = [new_pr]
        else:
            lib.node(entry['label'],[new_pr],'hair',name,2)

    # Individually curved silk locks form a continuous three-dimensional fringe.
    # Sweep the tips across one eye in the gothic styling; no face edits are needed.
    for style in ('swept','blunt','curtain'):
        parts = []
        for j, lane in enumerate(np.linspace(-1,1,19)):
            rows = []
            for t in np.linspace(0,1,15):
                curve = t*t*(3-2*t)
                if style=='swept':
                    tip_x = lane*.079-.010
                    tip_y = 1.469-.052*(1-(lane+.40)**2/1.95)
                    mid_x = lane*.020-.026+.024*np.sin(t*np.pi)
                elif style=='curtain':
                    tip_x = np.sign(lane or .001)*(.032+.049*abs(lane))
                    tip_y = 1.467-.053*abs(lane)
                    mid_x = lane*.017+.002
                else:
                    tip_x = lane*.078
                    tip_y = 1.469+.005*lane**2+.0015*np.sin(j*2.3)
                    mid_x = lane*.019-.010
                center_x = (mid_x+lane*.030)*(1-curve)+tip_x*curve
                center_y = (1.582-.010*lane**2)*(1-t)+tip_y*t
                width = (.0048+.002*np.sin(t*np.pi))*(.42+.58*t) if style=='blunt' else (.008+.004*np.sin(t*np.pi))*(1-.75*t**5)
                row = []
                for u in np.linspace(-1,1,7):
                    fx = center_x+width*u
                    # Elliptical head section with a forehead-to-cheek depth taper.
                    top = np.sqrt(max(.02,1-((center_y-1.481)/.139)**2))
                    arch = np.sqrt(max(.015,1-(fx/max(.035,.113*top))**2))
                    depth = -.029 + .137*top*arch + .002*(1-u*u)+.0005*np.cos(j)
                    row.append([fx,center_y,depth])
                rows.append(row)
            parts.append(lib.grid(rows,12,'head'))
        lib.node(style.title()+' silk fringe',parts,'bangs',style,0)


def wardrobe(lib):
    silver = Document('riruru-silver-ginkgo.vrm')
    for i in range(179,185):
        if i in (181,183):
            slot,option = 'footwear','thigh-boots'
        elif i==184:
            slot,option = 'accessory','brooch'
        else:
            slot,option = 'dress','ginkgo'
        # The source and our base share these material and artwork indices.
        lib.donor_node(silver,i,slot,option,{m:m for m in range(17,24)})
    lo = lib.base.doc['meshes'][0]['primitives'][2]
    lib.node('Low-top canvas sneakers',[lib.primitive(lib.base,lo,2)],'footwear','sneakers',0)
    lib.node('Overknee boot toe boxes',[lib.primitive(lib.base,lo,20)],'footwear','thigh-boots',0)

    for i in range(172,179):
        lib.donor_node(lib.base,i,'jacket','moto',{13:13,14:14,16:16})
    export = [
        ('bottom','cargo',[179,180,181,182,183,184]),('accessory','chain',[185]),
        ('accessory','bracelets',[186,190]),('accessory','rings',[187,188,189,191,192,193]),
        ('accessory','locket',[194]),('accessory','earrings',[195]),('accessory','liner',[197]),
        ('top','knit',[201,205,209]),('top','hoodie',[202,206,210,216,217,218]),
        ('top','layered',[203,207,211]),('dress','slip',[204,215]),
        ('bottom','wide',[208,212,213]),('bottom','pleated',[214])
    ]
    for slot,option,indices in export:
        for i in indices:
            lib.donor_node(lib.wine,i,slot,option)
    for i,n in enumerate(lib.noir.doc['nodes']):
        name = n.get('name','')
        if name.endswith('platform combat boot'):
            lib.donor_node(lib.noir,i,'footwear','platforms',{13:13,19:16})
        elif name.endswith('lacquered nail'):
            lib.donor_node(lib.noir,i,'accessory','nails')
        elif name=='Velvet choker':
            lib.donor_node(lib.noir,i,'accessory','choker')

    denim = lib.resource(lib.wine,'materials',18)
    knit = lib.resource(lib.wine,'materials',17)
    weave = lib.mat('Carbon technical ripstop',[.030,.036,.045],.68)
    shell = lib.mat('Plated graphite panels',[.086,.099,.12],.37,.25)
    neon = lib.mat('Electroluminescent piping',[.30,.032,.092],.35,0,[.59,.012,.089])
    # Denim seams, knit hems and tech style use the same patterns as the moto fit.
    for option, mat,lapel in [('denim',denim,denim),('cardigan',knit,knit),('tech',weave,shell)]:
        for i in range(172,179):
            if option=='cardigan' and i in (175,178):
                continue
            lib.donor_node(lib.base,i,'jacket',option,{13:mat,14:lapel,16:neon if option=='tech' else 16},
                           rename=option.title()+' · '+lib.base.doc['nodes'][i]['name'])
    for i in range(179,185):
        lib.donor_node(lib.wine,i,'bottom','techwear',{25:weave,26:shell,16:16},
                       rename='Techwear · '+lib.wine.doc['nodes'][i]['name'])
    for sign, side in [(1,'left'),(-1,'right')]:
        for option, surface, radius, slot, path,bone in [
            ('tech',neon,.0018,'jacket',[(.071,1.267,.114),(.105,1.258,.110),(.131,1.237,.089)],'upperChest'),
            ('techwear',neon,.0017,'bottom',[(.148,.719,.051),(.158,.693,.051),(.155,.631,.054)],side+'UpperLeg'),
            ('denim',16,.0009,'jacket',[(.080,1.230,.132),(.106,1.210,.126),(.135,1.226,.105)],'upperChest'),
            ('cardigan',knit,.0031,'jacket',[(.068,.920,.104),(.069,1.045,.109),(.076,1.163,.136),(.077,1.241,.130)],'chest'),
        ]:
            strip = tube([[sign*x,y,z] for x,y,z in path],radius)
            lib.node(side+' '+option+' trim',[lib.grid(strip,surface,bone)],slot,option,0)

    # Scalloped lace cuffs and openwork stitching at the neckline and sleeve hems.
    lace = lib.mat('Midnight guipure lace',[.032,.025,.039],.89)
    for sign,side in [(1,'left'),(-1,'right')]:
        cuff = []
        for t in np.linspace(0,1,6):
            row = []
            for a in np.linspace(0,2*np.pi,145):
                peak = (.5+.5*np.cos(18*a))**.70
                end = .335+t*(.006+.013*peak)
                row.append([sign*end,1.274+(.038+.003*t)*np.sin(a),-.027+(.042+.003*t)*np.cos(a)])
            cuff.append(row)
        lib.node(side+' scalloped lace',[lib.grid(cuff,lace,side+'UpperArm')],'dress','ginkgo',0)
    # Original filigree laid directly over the fitted bodice.
    pearl = lib.mat('Silk-thread bodice filigree',[.122,.108,.137],.61)
    parts = []
    for sign in [-1,1]:
        for off in [0,.009,.016]:
            path = []
            for t in np.linspace(0,1,24):
                x = sign*(.004+.047*np.sin(np.pi*t)+off*np.sin(2*np.pi*t))
                y = 1.298-.081*t
                z = .087+(.125-.087)*t-.016*(abs(x)/.08)**2
                path.append([x,y,z])
            parts.append(lib.grid(tube(path,.00145),pearl,'upperChest'))
    lib.node('Embroidered teardrop yoke',parts,'dress','ginkgo',0)


def accessories(lib):
    steel = 16
    band = lib.mat('Pitched black satin',[.013,.012,.017],.40)
    stitched = lib.mat('Smoke stitch',[.055,.050,.060],.66)
    aged = lib.mat('Antique silver',[.45,.39,.38],.32,.72)
    bronze = lib.mat('Rose gold accents',[.50,.26,.20],.33,.63)
    ink = lib.mat('Natural beauty marks',[.28,.11,.08],.95)
    pr_face = next(p for p in lib.doc['meshes'][1]['primitives'] if p['material']==7)
    q = lib.array(pr_face['attributes']['POSITION'])
    f = lib.array(pr_face['indices']).reshape(-1,3)
    tris = q[f]
    A = tris[:,0]
    B = tris[:,1]-A
    C = tris[:,2]-A
    den = B[:,0]*C[:,1]-B[:,1]*C[:,0]
    den = np.where(abs(den)>1e-10,den,np.nan)

    def front(x,y):
        s = ((x-A[:,0])*C[:,1]-(y-A[:,1])*C[:,0])/den
        t = (B[:,0]*(y-A[:,1])-B[:,1]*(x-A[:,0]))/den
        z = (A[:,2]+s*B[:,2]+t*C[:,2])[(s>=0)&(t>=0)&(s+t<=1)]
        return z.max() if len(z) else -.012

    angles = np.linspace(-np.pi,np.pi,101)
    def blindfold_point(a,t):
        x = .100*np.sin(a)
        y = 1.448+.005*np.sin(a)**2+(.023+.0035*np.cos(a))*t
        z = -.027+.112*np.cos(a)
        if np.cos(a)>.32:
            z = max(z,front(x,y)+.005)
        swell = .0015*(1-t*t)
        return [x+swell*np.sin(a),y,z+swell*np.cos(a)]
    cloth = [[blindfold_point(a,t) for a in angles] for t in np.linspace(-1,1,11)]
    parts = [lib.grid(cloth,band,'head')]
    for t in (-.89,.89):
        path = [blindfold_point(a,t) for a in angles]
        parts.append(lib.grid(tube(path,.00062),stitched,'head'))
    lib.node('Tailored satin blindfold',parts,'accessory','blindfold',0)
    headband = []
    for z in np.linspace(-.047,-.030,5):
        headband.append([[.110*np.sin(a),1.510+.109*np.cos(a),z-.011*np.sin(a)**2]
                         for a in np.linspace(-1.78,1.78,65)])
    lib.node('Curved satin headband',[lib.grid(headband,band,'head')],'accessory','headband',0)
    parts, clips, cuffs = [], [], []
    for sign in (-1,1):
        rim = [[sign*.041+.035*np.cos(t),1.446+.019*np.sin(t),.079-.012*np.cos(t)*sign]
               for t in np.linspace(0,2*np.pi,43)]
        parts.append(lib.grid(tube(rim,.00145),aged,'head'))
        arm = [[sign*.076,1.447,.067],[sign*.098,1.454,.026],[sign*.101,1.449,-.033]]
        parts.append(lib.grid(tube(arm,.00145),aged,'head'))
        for hi in [0,.009]:
            cuff = [[sign*(.097+.005*np.cos(t)),1.435+hi+.006*np.sin(t),-.014+.004*np.cos(t)]
                    for t in np.linspace(-.42*np.pi,1.31*np.pi,28)]
            cuffs.append(lib.grid(tube(cuff,.0014),steel,'head'))
    bridge = [[x,1.447+.004*(1-(x/.007)**2),.084] for x in np.linspace(-.008,.008,9)]
    parts.append(lib.grid(tube(bridge,.0013),aged,'head'))
    lib.node('Oval silver spectacles',parts,'accessory','glasses',0)
    lib.node('Double ear cuffs',cuffs,'accessory','cuffs',0)
    for a,b in [([-.096,1.487,.038],[-.077,1.516,.067]),([-.097,1.505,.038],[-.077,1.485,.068])]:
        clips.append(lib.grid(tube(np.linspace(a,b,9),.0021),bronze,'head'))
    lib.node('Crossed rose-gold slides',clips,'accessory','clips',0)
    line = []
    for a in np.linspace(0,2*np.pi,99):
        c = np.cos(a)
        line.append([.064*np.sin(a),1.320-.063*max(0,c)**2,-.024+(.144 if c>0 else .055)*c])
    parts = [lib.grid(tube(line,.0022),aged,'upperChest')]
    gem = []
    for s,z in [(0,.122),(.95,.123),(1,.125),(.65,.129),(0,.131)]:
        gem.append([[.011*s*np.sin(t),1.252+.014*s*np.cos(t),z] for t in np.linspace(0,2*np.pi,21)])
    parts.append(lib.grid(gem,bronze,'upperChest'))
    lib.node('Heirloom rose medallion',parts,'accessory','necklace',0)
    rng = np.random.default_rng(152)
    for style in ['freckles','beauty-mark']:
        parts = []
        if style=='freckles':
            points = [(sg*rng.uniform(.019,.058),rng.uniform(1.422,1.435),rng.uniform(.00039,.00088))
                      for sg in (-1,1) for _ in range(17)]
        else:
            points = [(-.041,1.410,.0014)]
        for x,y,r in points:
            patch = []
            for size in [.035,1]:
                row = []
                for t in np.linspace(0,2*np.pi,9):
                    xx,yy = x+r*size*np.cos(t),y+r*size*np.sin(t)
                    row.append([xx,yy,front(xx,yy)+.00039])
                patch.append(row)
            parts.append(lib.grid(patch,ink,'head'))
        lib.node(style.title(),parts,'accessory',style,0)


def skirt_weights(lib):
    """Blend cloth into the original six colliding skirt joints around the hem."""
    joints = lib.doc['skins'][0]['joints']
    ids = [7,9,11,15,17,19]
    if not set(ids).issubset(joints):
        raise ValueError('The source garment spring rig has changed.')
    directions = np.array([[.5,-1],[.5,1],[1,0],[-.5,-1],[-.5,1],[-1,0]],float)
    directions /= np.linalg.norm(directions,axis=1)[:,None]
    for n in lib.doc['nodes']:
        if n.get('name') not in ('Ginkgo evening dress','Knife pleat skirt','Bias-cut evening skirt'):
            continue
        for pr in lib.doc['meshes'][n['mesh']]['primitives']:
            attrs = pr['attributes']
            q = lib.array(attrs['POSITION'])
            if q[:,1].min()>.90:
                continue
            vector = q[:,[0,2]].copy()
            vector[:,1] += .008
            vector /= np.maximum(.0001,np.linalg.norm(vector,axis=1)[:,None])
            scores = vector@directions.T
            order = np.argsort(scores,axis=1)[:,-2:]
            score = np.take_along_axis(scores,order,axis=1)
            weights = np.maximum(0,score-.65)**2
            weights /= np.maximum(.001,weights.sum(1)[:,None])
            amount = np.clip((.933-q[:,1])/.22,0,.79)
            prior_j = lib.array(attrs['JOINTS_0'])
            prior_w = lib.array(attrs['WEIGHTS_0'])
            ndx = np.argmax(prior_w,axis=1)
            joint_buf = np.zeros((len(q),4),dtype=np.uint16)
            weight_buf = np.zeros((len(q),4),dtype=np.float32)
            joint_buf[:,0] = prior_j[np.arange(len(q)),ndx]
            joint_buf[:,1:3] = np.array([joints.index(i) for i in ids])[order]
            weight_buf[:,0] = 1-amount
            weight_buf[:,1:3] = amount[:,None]*weights
            attrs.update(JOINTS_0=lib.acc(joint_buf,'VEC4',5123),WEIGHTS_0=lib.acc(weight_buf,'VEC4'))


def dangling_earrings(lib):
    """Anchor each earring stud to the head and spring its lower hoop independently."""
    d = lib.doc
    head = lib.bones['head']
    earring = next(i for i,n in enumerate(d['nodes']) if n.get('name')=='Garnet drop earrings')
    head_node = d['nodes'][head]
    # The authored rigid earring uses an inverse head transform to store geometry
    # in bind-space; it supplies the exact bind pose for both new spring pivots.
    node = d['nodes'][earring]
    head_inverse = np.asarray(node.pop('matrix')).reshape(4,4).T
    head_world = np.linalg.inv(head_inverse)
    head_node['children'].remove(earring)
    lib.roots.append(earring)
    nodes = [head]
    matrices = [head_inverse.T.ravel()]
    limit = d['extensions']['VRMC_springBone']
    for label,sign in [('left',1),('right',-1)]:
        center = [sign*.105,1.406,.037]
        local = head_inverse@[*center,1]
        pivot = lib.append('nodes',dict(name=label+' earring hinge',translation=local[:3].tolist()))
        head_node['children'].append(pivot)
        down = head_inverse[:3,:3]@[0,-.036,0]
        end = lib.append('nodes',dict(name=label+' earring tip',translation=down.tolist()))
        d['nodes'][pivot]['children'] = [end]
        world = head_world.copy()
        world[:3,3] = center
        nodes.append(pivot)
        matrices.append(np.linalg.inv(world).T.ravel())
        limit['springs'].append(dict(name=label+' earring',joints=[
            dict(node=pivot,hitRadius=.002,stiffness=1.25,gravityPower=.09,dragForce=.55),
            dict(node=end,hitRadius=0)]))
    node['skin'] = lib.append('skins',dict(joints=nodes,inverseBindMatrices=lib.acc(matrices,'MAT4')))
    for pr in d['meshes'][node['mesh']]['primitives']:
        attrs = pr['attributes']
        pos = lib.array(attrs['POSITION'])
        pull = np.clip((1.405-pos[:,1])/.009,0,1)
        side = np.where(pos[:,0]>0,1,2)
        zeros = np.zeros(len(pos))
        attrs['JOINTS_0'] = lib.acc(np.column_stack([zeros,side,zeros,zeros]),'VEC4',5123)
        attrs['WEIGHTS_0'] = lib.acc(np.column_stack([1-pull,pull,zeros,zeros]),'VEC4')


def merge_surfaces(lib):
    """Batch same-material authored ribbons, eyewear and embroidery per node."""
    for mesh in lib.doc['meshes'][3:]:
        groups = defaultdict(list)
        for pr in mesh['primitives']:
            groups[pr['material']].append(pr)
        new = []
        for mat, group in groups.items():
            if len(group)==1 or any('targets' in p for p in group):
                new.extend(group)
                continue
            sets = defaultdict(list)
            faces = []
            offset = 0
            for pr in group:
                for key, idx in pr['attributes'].items():
                    sets[key].append(lib.array(idx))
                faces.append(lib.array(pr['indices'])+offset)
                offset += len(sets['POSITION'][-1])
            if offset>=65536:
                new.extend(group)
                continue
            attrs = {}
            for key, arrays in sets.items():
                original = lib.doc['accessors'][group[0]['attributes'][key]]
                attrs[key] = lib.acc(np.concatenate(arrays),original['type'],original['componentType'])
            new.append(dict(attributes=attrs,material=mat,indices=lib.acc(np.concatenate(faces),'SCALAR',5123,True)))
        mesh['primitives'] = new


def save(lib):
    """Compact unused historical resources; share binary payloads across all styles."""
    d = lib.doc
    # Each referencing primitive needs its own mutable dictionary for remapping.
    # The resource arrays remain shared across all references in the binary.
    for mesh in d['meshes']:
        mesh['primitives'] = [deepcopy(p) for p in mesh['primitives']]
    accessors, materials, textures, images, samplers, views = (set() for _ in range(6))
    prims = [p for mesh in d['meshes'] for p in mesh['primitives']]
    for p in prims:
        accessors.add(p['indices'])
        materials.add(p['material'])
        for attrs in [p['attributes'], *p.get('targets',[])]:
            accessors.update(attrs.values())
    for skin in d['skins']:
        accessors.add(skin['inverseBindMatrices'])
    def refs(tree):
        for key,value in tree.items():
            if isinstance(value,dict):
                if key.endswith('Texture') and 'index' in value:
                    yield value
                else:
                    yield from refs(value)
    for m in materials:
        textures.update(ref['index'] for ref in refs(d['materials'][m]))
    for t in textures:
        tex = d['textures'][t]
        images.add(tex['source'])
        if 'sampler' in tex:
            samplers.add(tex['sampler'])
    for im in images:
        views.add(d['images'][im]['bufferView'])
    def acc_views(a):
        if 'bufferView' in a:
            yield a
        if 'sparse' in a:
            yield a['sparse']['indices']
            yield a['sparse']['values']
    for i in accessors:
        views.update(entry['bufferView'] for entry in acc_views(d['accessors'][i]))

    def keep(name, selected):
        ids = sorted(selected)
        lookup = {old:new for new,old in enumerate(ids)}
        d[name] = [d[name][old] for old in ids]
        return lookup
    am,mm,tm,im,sm = [keep(k,v) for k,v in [('accessors',accessors),('materials',materials),
                                               ('textures',textures),('images',images),('samplers',samplers)]]
    for p in prims:
        p['indices'] = am[p['indices']]
        p['material'] = mm[p['material']]
        for attrs in [p['attributes'], *p.get('targets',[])]:
            for k in attrs:
                attrs[k] = am[attrs[k]]
    for skin in d['skins']:
        skin['inverseBindMatrices'] = am[skin['inverseBindMatrices']]
    for mat in d['materials']:
        for ref in refs(mat):
            ref['index'] = tm[ref['index']]
    for tex in d['textures']:
        tex['source'] = im[tex['source']]
        if 'sampler' in tex:
            tex['sampler'] = sm[tex['sampler']]
    binary, packed, vm, existing = bytearray(), [], {}, {}
    for old in sorted(views):
        view = d['bufferViews'][old]
        data = lib.view(old)
        key = (view.get('target'),view.get('byteStride'),data)
        if key not in existing:
            binary.extend(bytes(-len(binary)%4))
            existing[key] = len(packed)
            packed.append(dict(view,byteOffset=len(binary)))
            binary.extend(data)
        vm[old] = existing[key]
    for a in d['accessors']:
        for ref in acc_views(a):
            ref['bufferView'] = vm[ref['bufferView']]
    for image in d['images']:
        image['bufferView'] = vm[image['bufferView']]
    d['bufferViews'] = packed
    d['buffers'][0]['byteLength'] = len(binary)
    binary.extend(bytes(-len(binary)%4))
    lib.vrm['meta'].update(name='Riruru • Studio fitting library',version='1.0')
    lib.vrm['meta'].pop('thumbnailImage',None)
    d['asset'].setdefault('extras',{})['riruruStudioCatalog'] = 1
    js = json.dumps(d,separators=(',',':')).encode()
    js += b' '*(-len(js)%4)
    out = MODELS/'riruru-studio.vrm'
    out.write_bytes(struct.pack('<4sIIII',b'glTF',2,28+len(js)+len(binary),len(js),0x4e4f534a)
                    +js+struct.pack('<II',len(binary),0x004e4942)+binary)
    return out


def build():
    lib = Library()
    build_body(lib)
    premium_face(lib)
    hair_and_fringe(lib)
    wardrobe(lib)
    accessories(lib)
    skirt_weights(lib)
    dangling_earrings(lib)
    merge_surfaces(lib)
    cfg = catalog()
    equipped = {(s['slot'],s['option']) for n in lib.doc['nodes']
                if (s:=n.get('extras',{}).get('studio'))}
    for slot,choices in cfg['slots'].items():
        for item in choices:
            if item['id']!='none' and (slot,item['id']) not in equipped:
                raise ValueError(f'Missing geometry for {slot} / {item["id"]}')
    out = save(lib)
    ASSETS.mkdir(exist_ok=True,parents=True)
    (ASSETS/'catalog.json').write_text(json.dumps(cfg,indent=2)+'\n',encoding='utf8')
    print(f'{out.name}: {out.stat().st_size:,} bytes, {len(equipped)} fitting options')


if __name__ == '__main__':
    build()

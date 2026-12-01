"""Create the interactive wardrobe on a copy of the tattooed Riruru rig."""
import copy
import io
import json
import struct
from pathlib import Path

import av
import numpy as np

MODELS = Path(__file__).resolve().parent / 'client' / 'models'

def load(name):
    data = (MODELS / name).read_bytes()
    size = struct.unpack_from('<I', data, 12)[0]
    return json.loads(data[20:20+size]), bytearray(data[28+size:])

model, binary = load('riruru-original-wine.vrm')
donor, donor_bin = load('riruru-nocturne.vrm')
bones = model['extensions']['VRMC_vrm']['humanoid']['humanBones']
default = 'moto'
parents = {child: i for i, n in enumerate(donor['nodes']) for child in n.get('children', [])}

def data_view(doc, data, i):
    view = doc['bufferViews'][i]
    start = view.get('byteOffset', 0)
    return data[start:start + view['byteLength']]

def block(data, target=None):
    binary.extend(bytes(-len(binary) % 4))
    view = dict(buffer=0, byteOffset=len(binary), byteLength=len(data))
    if target:
        view['target'] = target
    binary.extend(data)
    model['bufferViews'].append(view)
    return len(model['bufferViews']) - 1

def array(i):
    a = model['accessors'][i]
    kind = {5126:'<f4', 5123:'<u2', 5125:'<u4', 5121:'u1'}[a['componentType']]
    cols = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
    return np.frombuffer(data_view(model,binary,a['bufferView']), dtype=kind,
        count=a['count']*cols, offset=a.get('byteOffset',0)).reshape(-1,cols).copy()

def accessor(values, shape, dtype='<f4', indices=False):
    a=np.asarray(values,dtype=dtype)
    assert np.isfinite(a).all()
    model['accessors'].append(dict(bufferView=block(a.tobytes(),34963 if indices else 34962),
        type=shape, count=len(a), componentType=5126 if dtype=='<f4' else 5123,
        min=a.min(0).reshape(-1).tolist(),max=a.max(0).reshape(-1).tolist()))
    return len(model['accessors'])-1

def install(name,primitives,styles=None,parent=None,matrix=None,skin=None,feature=None):
    mesh=dict(name=name,primitives=primitives)
    node=dict(name=name,mesh=len(model['meshes']))
    if skin is not None: node['skin']=skin
    if matrix is not None: node['matrix']=matrix
    meta=node['extras']={}
    if styles: meta['outfits']=styles.split()
    if feature:meta['feature']=feature
    index=len(model['nodes'])
    if not styles or default in meta['outfits']:
        if parent is None:model['scenes'][0]['nodes'].append(index)
        else:model['nodes'][parent]['children'].append(index)
    else:meta['wardrobeParent']=-1 if parent is None else parent
    model['meshes'].append(mesh)
    model['nodes'].append(node)

def material(name,color,roughness,metal=0):
    model['materials'].append(dict(name=name,doubleSided=True,pbrMetallicRoughness=dict(
        baseColorFactor=[*color,1],roughnessFactor=roughness,metallicFactor=metal)))
    return len(model['materials'])-1

def png(a):
    c=av.CodecContext.create('png','w')
    c.width=a.shape[1];c.height=a.shape[0];c.pix_fmt='rgba'
    return b''.join(bytes(p) for p in c.encode(av.VideoFrame.from_ndarray(a,format='rgba'))+c.encode(None))

def texture(name,pixels):
    model['images'].append(dict(name=name,mimeType='image/png',bufferView=block(png(pixels))))
    model['textures'].append(dict(source=len(model['images'])-1))
    return len(model['textures'])-1

def textile(name,color,pattern,roughness):
    m=material(name,color,roughness)
    y,x=np.mgrid[:256,:256];u=x/256;v=y/256
    if pattern=='knit':
        relief=np.cos(2*np.pi*(u*24+0.32*np.sin(v*30*np.pi)*np.sign(np.sin(u*24*np.pi))))*.65+np.cos(v*60*np.pi)*.25
    elif pattern=='denim':
        relief=np.sin(2*np.pi*(u*65+v*48))*.66+np.sin(v*130*np.pi)*.22
    else:
        relief=np.cos(u*156*np.pi)*np.cos(v*84*np.pi)
    a=np.full((256,256,4),255,np.uint8)
    a[:,:,:3]=np.clip(225+relief[:,:,None]*22,0,255)
    model['materials'][m]['pbrMetallicRoughness']['baseColorTexture']=dict(index=texture(name+' weave',a))
    for k in range(2):a[:,:,k]=np.clip(128+(relief-np.roll(relief,1,k))*48,0,255)
    a[:,:,2]=255;model['materials'][m]['normalTexture']=dict(index=texture(name+' relief',a),scale=.4)
    return m

knit=textile('Mulberry cable knit',[.37,.17,.23],'knit',.90)
denim=textile('Midnight wide-leg denim',[.051,.082,.14],'denim',.80)
fleece=textile('Heather sage fleece',[.155,.205,.174],'fleece',.93)
twill=textile('Pleated graphite twill',[.070,.055,.075],'denim',.82)
satin=material('Midnight satin',[.032,.018,.046],.29,.09)
burgundy=material('Oxblood vintage leather',[.183,.033,.054],.43,.04)
graphite=textile('Ash layered jersey',[.102,.096,.11],'fleece',.85)
trim=material('Antique silver piping',[.51,.45,.46],.38,.50)
# Preserve existing tattoo pixels and facial geometry. Improve only the selected surface maps.
for im in model['images']:
    name=im.get('name')
    if name not in ['EyeIris_00','Hair_00','HairBack_00','Face_00']: continue
    with av.open(io.BytesIO(data_view(model,binary,im['bufferView']))) as reader:
        a=next(reader.decode(video=0)).to_ndarray(format='rgba')
    h,w=a.shape[:2];y,x=np.ogrid[:h,:w];u=x/w;v=y/h;rgb=a[:,:,:3].astype(float)
    if name=='EyeIris_00':
        dx=((u%0.5)-.25)/.103;dy=(v-.51)/.26;r=np.hypot(dx,dy)
        fibers=np.exp(-((r-.66)/.27)**2)*np.cos(np.arctan2(dy,dx)*57+r*8)
        rgb*=1+.13*fibers[:,:,None]
        glint=np.maximum(.78*np.exp(-(((dx+.28)/.13)**2+((dy+.40)/.16)**2)*2),.6*np.exp(-(((dx-.36)/.052)**2+((dy-.24)/.075)**2)))
        rgb=rgb*(1-glint[:,:,None])+np.array([251,240,229])*glint[:,:,None]
    elif name.startswith('Hair'):
        strand=(.5+.5*np.cos(u*2*np.pi*73+1.7*np.sin(v*7+u*4)))**9
        rgb=rgb*(.96+.15*strand[:,:,None])
    else:
        rgb+=np.random.default_rng(42).normal(0,.64,(h,w,1))
    a[:,:,:3]=np.clip(rgb,0,255)
    im['bufferView']=block(png(a))
# Paint blush and a lip tint in bind-space so they follow the original face UV and expressions.
face=next(p for p in model['meshes'][1]['primitives'] if p['material']==7)
attrs=face['attributes'];positions=array(attrs['POSITION']);uv=array(attrs['TEXCOORD_0'])
image=next(im for im in model['images'] if im['name']=='Face_00')
with av.open(io.BytesIO(data_view(model,binary,image['bufferView']))) as reader:
    a=next(reader.decode(video=0)).to_ndarray(format='rgba')
h,w=a.shape[:2]
for f in array(face['indices']).reshape(-1,3):
    xyz=positions[f]
    if xyz[:,2].max()<.04 or xyz[:,1].min()>1.48 or xyz[:,1].max()<1.385:continue
    pts=uv[f]*[w,h];low=np.maximum(np.floor(pts.min(0)).astype(int),0);hi=np.minimum(np.ceil(pts.max(0)).astype(int),[w-1,h-1])
    if np.any(hi<low):continue
    X,Y=np.meshgrid(np.arange(low[0],hi[0]+1)+.5,np.arange(low[1],hi[1]+1)+.5)
    o,b,c=pts;b=b-o;c=c-o;den=b[0]*c[1]-b[1]*c[0]
    if abs(den)<1e-8:continue
    s=((X-o[0])*c[1]-(Y-o[1])*c[0])/den;t=(b[0]*(Y-o[1])-b[1]*(X-o[0]))/den
    x,y,z=(xyz[0]+s[:,:,None]*(xyz[1]-xyz[0])+t[:,:,None]*(xyz[2]-xyz[0])).transpose(2,0,1)
    mask=(s>=0)&(t>=0)&(s+t<=1)&(z>.043)
    cheek=.17*np.exp(-((abs(x)-.046)/.022)**2-((y-1.427)/.011)**2)
    lip=.32*np.exp(-(x/.015)**4-((y-1.401)/.0038)**2)
    amt=((cheek+lip)*mask)[:,:,None]
    region=a[low[1]:hi[1]+1,low[0]:hi[0]+1,:3]
    region[:]=region*(1-amt)+np.array([184,79,101])*amt
image['bufferView']=block(png(a))
for i in (0,7):
    m=model['materials'][i];m.pop('extensions',None)
    m['pbrMetallicRoughness'].update(baseColorFactor=[.98,.91,.89,1],metallicFactor=0,roughnessFactor=.74)
model['materials'][12]['emissiveFactor']=[.045,.01,.015]
# Borrow only compatible authored accessories and pattern pieces, binding them to the current skeleton.
assert model['skins'][0]['joints']==donor['skins'][0]['joints']
copied={}
def import_accessor(i):
    if i not in copied:
        a=copy.deepcopy(donor['accessors'][i]);v=donor['bufferViews'][a['bufferView']]
        a['bufferView']=block(data_view(donor,donor_bin,a['bufferView']),v.get('target'))
        model['accessors'].append(a);copied[i]=len(model['accessors'])-1
    return copied[i]
donor_materials={12:12,13:13,14:14,15:15,19:16}
def source_material(i):
    if i not in donor_materials:
        model['materials'].append(copy.deepcopy(donor['materials'][i]));donor_materials[i]=len(model['materials'])-1
    return donor_materials[i]
def import_mesh(i,styles=None,feature=None):
    mesh=copy.deepcopy(donor['meshes'][i]);ni,node=next((k,n) for k,n in enumerate(donor['nodes']) if n.get('mesh')==i)
    for p in mesh['primitives']:
        p['attributes']={k:import_accessor(j) for k,j in p['attributes'].items()}
        p['indices']=import_accessor(p['indices']);p['material']=source_material(p['material'])
    install(mesh['name'],mesh['primitives'],styles,parents.get(ni),node.get('matrix'),node.get('skin'),feature)
for i in [5,6,19,20,34,35,37]:import_mesh(i,'moto street')
for i in [8,10,12,14,23,25,27,29,39,40]:import_mesh(i,feature='jewelry')
import_mesh(41,feature='bangs')
import_mesh(42,feature='liner')
# The original shorts, tattooed hands and back stay on their existing skin.
body=model['meshes'][0]
shorts=next(p for p in body['primitives'] if p['material']==1)
body['primitives'].remove(shorts)
install('Original shorts',[shorts],'original hoodie',skin=0)
# Divide the skin inside outfits to prevent poke-through. UVs and weights are shared.
skin=body['primitives'][0];p=array(skin['attributes']['POSITION']);f=array(skin['indices']).reshape(-1,3)
legs=p[f,1].max(1)<.871
covered=(p[f,1].max(1)<1.305)&(abs(p[f,0]).max(1)<.53)&(~legs)
for label,mask,styles in [('Leg skin',legs,'original knit hoodie evening'),('Torso skin',covered,'original')]:
    pr=copy.deepcopy(skin);pr['indices']=accessor(f[mask].ravel(),'SCALAR','<u2',True);install(label,[pr],styles,skin=0)
skin['indices']=accessor(f[~(legs|covered)].ravel(),'SCALAR','<u2',True)
for node in model['nodes']:
    name=node.get('name','')
    if name in ['Oversized open moto jacket','left relaxed leather sleeve','right relaxed leather sleeve','left folded notched lapel','right folded notched lapel','left silver zipper hardware','right silver zipper hardware']:
        node.setdefault('extras',{})['outfits']=['moto','vintage','original']
    elif name=='Fitted black jersey':
        node.setdefault('extras',{})['outfits']=['moto','vintage','original','street']
# Knit, denim, hoodie and evening silhouettes use indexed lofts and joint weights.
def garment(name,mat,rows,weights,styles,flow=0):
    points=np.array(rows);nr,nc,_=points.shape
    faces=[]
    for j in range(nr-1):
        for k in range(nc-1):
            i=j*nc+k;faces.extend([(i,i+1,i+nc),(i+1,i+nc+1,i+nc)])
    f=np.array(faces);p=points.reshape(-1,3);n=np.zeros_like(p)
    crosses=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]])
    for k in range(3):np.add.at(n,f[:,k],crosses)
    lengths=np.linalg.norm(n,axis=1);n[lengths<1e-10]=[0,1,0];n/=np.linalg.norm(n,axis=1)[:,None]
    js=[];ws=[]
    for row in weights:
        joints={row:1} if isinstance(row,str) else row
        js.extend([([model['skins'][0]['joints'].index(bones[k]['node']) for k in joints]+[0]*4)[:4]]*nc)
        ws.extend([(list(joints.values())+[0]*4)[:4]]*nc)
    uv=np.stack(np.meshgrid(np.linspace(0,1,nc),np.linspace(0,1,nr)),axis=-1)
    attrs=dict(POSITION=accessor(p,'VEC3'),NORMAL=accessor(n,'VEC3'),TEXCOORD_0=accessor(uv.reshape(-1,2),'VEC2'),JOINTS_0=accessor(js,'VEC4','<u2'),WEIGHTS_0=accessor(ws,'VEC4'))
    pr=dict(attributes=attrs,indices=accessor(f.ravel(),'SCALAR','<u2',True),material=mat)
    if flow:
        flutter=np.zeros_like(points)
        for j in range(nr):
            flutter[j,:,2]=flow*(1-j/(nr-1))**2*(.6+.4*np.sin(np.linspace(0,4*np.pi,nc)))
        pr['targets']=[dict(POSITION=accessor(flutter.reshape(-1,3),'VEC3'))]
    install(name,[pr],styles,skin=0)
    if flow:model['meshes'][-1].update(weights=[0],extras=dict(targetNames=['Hem sway']))
def rings(levels,folds=0,strength=0):
    rows=[]
    for j,(cx,y,cz,rx,rz) in enumerate(levels):
        row=[]
        for t in np.linspace(0,2*np.pi,65):
            wave=1+strength*(.7+.3*np.cos(j))*np.cos(folds*t)
            row.append([cx+rx*wave*np.sin(t),y,cz+rz*wave*np.cos(t)])
        rows.append(row)
    return rows
def torso(name,material,levels,styles,flow=0):
    weights=['hips' if y<1.01 else 'spine' if y<1.11 else 'chest' if y<1.215 else 'upperChest' for y,rx,rz in levels]
    garment(name,material,rings([(0,y,-.008,rx,rz) for y,rx,rz in levels],8,.017),weights,styles,flow)
torso('Cable knit pullover',knit,[(.902,.150,.118),(.921,.158,.121),(.956,.165,.126),(1.04,.154,.123),(1.16,.174,.144),(1.255,.165,.139),(1.291,.126,.102),(1.313,.057,.052)],'knit',.008)
torso('Relaxed fleece hoodie',fleece,[(.806,.162,.128),(.823,.169,.13),(.93,.169,.132),(1.08,.16,.13),(1.18,.173,.145),(1.27,.171,.131),(1.306,.064,.057)],'hoodie',.012)
torso('Graphite overshirt',graphite,[(.873,.158,.118),(.909,.161,.119),(1.02,.149,.121),(1.17,.164,.141),(1.26,.155,.128),(1.295,.1,.090)],'street',.008)
torso('Satin evening bodice',satin,[(.895,.139,.108),(.963,.118,.098),(1.04,.112,.092),(1.155,.146,.128),(1.22,.15,.122),(1.26,.121,.099),(1.305,.054,.050)],'evening')
for side,sign in [('left',1),('right',-1)]:
    u=side+'UpperArm';l=side+'LowerArm'
    for name,material,style,wide in [('Knit balloon sleeve',knit,'knit',1.10),('Hoodie sleeve',fleece,'hoodie',1.08),('Layered sleeve',graphite,'street',.97)]:
        rows=[]
        for x,r in [(.08,.043),(.12,.078),(.21,.079),(.29,.068),(.329,.066),(.36,.067),(.45,.060),(.509,.050),(.535,.035),(.548,.033)]:
            rows.append([[x*sign,1.273+r*wide*np.sin(t),-.024+r*wide*np.cos(t)] for t in np.linspace(0,2*np.pi,33)])
        garment(side+' '+name,material,rows,[{'upperChest':.6,u:.4},u,u,u,{u:.5,l:.5},l,l,l,l,l],style)
    x=sign*.080;u=side+'UpperLeg';l=side+'LowerLeg'
    rows=rings([(x,y,z,rx,rz) for y,z,rx,rz in [(.067,-.022,.069,.080),(.082,-.02,.076,.082),(.26,-.018,.076,.081),(.46,-.012,.075,.08),(.515,-.008,.078,.085),(.62,-.005,.084,.092),(.77,-.005,.088,.108),(.882,-.006,.085,.113)]],7,.029)
    garment(side+' wide-leg indigo denim',denim,rows,[l,l,l,l,{u:.5,l:.5},u,u,u],'vintage',.008)
garment('Indigo waistband',denim,rings([(0,.841,-.006,.157,.115),(0,.935,0,.144,.106),(0,.968,0,.125,.092)]),['hips']*3,'vintage')
for name,material,style,levels,fold in [
    ('Knife pleat skirt',twill,'knit',[(.665,.222,.147),(.676,.223,.149),(.79,.181,.124),(.911,.141,.11),(.94,.13,.099)],.063),
    ('Bias-cut evening skirt',satin,'evening',[(.40,.212,.154),(.411,.211,.154),(.62,.179,.137),(.80,.16,.122),(.91,.14,.106)],.024)]:
    garment(name,material,rings([(0,y,-.004,rx,rz) for y,rx,rz in levels],16,fold),['hips']*len(levels),style,.016)
# A folded hood encircles the neck and drops behind the shoulders.
hood=[]
for t in np.linspace(0,2*np.pi,33):
    back=(1-np.cos(t))/2
    hood.append([[.079*np.sin(t)*(1+.42*np.cos(v)),1.298-.058*back+.028*np.sin(v),-.032+.075*np.cos(t)*(1+.49*np.cos(v))-.034*back] for v in np.linspace(0,2*np.pi,17)])
garment('Folded hood',fleece,hood,['upperChest']*len(hood),'hoodie')
for sign in [-1,1]:
    centers=[(sign*.035,1.304,.051),(sign*.041,1.272,.088),(sign*.045,1.245,.116),(sign*.044,1.215,.137)]
    rows=[[[x+.0022*np.cos(t),y,z+.0022*np.sin(t)] for t in np.linspace(0,2*np.pi,9)] for x,y,z in centers]
    garment('Hood drawcord '+str(sign),trim,rows,['upperChest']*4,'hoodie')
# Keep the exact original-wine identity for the viewer and save as an independently reloadable upgrade.
model['extensions']['VRMC_vrm']['meta'].update(name='Riruru - Original Wine',version='3.0')
model['asset'].setdefault('extras',{})['riruruWardrobe']=1
model['buffers'][0]['byteLength']=len(binary);binary.extend(bytes(-len(binary)%4))
js=json.dumps(model,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
out=MODELS/'riruru-wine-companion.vrm'
out.write_bytes(struct.pack('<4sIIII',b'glTF',2,28+len(js)+len(binary),len(js),0x4e4f534a)+js+struct.pack('<II',len(binary),0x004e4942)+binary)
print('Updated',out.name,len(model['meshes']),'meshes;',out.stat().st_size,'bytes')

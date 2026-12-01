"""Build Riruru's rigged VRM from the included pixiv sample and authored wardrobe."""
from pathlib import Path
from collections import defaultdict
import struct,json,io
import numpy as np
import av
root=Path(__file__).resolve().parent
raw=(root/'character_files/sample_avatar.vrm').read_bytes()
n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n]);buf=bytearray(raw[28+n:])
def block(data,target=None):
    buf.extend(bytes(-len(buf)%4));off=len(buf);buf.extend(data)
    view=dict(buffer=0,byteOffset=off,byteLength=len(data))
    if target:view['target']=target
    d['bufferViews'].append(view);return len(d['bufferViews'])-1
def acc(arr,kind,dt='<f4',indices=False):
    a=np.asarray(arr,dtype=dt);assert np.isfinite(a).all()
    d['accessors'].append(dict(bufferView=block(a.tobytes(),34963 if indices else 34962),componentType=5123 if dt=='<u2' else 5126,count=len(a),type=kind,min=a.min(0).reshape(-1).tolist(),max=a.max(0).reshape(-1).tolist()))
    return len(d['accessors'])-1
def read(i):
    a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];typ={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']];k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];step=np.dtype(typ).itemsize
    return np.ndarray((a['count'],k),typ,buffer=buf,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',k*step),step)).copy()
def mat(name,color,m,r):
    d['materials'].append(dict(name=name,doubleSided=True,pbrMetallicRoughness=dict(baseColorFactor=[*color,1],metallicFactor=m,roughnessFactor=r)));return len(d['materials'])-1
leather=mat('Obsidian grained leather',[.033,.028,.040],.04,.34)
lapel=mat('Folded leather',[.054,.044,.058],.05,.43)
top=mat('Black jersey',[.018,.014,.023],0,.89)
cargo=mat('Charcoal cargo twill',[.047,.045,.056],0,.83)
web=mat('Graphite webbing',[.020,.017,.024],0,.78)
rubber=mat('Platform rubber',[.014,.013,.017],0,.81)
silver=mat('Sterling silver',[.73,.75,.82],.72,.24)
garnet=mat('Burgundy enamel',[.19,.009,.050],.13,.20)
def encode(a):
    c=av.CodecContext.create('png','w');c.width=a.shape[1];c.height=a.shape[0];c.pix_fmt='rgba';return b''.join(bytes(p) for p in c.encode(av.VideoFrame.from_ndarray(a,format='rgba'))+c.encode(None))
grain=np.random.default_rng(12).normal(0,10,(128,128));norm=np.full((128,128,4),255,np.uint8)
for k in range(2):norm[:,:,k]=np.clip(128+grain-np.roll(grain,1,k),0,255)
d['images'].append(dict(name='Leather grain',mimeType='image/png',bufferView=block(encode(norm))));d['textures'].append(dict(source=len(d['images'])-1));d['materials'][leather]['normalTexture']=dict(index=len(d['textures'])-1,scale=.3)
for im in d['images']:
    name=im.get('name')
    if name not in ['Hair_00','HairBack_00','FaceBrow_00','EyeIris_00']:continue
    v=d['bufferViews'][im['bufferView']];off=v.get('byteOffset',0)
    with av.open(io.BytesIO(buf[off:off+v['byteLength']])) as f:a=next(f.decode(video=0)).to_ndarray(format='rgba')
    lum=a[:,:,:3].mean(2);st=np.percentile(lum[a[:,:,3]>32],[1,55,99]);eye=name=='EyeIris_00'
    colors=[[23,8,41],[85,39,133],[191,134,240]] if eye else [[39,8,16],[111,27,44],[157,57,72]]
    for k,pal in enumerate(zip(*colors)):a[:,:,k]=np.interp(lum,st,pal)
    h,w=lum.shape;y,x=np.ogrid[:h,:w]
    if eye:
        dx=((x/w)%0.5-.25)/.103;dy=(y/h-.51)/.26
        shine=np.clip((1-((dx+.28)/.14)**2-((dy+.39)/.20)**2)*4,0,1)+.8*np.clip((1-((dx-.30)/.07)**2-((dy-.35)/.10)**2)*4,0,1)
        a[:,:,:3]=a[:,:,:3]*(1-shine[:,:,None])+np.array([249,238,255])*shine[:,:,None]
    elif name=='Hair_00':
        sheen=.09*(.5+.5*np.cos(x/w*290+2*np.sin(y/h*5)))**10*np.exp(-((y/h-.38)/.23)**2);a[:,:,:3]=a[:,:,:3]*(1-sheen[:,:,None])+np.array([188,84,95])*sheen[:,:,None]
    im['bufferView']=block(encode(a))
bones={k:v['node'] for k,v in d['extensions']['VRMC_vrm']['humanoid']['humanBones'].items()}
parents={c:i for i,node in enumerate(d['nodes']) for c in node.get('children',[])}
def world(i):
    node=d['nodes'][i];x,y,z,w=node.get('rotation',[0,0,0,1]);m=np.eye(4);m[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])@np.diag(node.get('scale',[1]*3));m[:3,3]=node.get('translation',[0]*3)
    return world(parents[i])@m if i in parents else m
def at(name):return world(bones[name])[:3,3]
original=d['meshes'][0]['primitives'];skin=original[0];ix=read(skin['indices']).reshape(-1,3);pos=read(skin['attributes']['POSITION']);skin['indices']=acc(ix[(pos[ix,1].max(1)>1.303) | (abs(pos[ix,0]).max(1)>.527)].flatten(),'SCALAR','<u2',True);d['meshes'][0]['primitives']=[skin,original[4]]
parts=defaultdict(list)
def grid(material,rows,weights=None):
    a=np.array(rows);r,c,_=a.shape;f=[]
    for j in range(r-1):
        for k in range(c-1):
            i=j*c+k;f.extend([[i,i+c,i+1],[i+1,i+c,i+c+1]])
    uv=np.stack(np.meshgrid(np.linspace(0,1,c),np.linspace(0,1,r)),axis=-1).reshape(-1,2)
    parts[material].append((a.reshape(-1,3),np.array(f),uv,[] if weights is None else [w for w in weights for _ in range(c)]))
def loft(material,rows,weights=None,gap=0):
    grid(material,[[[x+rx*np.sin(t),y,z+rz*np.cos(t)] for t in np.linspace(gap,2*np.pi-gap,33)] for x,y,z,rx,rz in rows],weights)
def tube(material,path,r):
    p=np.array(path,float);rings=[];last=None
    for i,pt in enumerate(p):
        axis=p[min(i+1,len(p)-1)]-p[max(0,i-1)];axis/=max(np.linalg.norm(axis),1e-12)
        pick=np.eye(3)[np.argmin(abs(axis))] if last is None else last
        a=pick-axis*np.dot(pick,axis);a/=max(np.linalg.norm(a),1e-12);last=a;b=np.cross(axis,a)
        rings.append([pt+r*(a*np.cos(t)+b*np.sin(t)) for t in np.linspace(0,2*np.pi,9)])
    grid(material,rings)
def hoop(m,center,a,b,r):
    tube(m,[np.array(center)+np.cos(t)*np.array(a)+np.sin(t)*np.array(b) for t in np.linspace(0,2*np.pi,29)],r)
def orb(m,center,size):
    grid(m,[[np.array(center)+np.array(size)*[np.cos(v)*np.sin(t),np.sin(v),np.cos(v)*np.cos(t)] for t in np.linspace(0,2*np.pi,13)] for v in np.linspace(-np.pi/2,np.pi/2,9)])
def bind(name,bone=None):
    pr=[]
    for m,sets in parts.items():
        ps=[];fs=[];us=[];ws=[]
        for p,f,uv,w in sets:
            fs.extend(f+len(ps));ps.extend(p);us.extend(uv);ws.extend(w)
        p=np.array(ps);f=np.array(fs);norm=np.zeros_like(p)
        cross=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]);keep=np.linalg.norm(cross,axis=1)>1e-12;f=f[keep];cross=cross[keep]
        for j in range(3):np.add.at(norm,f[:,j],cross)
        lengths=np.linalg.norm(norm,axis=1);norm[lengths<1e-12]=[0,1,0];norm/=np.linalg.norm(norm,axis=1)[:,None]
        attrs=dict(POSITION=acc(p,'VEC3'),NORMAL=acc(norm,'VEC3'),TEXCOORD_0=acc(us,'VEC2'))
        if not bone:
            assert len(ws)==len(p);js=[];wt=[]
            for w in ws:
                if isinstance(w,str):w={w:1}
                js.append(([d['skins'][0]['joints'].index(bones[k]) for k in w]+[0]*4)[:4]);wt.append((list(w.values())+[0]*4)[:4])
            attrs.update(JOINTS_0=acc(js,'VEC4','<u2'),WEIGHTS_0=acc(wt,'VEC4'))
        pr.append(dict(attributes=attrs,material=m,indices=acc(f.ravel(),'SCALAR','<u2',True)))
    node=dict(name=name,mesh=len(d['meshes']));i=len(d['nodes'])
    if bone:
        node['matrix']=np.linalg.inv(world(bones[bone])).T.ravel().tolist();d['nodes'][bones[bone]].setdefault('children',[]).append(i)
    else:node['skin']=0;d['scenes'][0]['nodes'].append(i)
    d['nodes'].append(node);d['meshes'].append(dict(name=name,primitives=pr));parts.clear()
def shell(m,levels,w,gap=0):
    loft(m,[(0,y,z,rx,rz) for y,z,rx,rz in levels],w,gap)
shell(top,[(.89,0,.135,.092),(.965,0,.122,.095),(1.05,.006,.108,.088),(1.16,.01,.142,.12),(1.24,-.004,.146,.121),(1.29,-.019,.104,.073),(1.31,-.025,.053,.048)],['hips','hips','spine','chest','upperChest','upperChest','upperChest']);bind('Fitted black jersey')
shell(leather,[(.916,-.005,.154,.118),(.94,-.003,.163,.125),(1.04,-.003,.154,.120),(1.16,.002,.174,.145),(1.24,-.006,.178,.145),(1.285,-.020,.149,.106),(1.312,-.030,.082,.069)],['hips','hips','spine','chest','upperChest','upperChest','upperChest'],.43);bind('Oversized open moto jacket')
shell(cargo,[(.848,-.006,.150,.104),(.87,-.006,.165,.124),(.925,0,.146,.106),(.963,.004,.126,.089),(.977,.004,.125,.089)],['hips']*5);bind('High-waisted cargos')
hoop(web,[0,.956,.002],[.132,0,0],[0,0,.099],.0075);tube(silver,[[-.016,.945,.104],[.016,.945,.104],[.016,.965,.104],[-.016,.965,.104],[-.016,.945,.104]],.0026);bind('Gunmetal waist belt','hips')
for sign,side in [(1,'left'),(-1,'right')]:
    U=side+'UpperArm';L=side+'LowerArm';rings=[]
    for x,y,ry,rz in [(.076,1.269,.039,.059),(.103,1.271,.073,.082),(.15,1.271,.078,.084),(.242,1.267,.069,.072),(.324,1.269,.059,.06),(.349,1.268,.062,.064),(.444,1.272,.054,.056),(.513,1.274,.045,.044),(.546,1.275,.032,.034)]:
        rings.append([[sign*x,y+ry*np.sin(t),-.024+rz*np.cos(t)] for t in np.linspace(0,2*np.pi,33)])
    grid(leather,rings,[{'upperChest':.8,U:.2},{'upperChest':.4,U:.6},U,U,{U:.55,L:.45},L,L,L,L]);bind(side+' relaxed leather sleeve')
    for j in range(2):hoop(silver,at(side+'Hand')+[sign*(.014+.008*j),0,0],[0,.021+j*.001,0],[0,0,.025+j*.001],.0015)
    bind(side+' silver bracelets',side+'Hand')
    for finger in ['Index','Middle','Ring','Little','Thumb']:
        bone=side+finger+'Distal';c=at(bone)+[sign*(.011 if finger=='Thumb' else .014),.004,0]
        orb(garnet,c,[.008,.0028,.0045]);bind(side+finger+' lacquered nail',bone)
        if finger in ['Index','Ring','Middle']:
            bone=side+finger+'Proximal';c=at(bone)*.52+at(side+finger+'Intermediate')*.48
            hoop(silver,c,[0,.0082,0],[0,0,.0075],.0015)
            if finger!='Middle':
                orb(silver,c+[0,.008,0],[.006,.003,.0045]);orb(garnet,c+[0,.010,0],[.004,.002,.003])
            bind(side+finger+' signet',bone)
    p=np.array([[.047,1.307,.031],[.114,1.28,.071],[.085,1.245,.120],[.107,1.231,.117],[.054,1.126,.146],[.050,1.233,.140]])*[sign,1,1]
    grid(lapel,[[p[0],p[1]],[p[5],p[2]],[p[5],p[3]],[p[4],p[4]]]);orb(silver,p[2]+[0,0,.002],[.0045,.0045,.003]);bind(side+' folded notched lapel','upperChest')
    tube(silver,[[sign*.064,.92,.104],[sign*.064,1.04,.108],[sign*.073,1.16,.136],[sign*.075,1.24,.129]],.002)
    for j in range(2):
        c=np.array([sign*.109,1.035+j*.115,.089+j*.022]);tube(silver,[c+[-.025,-.010,0],c+[.025,.010,0]],.002);orb(silver,c+[.021,.008,.003],[.003,.009,.002])
    bind(side+' silver zipper hardware','chest')
    U=side+'UpperLeg';L=side+'LowerLeg';F=side+'Foot';x=sign*.078
    loft(cargo,[(x,y,z,rx,rz) for y,z,rx,rz in [(.201,-.023,.051,.059),(.24,-.023,.062,.060),(.32,-.018,.068,.071),(.44,-.013,.069,.074),(.487,-.005,.066,.072),(.535,-.005,.072,.077),(.63,-.006,.077,.084),(.735,-.007,.086,.094),(.811,-.008,.084,.107),(.882,-.006,.082,.112)]],[L,L,L,L,{L:.7,U:.3},{L:.3,U:.7},U,U,U,U]);bind(side+' articulated cargo leg')
    c=np.array([sign*.134,.65,.065])
    for y,w,h,z in [(0,.039,.054,0),(.042,.042,.015,.010)]:
        grid(web if y else cargo,[[c+[u,v+y,z+(.007 if u==0 else 0)] for u in [-w,0,w]] for v in [-h,h]])
    for u in [-.024,.024]:orb(silver,c+[u,.039,.020],[.003,.003,.002])
    bind(side+' cargo flap pocket',U)
    loft(rubber,[(x,y,.022,.059,rz) for y,rz in [(-.012,.124),(-.006,.128),(.024,.128),(.034,.124)]])
    orb(rubber,[x,-.009,.022],[.057,.007,.120])
    loft(leather,[(x,y,z,rx,rz) for y,z,rx,rz in [(.033,.022,.058,.122),(.05,.023,.058,.119),(.076,.014,.055,.108),(.098,-.009,.048,.078),(.125,-.024,.044,.061),(.198,-.024,.050,.063),(.222,-.024,.054,.065),(.233,-.024,.052,.065)]])
    for j in range(5):
        yy=.107+j*.022;zz=.056-(yy-.107)*.13
        for s in [-1,1]:
            begin=np.array([x+s*.022,yy,zz]);end=np.array([x-s*.022,yy+.017,zz-.003]);orb(silver,begin,[.0038,.0038,.002]);tube(web,[begin,end],.0027)
    for j in range(6):
        for s in [-1,1]:orb(rubber,[x+s*.041,-.010,-.057+j*.031],[.013,.007,.012])
    bind(side+' platform combat boot',F)
for j,t in enumerate(np.linspace(0,1,24)):
    a=2.25-.99*t;c=np.array([.157*np.sin(a),.941-.096*np.sin(np.pi*t),.122*np.cos(a)])
    hoop(silver,c,[.003,0,.0045],[0,.006,0] if j%2 else [.003,.004,-.003],.00115)
bind('Silver hip chain','hips')
loft(web,[(0,1.337,-.029,.045,.044),(0,1.35,-.029,.045,.044)]);orb(silver,[0,1.343,.016],[.004,.004,.002]);bind('Velvet choker','neck')
for depth in [.060,.09]:
    line=[]
    for t in np.linspace(0,2*np.pi,73):
        c=np.cos(t);line.append([.068*np.sin(t),1.318-depth*max(0,c)**2,-.025+(.152 if c>0 else .056)*c])
    tube(silver,line,.0017)
center=np.array([0,1.213,.132]);t=np.linspace(0,2*np.pi,65);heart=np.column_stack([.00113*16*np.sin(t)**3,.00113*(13*np.cos(t)-5*np.cos(2*t)-2*np.cos(3*t)-np.cos(4*t)),np.zeros_like(t)])
grid(silver,[[center+p*s+[0,0,z] for p in heart] for s,z in [(0,-.003),(1,0),(.93,.003),(.5,.005),(0,.006)]])
tube(silver,center+heart*.90+[0,0,.004],.0009);orb(garnet,center+[0,-.001,.006],[.0045,.005,.002]);hoop(silver,center+[0,.017,0],[.0035,0,0],[0,.005,0],.001)
bind('Sterling heart locket and layered necklaces','upperChest')
for sign in [-1,1]:
    c=np.array([sign*.105,1.406,.037]);orb(silver,c,[.004,.004,.004]);hoop(silver,c+[0,-.013,0],[.0095,0,0],[0,.013,0],.0015);orb(garnet,c+[0,-.030,0],[.0048,.008,.0038])
bind('Garnet drop earrings','head')
tri=[]
for prim in [original[4],d['meshes'][2]['primitives'][0],next(p for p in d['meshes'][1]['primitives'] if p['material']==7)]:
    tri.append(read(prim['attributes']['POSITION'])[read(prim['indices']).reshape(-1,3)])
tri=np.concatenate(tri);tri=tri[tri[:,:,1].max(1)>1.44];A=tri[:,0];B=tri[:,1]-A;C=tri[:,2]-A;den=B[:,0]*C[:,1]-B[:,1]*C[:,0];den=np.where(abs(den)>1e-12,den,np.nan)
def forehead(x,y):
    s=((x-A[:,0])*C[:,1]-(y-A[:,1])*C[:,0])/den;t=(B[:,0]*(y-A[:,1])-B[:,1]*(x-A[:,0]))/den
    z=(A[:,2]+s*B[:,2]+t*C[:,2])[(s>=0)&(t>=0)&(s+t<=1)]
    return z.max() if len(z) else .065
rows=[]
for row in np.linspace(0,1,13):
    line=[]
    for i,lane in enumerate(np.linspace(-1,1,45)):
        x=lane*(.052+.022*row);y=(1.564-.023*lane**2)*(1-row)+(1.471+.004*lane**4+.0015*(i%6==0))*row
        line.append([x,y,forehead(x,y)+.0016+.0012*np.sin(i*.70)**2])
    rows.append(line)
grid(12,rows);bind('Silken straight-cut burgundy fringe','head')
for s in [-1,1]:
    c=np.array([s*.046,1.453,.054]);grid(web,[[c+[s*.000,.002,0],c+[s*.004,-.0005,.0002]],[c+[s*.012,.005,-.005],c+[s*.012,.005,-.005]]])
bind('Winged liner','head')
for material_id in [0,7]:
    skinmat=d['materials'][material_id]
    skinmat['pbrMetallicRoughness'].update(baseColorFactor=[.87,.77,.76,1],metallicFactor=0,roughnessFactor=.78)
    skinmat.pop('extensions',None)
d['materials'][12]['emissiveFactor']=[.047,.009,.012]
times=acc([0.,1.],'SCALAR');samplers=[];channels=[]
for side,angle in [('left',-.78),('right',.78)]:
    i=bones[side+'UpperArm'];x,y,z,w=d['nodes'][i].get('rotation',[0,0,0,1]);axis=np.linalg.solve(world(parents[i])[:3,:3],[0,0,1]);axis/=np.linalg.norm(axis);a,b,c=axis*np.sin(angle/2);e=np.cos(angle/2)
    q=np.array([e*x+a*w+b*z-c*y,e*y+b*w+c*x-a*z,e*z+c*w+a*y-b*x,e*w-a*x-b*y-c*z]);q/=np.linalg.norm(q)
    samplers.append(dict(input=times,output=acc([q,q],'VEC4'),interpolation='LINEAR'));channels.append(dict(sampler=len(samplers)-1,target=dict(node=i,path='rotation')))
d.setdefault('animations',[]).append(dict(name='Neutral A-pose',samplers=samplers,channels=channels))
meta=d['extensions']['VRMC_vrm']['meta'];meta.update(name='Riruru - Nocturne',version='2.1');meta.pop('thumbnailImage',None)
d['buffers'][0]['byteLength']=len(buf);buf.extend(bytes(-len(buf)%4));js=json.dumps(d,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
out=root/'client/models/riruru-nocturne.vrm';out.write_bytes(struct.pack('<4sIIII',b'glTF',2,28+len(js)+len(buf),len(js),0x4e4f534a)+js+struct.pack('<II',len(buf),0x004e4942)+buf)
print('Generated',out,len(d['meshes']),'meshes',out.stat().st_size,'bytes')

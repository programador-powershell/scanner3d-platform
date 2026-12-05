from pathlib import Path
import bpy,numpy as np,math,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
p=Path(__file__).resolve().parent
s=bpy.context.scene
rig=s.objects['Alice.Shared.Rig'];mode=rig.data.pose_position
rig.data.pose_position='REST';bpy.context.view_layer.update()
collar=s.objects['Coelho | Gargantilha Foto 04']
name='Coelho | Correntes e duas gotas da gargantilha Foto 04'
assert name not in s.objects
mesh=collar.data
cv=np.array([collar.matrix_world@v.co for v in mesh.vertices])
gemids={i for f in mesh.polygons if f.material_index==3 for i in f.vertices}
gem=cv[list(gemids)];center=(gem.max(0)+gem.min(0))/2
def skin_tree(o):
    v=np.array([o.matrix_world@q.co for q in o.data.vertices])
    o.data.calc_loop_triangles()
    tri=np.array([t.vertices[:] for t in o.data.loop_triangles])
    return BVHTree.FromPolygons(v.tolist(),tri.tolist(),all_triangles=True),v,tri
body=s.objects['Alice.Shared.Body'];bodytree,bv,bt=skin_tree(body)
suit=skin_tree(s.objects['Alice.Shared.NeutralSuit'])[0]
def surface(x,z):
    ys=[]
    for tree in (bodytree,suit):
        hit=tree.ray_cast(Vector((x,-.35,z)),Vector((0,1,0)),.6)[0]
        if hit is not None:ys.append(hit.y)
    assert ys,(x,z)
    return min(ys)
def unit(v):return v/np.linalg.norm(v)
vertices=[];faces=[];materials=[];samples=[];uvs=[]
def add(pts,fs,mat,sample,uv):
    start=len(vertices);vertices.extend(pts)
    samples.extend([sample]*len(pts))
    for f in fs:
        faces.append([i+start for i in f]);materials.append(mat)
        uvs.append([uv[i] for i in f])
def loop(at,tangent,wide,length,width,wire,mat=0):
    a=unit(tangent);b=unit(wide-a*np.dot(wide,a));normal=unit(np.cross(a,b))
    pts=[];uv=[];fs=[]
    for i in range(16):
        t=2*np.pi*i/16;edge=length*np.cos(t)*a+width*np.sin(t)*b
        outside=unit(np.cos(t)*a/length+np.sin(t)*b/width)
        for j in range(6):
            v=2*np.pi*j/6
            pts.append(at+edge+wire*(outside*np.cos(v)+normal*np.sin(v)))
            uv.append((i/16,j/6));fs.append([i*6+j,((i+1)%16)*6+j,((i+1)%16)*6+(j+1)%6,i*6+(j+1)%6])
    add(pts,fs,mat,at,uv)
def chain(a,b,sag):
    ts=np.linspace(0,1,121)
    path=np.outer(1-ts,a)+np.outer(ts,b)
    path[:,2]-=sag*4*ts*(1-ts)
    for i,(x,y,z) in enumerate(path):
        path[i,1]=min(y,surface(x,z)-.0032)
    dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    count=max(3,round(dist[-1]/.0033))
    pts=np.stack([np.interp(np.linspace(0,dist[-1],count+1),dist,col) for col in path.T],axis=1)
    for i in range(count):
        axis=unit(pts[i+1]-pts[i])
        outward=np.array([0.,-1.,0.]);lat=unit(np.cross(outward,axis))
        cross=math.cos(.63)*lat+(-1)**i*math.sin(.63)*outward
        loop((pts[i]+pts[i+1])/2,axis,cross,dist[-1]/count*.70,.00115,.00034)
def drop(c,rx,rz):
    pts=[];uv=[];fs=[]
    # Kite-shaped girdle with bevel and low faceted table.
    outline=np.array([[0,1],[.60,.36],[1,-.1],[.55,-.45],[0,-1],[-.55,-.45],[-1,-.1],[-.60,.36]])
    for scale,y in [(1,.0003),(.88,-.0011),(.40,-.0030)]:
        for x,z in outline:
            pts.append(c+[rx*x*scale,y,rz*z*scale]);uv.append((.5+x*.5,.5+z*.5))
    for r in range(2):
        for i in range(8):
            a=r*8+i;b=r*8+(i+1)%8
            fs.extend([[a,b,b+8],[a,b+8,a+8]])
    fs.extend([list(range(16,24)),list(range(8))[::-1]])
    add(pts,fs,2,c,uv)
    # Four continuous gold rails meeting at the points of the setting.
    points=[c+np.array([x*rx*1.07,0,z*rz*1.05]) for x,z in outline]
    rails=[];rings=[]
    for i,q in enumerate(points):
        d=unit(points[(i+1)%8]-points[(i-1)%8])
        n=unit(np.cross([0,-1,0],d))
        for j in range(6):
            t=2*np.pi*j/6;rails.append(q+.00065*(n*np.cos(t)+np.array([0,-1,0])*np.sin(t)))
            rings.append([6*i+j,6*((i+1)%8)+j,6*((i+1)%8)+(j+1)%6,6*i+(j+1)%6])
    add(rails,rings,1,c,[(i//6/8,i%6/6) for i in range(48)])
def frontal(x,z):return np.array([x,surface(x,z)-.0048,z])
def anchor(angle):
    j=round(angle*112/360)%112
    return cv[j].copy()
main=frontal(center[0],center[2]-.044)
tip=frontal(center[0],main[2]-.031)
attachments=[]
for sign in (-1,1):
    inner=anchor(22*sign);outer=anchor(61*sign)
    side=frontal(center[0]+sign*.050,center[2]-.027)
    edge=main+np.array([sign*.0057,0,0])
    for a,b,sag in [(inner,edge,.009),(outer,side,.006),(inner,side,.012)]:
        chain(a,b,sag)
    attachments.extend([inner.tolist(),outer.tolist()])
drop(main,.0062,.010);drop(tip,.0042,.007)
chain(main+[0,0,-.010],tip+[0,0,.007],0)
me=bpy.data.meshes.new(name);me.from_pydata(vertices,[],faces);me.update()
obj=bpy.data.objects.new(name,me);collar.users_collection[0].objects.link(obj)
for i in [1,2,3]:me.materials.append(mesh.materials[i])
uv=me.uv_layers.new(name='Elos e gotas')
for f,mat,coords in zip(me.polygons,materials,uvs):
    f.material_index=mat;f.use_smooth=mat!=2
    for li,v in zip(f.loop_indices,coords):uv.data[li].uv=v
cache={}
for vert,sample in zip(me.vertices,samples):
    key=tuple(sample)
    if key not in cache:
        hit,_,face,_=bodytree.find_nearest(Vector(sample))
        ids=bt[face];a,b,c=bv[ids];h,k=np.linalg.lstsq(np.array([b-a,c-a]).T,np.asarray(hit)-a,rcond=None)[0]
        coeff=np.clip([1-h-k,h,k],0,1);vals={}
        for idx,scale in zip(ids,coeff/coeff.sum()):
            for entry in body.data.vertices[int(idx)].groups:
                bone=body.vertex_groups[entry.group].name
                if bone in rig.data.bones:vals[bone]=vals.get(bone,0)+entry.weight*scale
        w=sorted(vals.items(),key=lambda q:-q[1])[:4];total=sum(val for _,val in w);assert total
        cache[key]=[(bone,val/total) for bone,val in w if val]
    for bone,val in cache[key]:
        (obj.vertex_groups.get(bone) or obj.vertex_groups.new(name=bone)).add([vert.index],val,'REPLACE')
obj.parent=rig;obj.matrix_parent_inverse=rig.matrix_world.inverted()
obj.modifiers.new('Rig da Alice','ARMATURE').object=rig
rig.data.pose_position=mode;bpy.context.view_layer.update()
print('Malha',len(vertices),len(faces),'apoios',attachments,flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(p/'Coelho_gargantilha_correntes_e_gotas_Foto04_REVISAO.blend'),compress=True)

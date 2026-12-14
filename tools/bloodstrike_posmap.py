"""Blender step for tools/bloodstrike_retouch.py: bake a per-texel 3D position map.
  blender -b -P tools/bloodstrike_posmap.py -- model.glb <out_prefix> 2048
"""
import bpy, sys, numpy as np
a=sys.argv[sys.argv.index("--")+1:]; glb,out=a[0],a[1]; S=int(a[2]) if len(a)>2 else 2048
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb)
ob=[o for o in bpy.context.scene.objects if o.type=='MESH']
bpy.ops.object.select_all(action='DESELECT')
for o in ob: o.select_set(True)
bpy.context.view_layer.objects.active=ob[0]
if len(ob)>1: bpy.ops.object.join()
o=bpy.context.view_layer.objects.active; me=o.data; M=o.matrix_world
uv=me.uv_layers.active.data
pos=np.zeros((S,S,3),np.float32); nrm=np.zeros((S,S,3),np.float32); valid=np.zeros((S,S),bool)
for p in me.polygons:
    L=list(p.loop_indices)
    if len(L)!=3: continue
    P=np.array([(M@me.vertices[me.loops[l].vertex_index].co)[:] for l in L],np.float32)
    N=np.array([(M.to_3x3()@me.vertices[me.loops[l].vertex_index].normal)[:] for l in L],np.float32)
    T=np.array([(uv[l].uv[0]*S,(1-uv[l].uv[1])*S) for l in L],np.float32)
    x0,y0=np.floor(T.min(0)).astype(int); x1,y1=np.ceil(T.max(0)).astype(int)
    x0=max(x0,0);y0=max(y0,0);x1=min(x1+1,S);y1=min(y1+1,S)
    if x1<=x0 or y1<=y0: continue
    gx,gy=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5)
    a_,b_,c_=T; d=(b_[1]-c_[1])*(a_[0]-c_[0])+(c_[0]-b_[0])*(a_[1]-c_[1])
    if abs(d)<1e-9: continue
    w1=((b_[1]-c_[1])*(gx-c_[0])+(c_[0]-b_[0])*(gy-c_[1]))/d
    w2=((c_[1]-a_[1])*(gx-c_[0])+(a_[0]-c_[0])*(gy-c_[1]))/d
    w3=1-w1-w2; ins=(w1>=-.03)&(w2>=-.03)&(w3>=-.03)
    sl=(slice(y0,y1),slice(x0,x1))
    pp=w1[...,None]*P[0]+w2[...,None]*P[1]+w3[...,None]*P[2]
    nn=w1[...,None]*N[0]+w2[...,None]*N[1]+w3[...,None]*N[2]
    pos[sl][ins]=pp[ins]; nrm[sl][ins]=nn[ins]; valid[sl]|=ins
np.save(out+"_pos.npy",pos); np.save(out+"_nrm.npy",nrm); np.save(out+"_valid.npy",valid)
print("valid frac",valid.mean().round(3),"pos min",pos[valid].min(0).round(3),"max",pos[valid].max(0).round(3))

# dumps avatars and animations to npz: world matrices only, in metres, z up
import bpy,sys,os,glob,numpy as np
S=os.environ['S']; os.makedirs(S+'/npz',exist_ok=True)
def nm(b): return b.split(' ',1)[1] if ' ' in b else b
def load(f):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps=30
    bpy.ops.import_scene.fbx(filepath=f); return next(o for o in bpy.data.objects if o.type=='ARMATURE')
if sys.argv[-1]=='ava':
    for f in sorted(glob.glob(S+'/rb/src/**/*.fbx',recursive=True)):
        name=os.path.basename(f)[:-4]
        if os.path.exists(S+'/npz/a_'+name+'.npz'): continue       # done before
        A=load(f); names=[nm(b.name) for b in A.data.bones]; par=[names.index(nm(b.parent.name)) if b.parent else -1 for b in A.data.bones]
        # rest = bind pose (armature modifier): mesh in rest pose
        W=np.array([np.array(A.matrix_world@b.matrix_local) for b in A.data.bones])
        P=np.array([np.array(A.matrix_world@A.pose.bones[b.name].matrix) for b in A.data.bones])
        o=next(o for o in bpy.data.objects if o.type=='MESH'); m=o.data; M=np.array(o.matrix_world); m.calc_loop_triangles()
        n=len(m.vertices); co=np.zeros(n*3,'f4'); m.vertices.foreach_get('co',co); co=co.reshape(-1,3)@M[:3,:3].T+M[:3,3]
        T=len(m.loop_triangles); tl=np.zeros(T*3,'i4'); m.loop_triangles.foreach_get('loops',tl); tm=np.zeros(T,'i4'); m.loop_triangles.foreach_get('material_index',tm)
        lv=np.zeros(len(m.loops),'i4'); m.loops.foreach_get('vertex_index',lv); uv=np.zeros(len(m.loops)*2,'f4'); m.uv_layers[0].data.foreach_get('uv',uv); uv=uv.reshape(-1,2)
        cn=np.zeros(len(m.loops)*3,'f4'); m.corner_normals.foreach_get('vector',cn); cn=cn.reshape(-1,3)@np.linalg.inv(M[:3,:3])
        vg=[names.index(nm(g.name)) if nm(g.name) in names else -1 for g in o.vertex_groups]; bi=np.zeros((n,8),'i4')-1; bw=np.zeros((n,8),'f4')
        for v in m.vertices:
            g=sorted(((e.weight,vg[e.group]) for e in v.groups if vg[e.group]>=0 and e.weight>0),reverse=True)[:8]
            for k,(w,b) in enumerate(g): bi[v.index,k]=b; bw[v.index,k]=w
        np.savez(S+'/npz/a_'+name+'.npz',names=names,par=par,rest=W,pose=P,co=co,tri=lv[tl].reshape(-1,3),uv=uv[tl].reshape(-1,3,2),nor=cn[tl].reshape(-1,3,3),mat=tm,mats=[s.name for s in o.material_slots],bi=bi,bw=bw); print('AVA',name,n,T,co.min(0).round(3),co.max(0).round(3))
else:
    for f in sorted(glob.glob(S+'/rb/anim/*.fbx')):
        name=os.path.basename(f)[:-4]
        if os.path.exists(S+'/npz/m_'+name+'.npz'): continue
        A=load(f); names=[nm(b.name) for b in A.data.bones]; act=[a for a in bpy.data.actions if a.name.startswith('Bip01|')][0]; r=act.frame_range; keep=[k for k,b in enumerate(names) if 'Nub' not in b]; par=[names.index(nm(b.parent.name)) if b.parent else -1 for b in A.data.bones]
        sc=bpy.context.scene; out=[]; H=bpy.data.objects.get('MotionExtractionHelper'); hh=[]; RR=[]
        for fr in range(int(r[0]),int(r[1])+1):
            sc.frame_set(fr); MW=A.matrix_world.copy(); out.append([np.array(MW@A.pose.bones[k].matrix) for k in range(len(names)) if k in keep]); RR.append(np.array(MW)); hh.append(np.array(H.matrix_world) if H else np.eye(4))
        rest=np.array([np.array(A.matrix_world@b.matrix_local) for b in A.data.bones])[keep]; np.savez_compressed(S+'/npz/m_'+name+'.npz',names=[names[k] for k in keep],anim=np.array(out,'f4'),root=np.array(RR,'f4'),help=np.array(hh,'f4'),rest=rest); print('ANIM',name,len(out),np.array(out)[0,0,:3,3].round(3),np.array(out)[-1,0,:3,3].round(3),np.array(hh)[-1][:3,3].round(3))

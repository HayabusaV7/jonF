"""Cuts a character six ways and checks that every piece is closed.   python test_cut.py <character.npz>      needs bpy"""
import bpy, sys, os, time, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H,os.path.join(H,"..","mouse"),os.path.join(H,"..","brawler")]
import mouse_blender as mb, brawler_motion as mm, slicer as S, character as C
from mathutils.geometry import delaunay_2d_cdt as cdt
F = sys.argv[1]; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; r, _ = mb.build(F,sc,0,False); mm.apply(r,"Brawler"); sc.frame_set(20); bpy.context.view_layer.update()
D, M = C.load(F); P, sk, names = C.posed(D,M,r); limb = lambda *k: [names.index(n) for n in names if any(n.startswith(a) for a in k)]; bad = 0
def bone(n): b = r.pose.bones[n]; return np.array(r.matrix_world@b.head), np.array(r.matrix_world@b.tail)
z = bone("Neck")[0][2]/1.29                              # cut heights follow her size
for name, co, no, only in (("waist",(0,0,.96*z),(0,0,1),None),("diagonal",(0,0,1.02*z),(.55,0,1),None),("neck",(0,0,1.305*z),(0,0,1),limb("Head","Neck")),("down the middle",(.004,0,1),(1,0,.02),None),("arm","RightArm",0,limb("RightArm","RightForeArm","RightHand")),("leg","LeftUpLeg",0,limb("LeftUpLeg","LeftLeg","LeftFoot","LeftToe"))):
    t = time.time(); Q = S.detach(P,*bone(co),sk,cdt,only) if isinstance(co,str) else S.cut(P,co,no,sk,cdt,only); t = time.time()-t; op = [S.open_edges(c)[0] for c in Q]; ok = len(Q) > 1 and max(op) == 0; bad += not ok
    print("ok " if ok else "BAD",name.ljust(16),len(Q),"pieces, open edges",op,"%.0f ms" % (t*1000),flush=True)
raise SystemExit(bad)

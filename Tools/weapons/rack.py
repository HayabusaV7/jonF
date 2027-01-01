"""A wooden frame for cloth tests, 1.5 m wide. The cloth hangs from six iron hooks 196 cm over the floor.  python rack.py <out folder> <folder with the world textures> [shots]"""
import bpy, sys, os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import look as K; from look import Mesh, R
out, TEX = [os.path.abspath(a) for a in sys.argv[1:3]]; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; P = []
M = Mesh(3)
for s in (1,-1): M.board((2.14,.085,.085),(s*.76,0,1.07),R("Y",-90),bev=.010,wob=.004); M.board((.74,.11,.07),(s*.76,0,.035),R("Z",90),bev=.010,wob=.004); [M.board((.50,.055,.055),(s*.76,q*.17,.24),R("Z",90*q)@R("Y",52),bev=.008,wob=.002) for q in (1,-1)]; M.board((.34,.05,.05),(s*.63,0,1.97),R("Y",s*45),bev=.008,wob=.002)
M.board((1.72,.075,.085),(0,0,2.10),bev=.012,wob=.004); P.append(K.obj("SM_Cloth_Rack_Frame",M.build("SM_Cloth_Rack_Frame"),"Oak",TEX))
M = Mesh(4)
for i in range(6): x = (-.65+.26*i); M.rod([(x,0,2.06),(x,0,2.005),(x,.012,1.985),(x,.010,1.962),(x,-.004,1.956),(x,-.012,1.968)],.0042,6,tint=.6,smooth=False)
P.append(K.obj("SM_Cloth_Rack_Hooks",M.build("SM_Cloth_Rack_Hooks"),"Dark_Steel",TEX)); [print(o.name,"open edges",K.closed(o.data)) for o in P]; K.export(P,os.path.join(out,"fbx")); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out,"Cloth_Rack.blend"),check_existing=False)
if "shots" in sys.argv: cam = K.stage(sc,24,(700,800)); K.shot(sc,cam,(1.6,-3.6,1.5),(0,0,1.05),os.path.join(out,"rack.png"),40)

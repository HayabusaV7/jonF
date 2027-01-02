"""Brings the characters and props into Unreal, makes the cartoon materials and builds the test level. Run inside the editor:
UnrealEditor.exe JonF.uproject -ExecutePythonScript="import_unreal.py <folder with fbx and props>" """
import unreal, sys, os, json, shutil, traceback, math
SRC = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("JONF_SRC",""); LOG = open(os.path.join(SRC,"import_log.txt"),"w")
def say(*a): t = " ".join(str(x) for x in a); LOG.write(t+"\n"); LOG.flush(); unreal.log("JonF "+t)
DATA = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()),"JonF","Data"); os.makedirs(DATA,exist_ok=True)
AT = unreal.AssetToolsHelpers.get_asset_tools(); EA = unreal.EditorAssetLibrary; ME = unreal.MaterialEditingLibrary; G = "/Game/JonF"
class _Assets:                                              # same calls, but a save that fails is written to the log. It fails when Unreal is open somewhere else
    def __getattr__(s, n): return getattr(unreal.EditorAssetLibrary,n)
    def save_loaded_asset(s, a, *k): ok = unreal.EditorAssetLibrary.save_loaded_asset(a,*k); ok or say("NOT SAVED",a.get_path_name()); return ok
EA = _Assets()
def fetch(path, dest, opts=None, name=None):
    t = unreal.AssetImportTask(); t.filename = path; t.destination_path = dest; t.automated = True; t.replace_existing = True; t.replace_existing_settings = True; t.save = True
    if name: t.destination_name = name
    if opts: t.options = opts
    AT.import_asset_tasks([t]); return [str(p) for p in t.get_editor_property("imported_object_paths")]
def mat(name, folder=G+"/Materials"):
    p = f"{folder}/{name}"
    if EA.does_asset_exist(p): m = EA.load_asset(p); ME.delete_all_material_expressions(m); return m
    return AT.create_asset(name,folder,unreal.Material,unreal.MaterialFactoryNew())
X = lambda m, c, x, y, **k: (lambda e: ([e.set_editor_property(a,b) for a, b in k.items()],e)[1])(ME.create_material_expression(m,c,x,y))
def custom(m, x, y, code, ins, out=unreal.CustomMaterialOutputType.CMOT_FLOAT3, desc="JonF"):
    e = X(m,unreal.MaterialExpressionCustom,x,y,code=code,output_type=out,description=desc); L = []
    for n in ins: c = unreal.CustomInput(); c.set_editor_property("input_name",n); L.append(c)
    e.set_editor_property("inputs",L)
    for n, (s, pin) in ins.items(): ME.connect_material_expressions(s,pin,e,n)
    return e
scalar = lambda m, n, v, x, y: X(m,unreal.MaterialExpressionScalarParameter,x,y,parameter_name=n,default_value=v)
vector = lambda m, n, v, x, y: X(m,unreal.MaterialExpressionVectorParameter,x,y,parameter_name=n,default_value=unreal.LinearColor(*v))
lin = lambda h: [((int(h[i:i+2],16)/255+.055)/1.055)**2.4 if int(h[i:i+2],16) > 10 else int(h[i:i+2],16)/255/12.92 for i in (0,2,4)]
f3 = lambda h: "float3(%.4f,%.4f,%.4f)" % tuple(lin(h)); LIGHT = "normalize(float3(.82,.36,.46))"          # the same light as in Blender for a woman who faces +X
# ------------------------------------------------------------------ soft areas: up to three recent hits, each a dent that springs back and ripples outward
# The dent has a low rim around it, because flesh that is pressed in comes up next to the touch. G^4*4/3-G/3 holds exactly as much above the skin as below it.
# Several hits add up with a smooth limit of 8 cm. Both ideas are from OpenOPPAI by NyxYujin, see Docs/CREDITS.md. JfSoft moves the whole part, this is only the surface.
WAVE = """float3 U=float3(0,0,0); float3 At[3]={A0.xyz,A1.xyz,A2.xyz}; float T0[3]={A0.w,A1.w,A2.w}; float4 Pu[3]={P0,P1,P2};
for(int i=0;i<3;i++){ float t=Now-T0[i]; if(t<=0||t>1.7) continue; float d=length(P-At[i]); float R=max(Pu[i].w,1); float a=0;
 if(t<.055){ float G=exp(-d*d/(R*R*2.2)); float G4=G*G; G4*=G4; a=sin(3.14159*t/.055)*(1.3333*G4-.3333*G); }
 float s=t-.045-d/260; if(s>0) a-=.50*sin(27.6*s)*exp(-4.4*s)*exp(-d*d/(R*R*3.2));
 U+=Pu[i].xyz*a*lerp(.10,1,saturate(Soft*1.15)); }
float Len=length(U); if(Len>.01) U*=8*tanh(Len/8)/Len;
"""
# ------------------------------------------------------------------ something flat that presses on her, such as a wall. WallAt: a point on it, and over how many cm things get squeezed (0 is off). WallWay: the way it pushes, and half its height
# Everything behind the wall is squeezed in front of it. What was on top stays on top, so clothes never sink into skin. AJfFighter::SetWall also presses the soft parts, so they get wider
# Inside: how far a layer stays behind the ones over it while pressed, in cm: skin furthest, then underwear (WallUnder holds its part numbers, first to last, twice)
WALL = "if(WA.w>0){ float ws=-dot(P+U-WA.xyz,WN.xyz); if(ws>-WA.w) U+=WN.xyz*(ws+WA.w*exp(-(ws+WA.w)/WA.w)+saturate((ws+WA.w)/WA.w)*(INSIDE+((hp>=WU.x&&hp<=WU.y)||(hp>=WU.z&&hp<=WU.w)?.22:0)))*smoothstep(WN.w,WN.w-7,abs(P.z-WA.z)); }\n"
FLAT = "if(WA.w>0){ float ws=-dot(P-WA.xyz,WN.xyz); if(ws>-WA.w&&abs(P.z-WA.z)<WN.w-3){ float wk=saturate(-ws/WA.w), wa=saturate(-2*dot(R,WN.xyz)); R=normalize(lerp(R,-WN.xyz,(1-wk)*wa*.96)); } }"
# ------------------------------------------------------------------ clothes that were cut are drawn by AJfGarment, so the body itself must stop drawing them. One bit per part, 22 bits in every number
HIDE = "int hp=(int)floor(Q.x*256); if(hp>=0&&hp<264){ float4 hb=hp<88?HA:(hp<176?HB:HC); int hk=hp%88; if((((int)hb[hk/22])>>(hk%22))&1) return float3(0,0,-100000); }\n"
NEAR = "(Q.x>=4&&Q.x<8?normalize(Eye-P)*2.2:float3(0,0,0))"               # clothes that hang loose are drawn 2 cm closer, so what is under them does not poke through
def hide(m, x, y): d = {n: (vector(m,p,(0,0,0,0),x,y+i*160),"RGBA") for i, (n, p) in enumerate((("HA","HideA"),("HB","HideB"),("HC","HideC")))}; d["Q"] = (X(m,unreal.MaterialExpressionTextureCoordinate,x,y-100,coordinate_index=1),""); return d
def hits(m, x, y):
    ins = {}
    for i in range(3): ins[f"A{i}"] = (vector(m,f"HitAt{i}",(0,0,0,-99),x,y+i*180),"RGBA") ; ins[f"P{i}"] = (vector(m,f"HitPush{i}",(0,0,0,1),x-260,y+i*180),"RGBA")
    ins["WA"] = (vector(m,"WallAt",(0,0,0,0),x-520,y),"RGBA"); ins["WN"] = (vector(m,"WallWay",(1,0,0,0),x-520,y+180),"RGBA"); ins["WU"] = (vector(m,"WallUnder",(-1,-2,-1,-2),x-520,y+360),"RGBA")
    ins["Now"] = (X(m,unreal.MaterialExpressionTime,x,y-120),""); uv = X(m,unreal.MaterialExpressionTextureCoordinate,x-260,y-220,coordinate_index=1); ins["Soft"] = (X(m,unreal.MaterialExpressionComponentMask,x-120,y-220,r=False,g=True,b=False,a=False),""); ME.connect_material_expressions(uv,"",ins["Soft"][0],""); return ins
def common(m, masked, two=False):
    m.set_editor_property("shading_model",unreal.MaterialShadingModel.MSM_UNLIT); m.set_editor_property("blend_mode",unreal.BlendMode.BLEND_MASKED if masked else unreal.BlendMode.BLEND_OPAQUE); m.set_editor_property("two_sided",two)
    for u in (unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH,unreal.MaterialUsage.MATUSAGE_MORPH_TARGETS): ME.set_material_usage(m,u)
# ------------------------------------------------------------------ faces: every face is a cell on T_<Name>_Faces, see Tools/shared/expressions.py. JfFace picks the cells and moves the irises
# FaceEyes: cells of the skin picture, the lids, the iris and the mouth. FaceLook: how far her left (xy) and right (zw) iris has moved, in cells. FaceIris: part numbers of both irises and of the lids, and where the mouth starts
CELL = "float2 cs=float2(FG.x,FG.y); float2 sh=FS.xy; float e=FS.z; struct C_{float2 At(float n,float2 u,float2 cs,float2 sh,float cols,float e){ float c=round(n); return (float2(fmod(c,cols),floor(c/cols))*cs+clamp(u*cs,e,cs-e))/sh; }}; C_ k; float2 u=frac(A); float part=floor(frac(Q.x)*256);"
def face_cells(m, uv0, masked):
    q = X(m,unreal.MaterialExpressionTextureCoordinate,-1500,300,coordinate_index=1); v = {n: (vector(m,p,d,-1500,400+i*170),"RGBA") for i, (n, p, d) in enumerate((("FE","FaceEyes",(0,0,0,0)),("FL","FaceLook",(0,0,0,0)),("FI","FaceIris",(-1,-1,-1,.7)),("FG","FaceGrid",(120,170,17,0)),("FS","FaceSheet",(2048,1024,.02,0))))}; v["A"] = uv0; v["Q"] = (q,"")
    white = unreal.load_asset("/Engine/EngineResources/WhiteSquareTexture")
    def shot(code, y, d):
        at = custom(m,-1200,y,CELL+code,v,unreal.CustomMaterialOutputType.CMOT_FLOAT2,d); t = X(m,unreal.MaterialExpressionTextureSampleParameter2D,-900,y,parameter_name="Faces",sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR,texture=white); ME.connect_material_expressions(at,"",t,"UVs"); return t
    if not masked: return shot("return k.At(u.y>FI.w?FE.w:FE.x,u,cs,sh,FG.z,e);",300,"Eyes above, mouth below"), None, v
    return shot("bool l=part==round(FI.x), r=part==round(FI.y); float2 g=l?FL.xy:FL.zw; return (l||r)?k.At(FE.z,clamp(u-float2(g.x,-g.y),0,1),cs,sh,FG.z,e):k.At(FE.y,u,cs,sh,FG.z,e);",300,"Lids, or an iris that has moved"), shot("return k.At(FE.x,u,cs,sh,FG.z,e);",560,"Where the eye is open"), v
def lamp(m, x, y):
    """The light that falls on her: where it comes from, its color, and the color of the shade. AJfRoom sets these from the lamps around her. Without a room it is the daylight of the test yard."""
    return {"Way":(vector(m,"KeyWay",(.82,.36,.46,0),x,y),"RGBA"),"Key":(vector(m,"KeyTint",(1,1,1,1),x,y+180),"RGBA"),"Fill":(vector(m,"FillTint",(1,1,1,1),x,y+360),"RGBA")}
# ------------------------------------------------------------------ blood on her: up to six wounds, each a place with a size (WetAt. Less than zero: a cut face with its edge, where blood runs down that far) and a turn (WetTurn: x points out of her, z up). AJfFighter::LiveBlood moves them along with her
# Hard edges with a dark rim, like everything else that is drawn here. 0: dry, 1: blood, 2: the rim
WET = """struct W_{ float R(float n){ return frac(sin(n*12.9898)*43758.5453); }
float One(float3 P,float4 A,float4 Q,float i){ if(abs(A.w)<.1) return 0; float3 d=P-A.xyz; if(dot(d,d)>max(A.w*A.w*16,1200)) return 0; float3 q=-Q.xyz; float3 l=d+2*cross(q,cross(q,d)+Q.w*d); float S=abs(A.w);
 if(A.w<0){ float u=-l.x, r=length(l.yz); if(u<-1.5||r>min(25,S*1.75+2)) return 0; float a=atan2(l.z,l.y), c=floor(a*2.2282), f=abs(frac(a*2.2282)-.5)*.4488*r, h=R(c+i*17.3), len=S*(.2+.9*h*h), n=S*(.17+.06*sin(a*3+i)+.04*sin(a*7+i*2))-u; n=max(n,min(r*.155*(.45+.55*h)*(1-.4*saturate(u/max(len,.1)))-f,(len-u)*.6)); return n<0?0:n<.22?2:1; }
 float a=atan2(l.z,l.y), e=S*(1+.15*sin(a*3+i*2.1)+.10*sin(a*7+i*4.7)+.07*sin(a*13+i)), n=e-length(l*float3(.8,1,1));
 if(abs(l.x)<S*1.3+2&&l.z<0){ float w=max(S*.36,.9), c=round(l.y/w), h=R(c+i*17.3), len=S*(1.1+2.1*h)*step(.25,h)*step(abs(c*w),S*.95), t=w*(.14+.20*h); n=max(n,min(t*(1-.35*saturate(-l.z/max(len,.1)))-abs(l.y-c*w-.3*sin(l.z*.5+c)),(len+l.z)*.6)); }
 float g=max(S*.34,.8); float2 k=floor(l.yz/g), f=(frac(l.yz/g)-.5)*g; float h2=R(k.x*7.1+k.y*31.7+i*3.3); if(h2>.72&&length(l)<S*2.3) n=max(n,g*.42*(h2-.62)*2.2-length(f));
 return n<0?0:n<min(.22,S*.07)?2:1; }}; W_ w; float o=0; float4 At[6]={B0,B1,B2,B3,B4,B5}; float4 Tu[6]={T0,T1,T2,T3,T4,T5}; for(int i=0;i<6;i++){ float v=w.One(P,At[i],Tu[i],i); o=(o==1||v==1)?1:max(o,v); } return o;"""
def wet(m, pos, x, y):
    ins = {"P":(pos,"")}
    for i in range(6): ins[f"B{i}"] = (vector(m,f"WetAt{i}",(0,0,0,0),x,y+i*180),"RGBA"); ins[f"T{i}"] = (vector(m,f"WetTurn{i}",(0,0,0,1),x-260,y+i*180),"RGBA")
    return custom(m,x+300,y,WET,ins,unreal.CustomMaterialOutputType.CMOT_FLOAT1,"Blood on her")
def stain():
    """Blood on floors, walls and furniture, painted on by AJfGore. Kind 0: a splat with drops around it. 1: runs down a wall. 2: a pool. Long and Wide turn a place in the world into a place in the stain, At is its middle."""
    m = mat("M_JF_Blood_Stain"); m.set_editor_property("material_domain",unreal.MaterialDomain.MD_DEFERRED_DECAL); m.set_editor_property("blend_mode",unreal.BlendMode.BLEND_TRANSLUCENT); m.set_editor_property("shading_model",unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    ins = {"P":(X(m,unreal.MaterialExpressionWorldPosition,-900,0),""),"At":(vector(m,"At",(0,0,0,0),-900,120),"RGBA"),"L":(vector(m,"Long",(.05,0,0,0),-900,300),"RGBA"),"W":(vector(m,"Wide",(0,.05,0,0),-900,480),"RGBA")}
    for i, (n, v) in enumerate((("Seed",0),("Kind",0),("Cm",20),("Grow",1),("Run",1))): ins[n] = (scalar(m,n,v,-900,660+i*90),"")
    n = custom(m,-420,0,"""struct S_{ float R(float n){ return frac(sin(n*12.9898)*43758.5453); } float Blob(float2 p,float r,float s,float k){ float a=atan2(p.y,p.x); return r*(1+k*(.16*sin(a*3+s)+.11*sin(a*5+s*2.3)+.10*sin(a*9+s*1.7)+.06*sin(a*17+s*3.1)))-length(p); }}; S_ k; float3 d=P-At.xyz; float2 p=float2(dot(d,L.xyz),dot(d,W.xyz)); int kind=round(Kind); float n;
if(kind==2){ n=max(k.Blob(p,.72*Grow,Seed,.75),max(k.Blob(p-float2(.30,.18)*Grow*sin(Seed),.42*Grow,Seed+4,.7),k.Blob(p+float2(.22,-.34)*Grow*cos(Seed),.36*Grow,Seed+9,.7))); return n*Cm; }
n=k.Blob(p,(kind==1?.50:.46)*Grow,Seed,1.25);
for(int i=0;i<9;i++){ float h=k.R(Seed+i*3.7), b=k.R(Seed*2+i*9.1), a=(i+h)*.698; float2 q=float2(cos(a),sin(a)); float far=(.52+.40*b)*Grow, t=dot(p,q), side=abs(dot(p,float2(-q.y,q.x))); if(h>.35) n=max(n,min((.055*(1-t/max(far,.01))+.012)-side,min(t,far-t))); n=max(n,(.025+.055*h)*Grow-length(p-q*far)); }
if(kind==1&&p.x>0){ float w=.19, c=round(p.y/w); if(abs(c)<=2){ float h=k.R(c*5.3+Seed*1.9), len=(.55+1.5*h)*Run+.15, t=.030+.030*h, y=p.y-c*w-.02*sin(p.x*7+c*2); if(h>.18){ n=max(n,min(t-abs(y),len-p.x)); n=max(n,t*1.55-length(float2((p.x-len)*.75,y))); } } }
return n*Cm;""",ins,unreal.CustomMaterialOutputType.CMOT_FLOAT1,"How far inside the blood, in cm"); dry = scalar(m,"Dry",0,-420,300); cm = ins["Cm"]
    for code, out, prop, y in ((f"return lerp(N<min(.45,Cm*.03)?{f3('3a0710')}:{f3('8e0f1c')},{f3('3d0a10')},Dry*.75);",unreal.CustomMaterialOutputType.CMOT_FLOAT3,unreal.MaterialProperty.MP_BASE_COLOR,0),("return lerp(.16,.72,Dry);",unreal.CustomMaterialOutputType.CMOT_FLOAT1,unreal.MaterialProperty.MP_ROUGHNESS,120),("return step(0,N)*.97;",unreal.CustomMaterialOutputType.CMOT_FLOAT1,unreal.MaterialProperty.MP_OPACITY,240)):
        ME.connect_material_property(custom(m,-120,y,code,{"N":(n,""),"Dry":(dry,""),"Cm":cm},out),"",prop)
    ME.recompile_material(m); EA.save_loaded_asset(m); return m
# ------------------------------------------------------------------ splits in her skin: up to three, each a line on her (GashAt: middle, half its length. GashWay: along it, how wide it gapes in cm. GashOut: the way out of her, how deep) with a lower lip that hangs (GashHang: where it swings to, how far down it is loose) and a little more (GashMore: how far it has opened 0-1, a number of its own, width of the band of skin that turns into flesh)
# P is a place on her before anything moved it. u along the split, v across it, up is above. AJfFighter::LiveBlood keeps them on her
MELT = "float3 c=floor(P/1.1); return Fade<=0?1:step(Fade*1.02,frac(sin(dot(c,float3(12.9898,78.233,37.719)))*43758.5453));"
GASH = """struct G_{ float R(float n){ return frac(sin(n*12.9898)*43758.5453); }
bool At(float3 P,float3 N,float4 A,float4 W,float4 O,float4 M,out float u,out float v,out float o){ float3 d=P-A.xyz; float3 V=cross(O.xyz,W.xyz); u=dot(d,W.xyz)/max(A.w,.1); v=dot(d,V); o=0; if(A.w<.1||abs(u)>1.25||abs(v)>22||abs(dot(d,O.xyz))>15||dot(N,O.xyz)<-.1) return false; o=W.w*M.x*sqrt(saturate(1-u*u))*(1+.16*sin(u*9+M.y*5)+.10*sin(u*21+M.y*9)); return true; }
float3 Move(float3 P,float3 N,float4 A,float4 W,float4 O,float4 H,float4 M){ float u,v,o; if(!At(P,N,A,W,O,M,u,v,o)||o<.02) return 0; float3 V=cross(O.xyz,W.xyz); float b=max(M.z,.05), a=abs(v), e=sqrt(saturate(1-u*u)); if(a<b) return -O.xyz*O.w*M.x*e*(1-a/b)+V*o*.5*(v/b)*(v>0?.7:1.3); float k=exp(-(a-b)/(v>0?3.2:max(H.w,1))); return V*o*.5*(v>0?.7:-1.3)*k+(v<0?(O.xyz*min(o*.55,O.w*.6)+H.xyz*e)*k:O.xyz*o*.12*k); }
float Look(float3 P,float3 N,float4 A,float4 W,float4 O,float4 M){ float u,v,o; if(!At(P,N,A,W,O,M,u,v,o)) return 0; float b=M.z*min(1,sqrt(saturate(1-u*u))*1.25), a=abs(v+.10*b*sin(u*31+M.y*3)); if(abs(u)<1&&a<b){ float q=a/b; return q>.84?4:q>.62?3:q>.30?2:1; } if(abs(u)<1.04&&a<b+.28) return 5;
 float2 g=float2(-W.z,-cross(O.xyz,W.xyz).z); if(abs(g.y)>.3&&v*g.y>0){ float s=v/g.y, c=(u*A.w-g.x*s)/1.5, k=round(c), h=R(k*3.7+M.y*11); if(abs(k*1.5)<A.w*.95&&h>.30){ float len=(1.5+11*h*h)*min(1,A.w/5)*M.x, t=.22+.30*h; if(s<len&&abs(c-k-.08*sin(s*.9+k))*1.5<t*(1-.35*s/len)) return 5; } } return 0; }}; G_ g; """
def gash(m, x, y):
    return {f"{k}{i}":(vector(m,f"Gash{n}{i}",(0,0,0,0),x-j*220,y+i*180),"RGBA") for i in range(3) for j, (k, n) in enumerate((("A","At"),("W","Way"),("O","Out"),("H","Hang"),("M","More")))}
def toon(slot, s0, s1, a, b, plain, masked=False, two=False):
    m = mat("M_JF_"+slot); common(m,masked,two); tex = X(m,unreal.MaterialExpressionTextureSampleParameter2D,-900,-300,parameter_name="Sheet",sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR); uv = lambda i: (X(m,unreal.MaterialExpressionTextureCoordinate,-1500,-300+i*90,coordinate_index=i),"")
    box = custom(m,-1200,-300,"int p=round(C.x), q=round(C.y), r=round(B.y); float2 at=float2((p>>4)*8,(q>>4)*8), size=float2(((p&15)<<5)|(r>>5),((q&15)<<5)|(r&31)); return (at+clamp(frac(A)*size,S.z,size-S.z))/S.xy;",{"A":uv(0),"B":uv(2),"C":uv(3),"S":(vector(m,"SheetSize",(1024,1024,.02,0),-1500,60),"RGBA")},unreal.CustomMaterialOutputType.CMOT_FLOAT2,"Repeat her texture inside its own box on the sheet"); ME.connect_material_expressions(box,"",tex,"UVs"); rgb = (tex,"RGB")
    if slot in ("Face","Mask"):
        t1, t2, fv = face_cells(m,uv(0),masked); on = scalar(m,"FaceOn",0,-700,300); mix = custom(m,-560,-300,"return On>.5?F:T;",{"T":(tex,"RGB"),"F":(t1,"RGB"),"On":(on,"")},desc="Her usual face, or the one of the moment"); rgb = (mix,"")
    pos = X(m,unreal.MaterialExpressionWorldPosition,-900,100); nor = X(m,unreal.MaterialExpressionVertexNormalWS,-900,0); cam = X(m,unreal.MaterialExpressionCameraVectorWS,-900,200); h = hits(m,-900,500); h["P"] = (pos,"")
    if slot in ("Skin","Face","Mask"): rgb = (custom(m,-420,-860,"return lerp(T,T*Tone.rgb,saturate((T.b-max(T.r,T.g))*9));",{"T":rgb,"Tone":(vector(m,"Tone",(1,1,1,0),-700,-860),"RGBA")},desc="Violet and blue skin keeps its color under warm lamps"),"")
    bl = wet(m,pos,-1500,1500) if slot != "Glow" else None
    if bl: red = custom(m,-420,-520,f"return B>1.5?{f3('3f0812')}:B>.5?{f3('9a1020')}:T;",{"T":rgb,"B":(bl,"")},desc="Her colors, or blood on them"); rgb = (red,"")
    gs = gash(m,-1500,2800) if slot == "Skin" else None
    if gs: still = X(m,unreal.MaterialExpressionWorldPosition,-1500,2600); still.set_editor_property("world_position_shader_offset",unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS); gl = custom(m,-700,2800,GASH+"float o=0;"+"".join(f"o=max(o,g.Look(P,N,A{i},W{i},O{i},M{i}));" for i in range(3))+" return o;",{"P":(still,""),"N":(nor,""),**{k:v for k, v in gs.items() if k[0] != "H"}},unreal.CustomMaterialOutputType.CMOT_FLOAT1,"Open flesh: 1 deep, 2 red, 3 light, 4 fat under the skin, 5 blood"); red2 = custom(m,-420,-620,f"return G>4.5?{f3('9a1020')}:G>3.5?{f3('e9b48a')}:G>2.5?{f3('d8404a')}:G>1.5?{f3('b01c2c')}:G>.5?{f3('5c0a16')}:T;",{"T":rgb,"G":(gl,"")},desc="Her skin, or what is under it"); rgb = (red2,"")
    if slot == "Face": ch = custom(m,-420,-700,"float a=min(length(P-L.xyz),length(P-R.xyz)); float w=max(L.w,.1); float h=step(.42,frac(dot(P,float3(.9,.9,2.2))*1.15)); float k=saturate(Blush)*(a<w*.62?.62:a<w?.36:0)*lerp(.55,1,h*step(a,w*.8)); return lerp(T,T*float3(1.0,.34,.42)+float3(.22,.02,.05),k);",{"T":rgb,"P":(pos,""),"L":(vector(m,"CheekL",(0,0,0,0),-900,-900),"RGBA"),"R":(vector(m,"CheekR",(0,0,0,0),-900,-1080),"RGBA"),"Blush":(scalar(m,"Blush",0,-900,-760),"")},desc="Red cheeks with a few drawn lines"); rgb = (ch,"")
    bend = custom(m,-420,80,"struct F{float3 U(float3 P,float4 A0,float4 A1,float4 A2,float4 P0,float4 P1,float4 P2,float Now,float Soft){"+WAVE+"return U;}}; F f; float e=.6; float3 n=N; float3 u=f.U(P,A0,A1,A2,P0,P1,P2,Now,Soft); float3 X=abs(N.z)<.9?normalize(cross(N,float3(0,0,1))):float3(1,0,0); float3 Y=cross(N,X); float dx=dot(N,f.U(P+X*e,A0,A1,A2,P0,P1,P2,Now,Soft)-u)/e, dy=dot(N,f.U(P+Y*e,A0,A1,A2,P0,P1,P2,Now,Soft)-u)/e; float3 R=normalize(N-X*dx-Y*dy); "+FLAT+" return R;",dict(h,N=(nor,"")),desc="Shade the ripple")
    real = scalar(m,"Real",0,-640,140)                     # 0: only the painted light, as in the test yard. 1: the light and shadows of the room fall on her, and the painted light only keeps the dark side readable. AJfRoom sets it
    col = custom(m,-120,-200,f"float d=dot(normalize(N),normalize(Way.xyz)); float3 s=d<{a}?S0.rgb*Fill.rgb:d<{b}?S1.rgb*lerp(Fill.rgb,Key.rgb,.55):Key.rgb; float3 c=Tex*s; float k=lerp(.34,1,smoothstep(-.55,.95,d))*lerp(.84,1,saturate(dot(normalize(N),V))); return lerp(c,{f3(plain)}*k,Plain)*lerp(1,Self*{2.2 if slot in ('Face','Mask') else 1.},Real);",{"Real":(real,""),"Self":(scalar(m,"Self",.3,-640,220),""),"Tex":rgb,"N":(bend,""),"V":(cam,""),"S0":(vector(m,"ShadeDeep",(*lin(s0),0),-400,-420),"RGBA"),"S1":(vector(m,"ShadeSoft",(*lin(s1),0),-400,-330),"RGBA"),"Plain":(scalar(m,"Plain",0,-400,-100),""),**lamp(m,-640,-420)},desc="Cartoon shading, or plain gray")
    ME.connect_material_property(col,"",unreal.MaterialProperty.MP_EMISSIVE_COLOR); w = custom(m,-420,500,HIDE+WAVE+WALL.replace("INSIDE",".42" if slot=="Skin" else "0.")+((GASH+"".join(f"U+=g.Move(P,GN,A_{i},W{i},O{i},G{i},M{i});" for i in range(3))) if gs else "")+"return U+"+NEAR+";",dict(h,Eye=(X(m,unreal.MaterialExpressionCameraPositionWS,-900,1350),""),**hide(m,-900,1500),**({"GN":(nor,""),**{{"A":"A_","H":"G"}.get(k[0],k[0])+k[1]:v for k, v in gs.items()}} if gs else {})),desc="Dents, ripples and hidden clothes"); ME.connect_material_property(w,"",unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    m.set_editor_property("shading_model",unreal.MaterialShadingModel.MSM_DEFAULT_LIT); m.set_editor_property("tangent_space_normal",False)
    base = custom(m,-120,-420,f"return lerp(Tex,{f3(plain)},Plain)*Real*.9;",{"Tex":rgb,"Real":(real,""),"Plain":(scalar(m,"Plain",0,-400,-500),"")},desc="What the light of the room falls on"); ME.connect_material_property(base,"",unreal.MaterialProperty.MP_BASE_COLOR)
    face = slot in ("Face","Mask"); nn = custom(m,-120,180,"return normalize(lerp(normalize(N),W.xyz,%s));" % (".72*step(.5,length(W.xyz))" if face else "0"),{"N":(bend,""),"W":(vector(m,"FaceWay",(0,0,0,0),-640,300),"RGBA")},desc="A face is lit as one smooth shape"); ME.connect_material_property(nn,"",unreal.MaterialProperty.MP_NORMAL)
    for v, p in ((.38 if slot == "Metal" else .55 if slot == "Hair" else .8,unreal.MaterialProperty.MP_ROUGHNESS),): r = custom(m,-120,260,"return B>.5?.22:%s;" % v,{"B":(custom(m,-300,2700,"return max(B,G);",{"B":(bl,""),"G":(gl,"")},unreal.CustomMaterialOutputType.CMOT_FLOAT1) if gs else bl,"")},unreal.CustomMaterialOutputType.CMOT_FLOAT1,"Blood is wet") if bl else X(m,unreal.MaterialExpressionConstant,-120,260,r=v); ME.connect_material_property(r,"",p)
    sp = custom(m,-120,320,"return Real*%s;" % (lambda q: f"(B>.5?.6:{q})" if bl else q)(".55" if slot == "Metal" else ".28" if slot in ("Hair","Skin") else ".12"),{"Real":(real,""),**({"B":(bl,"")} if bl else {})},unreal.CustomMaterialOutputType.CMOT_FLOAT1); ME.connect_material_property(sp,"",unreal.MaterialProperty.MP_SPECULAR)
    if slot in ("Cloth","Metal","Glow","Hair"): o = custom(m,-120,60,MELT,{"P":(pos,""),"Fade":(scalar(m,"Fade",0,-400,40),"")},unreal.CustomMaterialOutputType.CMOT_FLOAT1,"Things on the floor melt away in small squares. Only used by the _Fade copies"); ME.connect_material_property(o,"",unreal.MaterialProperty.MP_OPACITY_MASK)
    if masked: o = custom(m,-120,60,"float part=floor(frac(Q.x)*256); bool i=part==round(FI.x)||part==round(FI.y); float a=On>.5?(i?F*step(.5,W):F):A; return a*(1-Plain);",{"A":(tex,"A"),"F":(t1,"A"),"W":(t2,"A"),"On":(on,""),"Q":fv["Q"],"FI":fv["FI"],"Plain":(scalar(m,"Plain",0,-400,-20),"")},unreal.CustomMaterialOutputType.CMOT_FLOAT1); ME.connect_material_property(o,"",unreal.MaterialProperty.MP_OPACITY_MASK)
    ME.recompile_material(m); EA.save_loaded_asset(m); return m
def ink():
    m = mat("M_JF_Ink"); common(m,True,True); h = hits(m,-900,500); pos = X(m,unreal.MaterialExpressionWorldPosition,-900,100); h["P"] = (pos,""); uv = X(m,unreal.MaterialExpressionTextureCoordinate,-900,0,coordinate_index=2); cam = X(m,unreal.MaterialExpressionCameraPositionWS,-900,220); nor = X(m,unreal.MaterialExpressionVertexNormalWS,-900,300)
    c = X(m,unreal.MaterialExpressionConstant3Vector,-200,-200,constant=unreal.LinearColor(*lin("1a0c18"))); ME.connect_material_property(c,"",unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    o = custom(m,-200,0,"float3 c=floor(P/1.1); float k=Fade<=0?1:step(Fade*1.02,frac(sin(dot(c,float3(12.9898,78.233,37.719)))*43758.5453)); return (S<0&&L.x>.001)?(1-Plain)*k:0;",{"P":(pos,""),"Fade":(scalar(m,"Fade",0,-500,160),""),"S":(X(m,unreal.MaterialExpressionTwoSidedSign,-500,0),""),"L":(uv,""),"Plain":(scalar(m,"Plain",0,-500,80),"")},unreal.CustomMaterialOutputType.CMOT_FLOAT1,"Only the far side shows, so it reads as a line"); ME.connect_material_property(o,"",unreal.MaterialProperty.MP_OPACITY_MASK)
    w = custom(m,-420,500,HIDE+WAVE+WALL.replace("INSIDE","0.")+"return U+"+NEAR+"+normalize(N)*L.x*(.85+.0034*length(C-P));",dict(h,Eye=(cam,""),N=(nor,""),L=(uv,""),C=(cam,""),**hide(m,-900,1500)),desc="Line width and hidden clothes"); ME.connect_material_property(w,"",unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET); ME.recompile_material(m); EA.save_loaded_asset(m); return m
def cut():
    m = mat("M_JF_Cut"); common(m,True,True); t = X(m,unreal.MaterialExpressionTextureSampleParameter2D,-600,0,parameter_name="Art",sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR); c = custom(m,-200,0,"float g=dot(T,float3(.3,.59,.11)); return lerp(T*Key.rgb,(g*.55+.10).xxx,Plain);",{"T":(t,"RGB"),"Key":(vector(m,"KeyTint",(1,1,1,1),-600,300),"RGBA"),"Plain":(scalar(m,"Plain",0,-500,200),"")}); ME.connect_material_property(c,"",unreal.MaterialProperty.MP_EMISSIVE_COLOR); ME.connect_material_property(t,"A",unreal.MaterialProperty.MP_OPACITY_MASK); ME.recompile_material(m); EA.save_loaded_asset(m); return m
def flat(name, light, dark=None, grid=False, two=False):
    m = mat(name); common(m,False,two); n = X(m,unreal.MaterialExpressionVertexNormalWS,-600,0); p = X(m,unreal.MaterialExpressionWorldPosition,-600,120); a = lin(light); d = lin(dark) if dark else [q*.42 for q in a]; q = lambda v: "float3(%.4f,%.4f,%.4f)" % tuple(v)
    code = f"float d=dot(normalize(N),{LIGHT}); float3 A={q(a)},B={q(d)}; return d>.35?A:d>-.1?lerp(B,A,.5):B;" if not grid else f"float2 g=abs(frac(P.xy/200+.5)-.5)*200; float w=max(fwidth(P.x),fwidth(P.y)); float l=1-smoothstep(.8,.8+w*1.5,min(g.x,g.y)); float r=length(P.xy); float k=step(abs(r-330),4); return lerp(lerp({q(a)},{q(d)},l*.8),float3(.88,.23,.05),k*.8);"
    c = custom(m,-200,0,code,{"N":(n,""),"P":(p,"")})
    if grid:                                             # the floor is lit, so everything drops a real shadow on it
        m.set_editor_property("shading_model",unreal.MaterialShadingModel.MSM_DEFAULT_LIT); ME.connect_material_property(c,"",unreal.MaterialProperty.MP_BASE_COLOR); k = custom(m,0,120,"return C*.20;",{"C":(c,"")},desc="Shadows stay readable, not black"); ME.connect_material_property(k,"",unreal.MaterialProperty.MP_EMISSIVE_COLOR); r = X(m,unreal.MaterialExpressionConstant,-200,200,r=1.0); ME.connect_material_property(r,"",unreal.MaterialProperty.MP_ROUGHNESS); s = X(m,unreal.MaterialExpressionConstant,-200,260,r=0.0); ME.connect_material_property(s,"",unreal.MaterialProperty.MP_SPECULAR)
    else: ME.connect_material_property(c,"",unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    ME.recompile_material(m); EA.save_loaded_asset(m); return m
def glass():
    """A clear pane with a thin frame and a faint grid, so one can see where an invisible wall is."""
    m = mat("M_JF_Glass"); m.set_editor_property("shading_model",unreal.MaterialShadingModel.MSM_UNLIT); m.set_editor_property("blend_mode",unreal.BlendMode.BLEND_TRANSLUCENT); m.set_editor_property("two_sided",True)
    uv = X(m,unreal.MaterialExpressionTextureCoordinate,-600,0); c = X(m,unreal.MaterialExpressionConstant3Vector,-200,-200,constant=unreal.LinearColor(*lin("dff6ff"))); ME.connect_material_property(c,"",unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    o = custom(m,-200,0,"float2 e=min(A,1-A); float f=1-step(.012,min(e.x,e.y)); float2 g=abs(frac(A*8+.5)-.5)/8; float l=1-step(.0022,min(g.x,g.y)); return max(f*.85,max(l*.22,.05))*Show;",{"A":(uv,""),"Show":(scalar(m,"Show",1,-600,160),"")},unreal.CustomMaterialOutputType.CMOT_FLOAT1); ME.connect_material_property(o,"",unreal.MaterialProperty.MP_OPACITY); ME.recompile_material(m); EA.save_loaded_asset(m); return m
def fine(who):
    """True for a character painted with smooth lines instead of strong pixels: "fine" in her parts list."""
    with open(os.path.join(SRC,f"{who}_Parts.json"),encoding="utf-8") as q: return bool(json.load(q).get("fine"))
def sized(i, name, T, who):
    """Tells her material how big the picture is, so any size works. Smooth pictures stay half a pixel away from their neighbors."""
    ME.set_material_instance_vector_parameter_value(i,name,unreal.LinearColor(T.blueprint_get_size_x(),T.blueprint_get_size_y(),.5 if fine(who) else .02,0))
FINE = {"Hair":("9088aa","c8bfd6"),"Skin":("c79b8e","ecc9b9"),"Cloth":("8a809c","c4bace")}               # quieter shadows for smooth characters. "shade" in her parts list can change them: slot: [deep, soft]
WARM = {"Brawler":{"Hair":("b48066","e6c2a2")}}                                                              # golden hair turns olive under a cool shadow
TONE = {"Singer":(.70,.61,1.04),"Seer":(.92,.86,1.10)}                                                                    # only changes what is more blue than anything else
def shaded(i, slot, who):
    with open(os.path.join(SRC,f"{who}_Parts.json"),encoding="utf-8") as q: P = json.load(q)
    c = {**(FINE if P.get("fine") else {}),**WARM.get(who,{}),**P.get("shade",{})}.get("Skin" if slot == "Hidden" else slot)
    if who in TONE: ME.set_material_instance_vector_parameter_value(i,"Tone",unreal.LinearColor(*TONE[who],0))
    if c: [ME.set_material_instance_vector_parameter_value(i,n,unreal.LinearColor(*lin(h),0)) for n, h in zip(("ShadeDeep","ShadeSoft"),c)]
def picture(who, kind, d):
    f = os.path.join(SRC,f"T_{who}_{kind}.png")
    if not os.path.exists(f): say(who,"has no",f"T_{who}_{kind}.png"); return None
    T = EA.load_asset(fetch(f,d)[0]); [T.set_editor_property(a,b) for a, b in (("filter",unreal.TextureFilter.TF_BILINEAR if fine(who) else unreal.TextureFilter.TF_NEAREST),("mip_gen_settings",unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS),("compression_settings",unreal.TextureCompressionSettings.TC_EDITOR_ICON),("srgb",True),("never_stream",True))]; EA.save_loaded_asset(T); return T
def faces(who):
    """Her sheet of faces and her parts list. Quick, so it also runs with JONF_ONLY=level."""
    d = f"{G}/Characters/{who}"; T = picture(who,"Faces",d); shutil.copy2(os.path.join(SRC,f"{who}_Parts.json"),os.path.join(DATA,f"{who}_Parts.txt"))          # .txt, because the editor asks to import a .json
    for k in ("Face","Mask"):
        i = EA.load_asset(f"{d}/MI_{who}_{k}")
        if i and T: ME.set_material_instance_texture_parameter_value(i,"Faces",T); sized(i,"FaceSheet",T,who); ME.update_material_instance(i); EA.save_loaded_asset(i)
    for k in ("Skin","Face","Mask","Hidden") if who in TONE else ():
        i = EA.load_asset(f"{d}/MI_{who}_{k}"); i and (ME.set_material_instance_vector_parameter_value(i,"Tone",unreal.LinearColor(*TONE[who],0)),ME.update_material_instance(i),EA.save_loaded_asset(i))
def fighter(who, base):
    if ONLY and who not in ONLY: d = f"{G}/Characters/{who}"; return EA.load_asset(f"{d}/SK_{who}"), {a: EA.load_asset(f"{d}/AN_{who}_{a}") for a in ("Idle","Hop","Stretch")}
    d = f"{G}/Characters/{who}"; T = picture(who,"Sheet",d)
    o = unreal.FbxImportUI(); o.set_editor_property("automated_import_should_detect_type",False); o.set_editor_property("mesh_type_to_import",unreal.FBXImportType.FBXIT_SKELETAL_MESH); o.set_editor_property("original_import_type",unreal.FBXImportType.FBXIT_SKELETAL_MESH); o.set_editor_property("import_as_skeletal",True); o.set_editor_property("import_mesh",True); o.set_editor_property("import_animations",False); o.set_editor_property("import_materials",False); o.set_editor_property("import_textures",False); o.set_editor_property("create_physics_asset",False); s = o.get_editor_property("skeletal_mesh_import_data"); s.set_editor_property("normal_import_method",unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS); s.set_editor_property("import_morph_targets",True); s.set_editor_property("use_t0_as_ref_pose",False)
    r = fetch(os.path.join(SRC,f"SK_{who}.fbx"),d,o); say(who,"mesh",r); mesh = next(EA.load_asset(p) for p in r if isinstance(EA.load_asset(p),unreal.SkeletalMesh)); sk = mesh.get_editor_property("skeleton")
    ed = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem); b = ed.get_lod_build_settings(mesh,0); [b.set_editor_property(k,v) for k, v in (("use_full_precision_u_vs",True),("recompute_normals",False),("recompute_tangents",False),("remove_degenerates",False))]
    for k, v in (("use_high_precision_skin_weights",True),("morph_threshold_position",.01)):            # finer than usual, so the shape keys fit the skin weights. .01 cm is what arm_keys.py leaves out as well
        try: b.set_editor_property(k,v)
        except Exception as e: say("build setting",k,e)
    ed.set_lod_build_settings(mesh,0,b)
    try: say(who,"arm shape keys",len([n for n in mesh.get_all_morph_target_names() if str(n).startswith("Arm_")]),"of 72")
    except Exception as e: say("shape key names",e)
    try: ed.set_lod_cpu_access(mesh,0,True)
    except Exception as e: say("cpu access by property:",e)
    try:
        L = mesh.get_editor_property("lod_info"); L[0].set_editor_property("allow_cpu_access",True); mesh.set_editor_property("lod_info",L)
    except Exception as e: say("lod info",e)
    M = mesh.get_editor_property("materials"); say(who,"slots",[str(q.get_editor_property("material_slot_name")) for q in M]); N = []
    for q in M:
        n = str(q.get_editor_property("material_slot_name")); k = next(z for z in ("Skin","Face","Cloth","Hair","Metal","Glow","Mask","Hidden") if z in n); p = f"MI_{who}_{k}"; i = EA.load_asset(f"{d}/{p}") if EA.does_asset_exist(f"{d}/{p}") else AT.create_asset(p,d,unreal.MaterialInstanceConstant,unreal.MaterialInstanceConstantFactoryNew()); ME.set_material_instance_parent(i,base["Skin" if k == "Hidden" else k]); ME.set_material_instance_texture_parameter_value(i,"Sheet",T); sized(i,"SheetSize",T,who); shaded(i,k,who); ME.update_material_instance(i); EA.save_loaded_asset(i); q.set_editor_property("material_interface",i); q.set_editor_property("material_slot_name",k); N.append(q)
    mesh.set_editor_property("materials",N); EA.save_loaded_asset(mesh); say(who,"bounds",mesh.get_bounds().box_extent,"bones",sk.get_name()); out = {}
    for a in ("Idle","Hop","Stretch"):
        o = unreal.FbxImportUI(); o.set_editor_property("automated_import_should_detect_type",False); o.set_editor_property("mesh_type_to_import",unreal.FBXImportType.FBXIT_ANIMATION); o.set_editor_property("original_import_type",unreal.FBXImportType.FBXIT_ANIMATION); o.set_editor_property("import_mesh",False); o.set_editor_property("import_animations",True); o.set_editor_property("skeleton",sk); r = fetch(os.path.join(SRC,f"AN_{who}_{a}.fbx"),d,o); q = [EA.load_asset(p) for p in r]; out[a] = next(z for z in q if isinstance(z,unreal.AnimSequence)); say(who,a,r,round(out[a].get_play_length(),2),"s")
    return mesh, out
def fades(who):
    """Copies of her materials that can melt away, for clothes on the floor. Everything else stays solid, which is cheaper to draw."""
    d = f"{G}/Characters/{who}"; n = 0
    for k in ("Cloth","Metal","Glow","Hair"):
        src = EA.load_asset(f"{d}/MI_{who}_{k}"); f = f"{d}/MI_{who}_{k}_Fade"
        if not src: continue
        i = EA.load_asset(f) if EA.does_asset_exist(f) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(f"MI_{who}_{k}_Fade",d,unreal.MaterialInstanceConstant,unreal.MaterialInstanceConstantFactoryNew())
        ME.set_material_instance_parent(i,src); o = i.get_editor_property("base_property_overrides"); o.set_editor_property("override_blend_mode",True); o.set_editor_property("blend_mode",unreal.BlendMode.BLEND_MASKED); i.set_editor_property("base_property_overrides",o); ME.update_material_instance(i); EA.save_loaded_asset(i); n += 1
    say(who,"materials that fade",n)
def level(chars, inkm, cutm, look):
    LS = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); AS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); mp = G+"/Maps/Slash_Test"; say("level", "reused" if EA.does_asset_exist(mp) and LS.load_level(mp) else "new" if LS.new_level(mp) else "FAILED")
    if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_name() != "Slash_Test": raise RuntimeError("the test level is not open, so nothing was deleted")
    [AS.destroy_actor(z) for z in AS.get_all_level_actors()]; V = unreal.Vector; R = lambda y=0., p=0., r=0.: unreal.Rotator(roll=r,pitch=p,yaw=y)
    def put(asset, label, folder, at, rot=R(), scale=V(1,1,1), m=None):
        a = AS.spawn_actor_from_object(EA.load_asset(asset),at,rot); a.set_actor_label(label); a.set_folder_path(folder); a.set_actor_scale3d(scale); c = a.static_mesh_component; [c.set_material(i,m) for i in range(max(1,c.get_num_materials())) if m]; c.set_mobility(unreal.ComponentMobility.STATIC); c.set_editor_property("cast_shadow","Beam" not in label and "Banner" not in label); return a
    P = G+"/Props/Yard/"
    for i in range(-6,6):
        for j in range(-6,6): put(P+"SM_Yard_Floor_Tile",f"SM_Yard_Floor_Tile_{(i+6)*12+j+7:03d}","Yard/Floor",V(i*200+100,j*200+100,0),m=look["floor"])
    n = 12; rad = 900.
    for i in range(n):
        a = math.radians(360/n*i+15); b = math.radians(360/n*(i+1)+15); x, y = rad*math.cos(a), rad*math.sin(a); X2, Y2 = rad*math.cos(b), rad*math.sin(b); mx, my = (x+X2)/2, (y+Y2)/2; ln = math.hypot(X2-x,Y2-y); yaw = math.degrees(math.atan2(Y2-y,X2-x))
        put(P+"SM_Yard_Post",f"SM_Yard_Post_{i+1:02d}","Yard/Posts",V(x,y,0),R(math.degrees(a)),m=look["stone"]); put(P+"SM_Yard_Beam",f"SM_Yard_Beam_{i+1:02d}","Yard/Beams",V(mx,my,314),R(yaw),V(ln/100,1,1),look["wood"]); put(P+"SM_Yard_Wall",f"SM_Yard_Wall_{i+1:02d}","Yard/Walls",V(mx,my,0),R(yaw),V((ln-30)/400,1,1),look["stone2"])
        put(P+"SM_Yard_Banner",f"SM_Yard_Banner_{i+1:02d}","Yard/Banners",V(mx*.982,my*.982,314),R(yaw),m=look["banner"])
    s = AS.spawn_actor_from_class(unreal.DirectionalLight,V(0,0,600),R(-156,-46)); s.set_actor_label("L_Sun"); s.set_folder_path("Lights"); c = s.light_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_editor_property("intensity",3.0); c.set_editor_property("light_source_angle",.4)
    k = AS.spawn_actor_from_class(unreal.SkyLight,V(0,0,700)); k.set_actor_label("L_Sky"); k.set_folder_path("Lights"); c = k.light_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_editor_property("source_type",unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP); cube = EA.load_asset("/Engine/EngineResources/GrayTextureCube") or EA.load_asset("/Engine/EngineResources/DefaultTextureCube"); c.set_editor_property("cubemap",cube); c.set_editor_property("intensity",1.4)
    sky = AS.spawn_actor_from_object(EA.load_asset("/Engine/BasicShapes/Sphere"),V(0,0,0)); sky.set_actor_label("SM_Sky_Dome"); sky.set_folder_path("Yard"); sky.set_actor_scale3d(V(120,120,120)); sky.static_mesh_component.set_material(0,look["sky"]); sky.static_mesh_component.set_editor_property("cast_shadow",False); sky.static_mesh_component.set_collision_profile_name("NoCollision"); sky.set_actor_enable_collision(False)
    ps = AS.spawn_actor_from_class(unreal.PlayerStart,V(390,0,100),R(180)); ps.set_actor_label("Player_Start")
    for i, (who, (mesh, an)) in enumerate(chars.items()):
        a = AS.spawn_actor_from_class(unreal.load_class(None,"/Script/JonF.JfFighter"),V(0,(i-(len(chars)-1)/2)*170,85),R(0)); a.set_actor_label("Target_"+who); a.set_folder_path("Targets"); a.set_editor_property("who",who); a.set_editor_property("bWander",False); a.set_editor_property("idle",an["Idle"]); a.set_editor_property("hop",an["Hop"]); a.set_editor_property("stretch",an["Stretch"]); a.set_editor_property("ink_material",inkm); a.set_editor_property("cut_material",cutm); bd = a.get_editor_property("body"); bd.set_skeletal_mesh_asset(mesh); bd.set_relative_rotation(R(FACE),False,False)
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(); w.get_world_settings().set_editor_property("default_game_mode",unreal.load_class(None,"/Script/JonF.JfGameMode")); say("level saved",LS.save_current_level())
WHO = [w for w in ("Brawler","Smith","Scout","Singer","Seer") if os.path.exists(os.path.join(SRC,f"SK_{w}.fbx")) or EA.does_asset_exist(f"{G}/Characters/{w}/SK_{w}")]
FACE = -90.; ONLY = os.environ.get("JONF_ONLY","")                 # JONF_ONLY=level rebuilds the materials and the level from what is already imported. JONF_ONLY=Smith also brings in the Smith again
try:
    for f in sorted(os.listdir(os.path.join(SRC,"props"))):
        if f.endswith(".fbx") and not ONLY:
            o = unreal.FbxImportUI(); o.set_editor_property("automated_import_should_detect_type",False); o.set_editor_property("mesh_type_to_import",unreal.FBXImportType.FBXIT_STATIC_MESH); o.set_editor_property("import_materials",False); o.set_editor_property("import_textures",False); d = o.get_editor_property("static_mesh_import_data"); d.set_editor_property("auto_generate_collision",True); d.set_editor_property("combine_meshes",True); r = fetch(os.path.join(SRC,"props",f),G+("/Props/Test_Sword" if "Sword" in f else "/Props/Yard"),o); say("prop",r)
    base = {"Skin":toon("Skin","b98a9e","dcb0b4",-.35,.12,"cfccc6"),"Face":toon("Face","dcb0b4","f1d6d2",-.6,-.25,"cfccc6"),"Cloth":toon("Cloth","6f5f8c","a596b8",-.35,.12,"a9adb3"),"Hair":toon("Hair","b9767a","e0b0a0",-.35,.12,"a9adb3"),"Metal":toon("Metal","6d5f86","b9b0cc",-.35,.12,"9aa0a8"),"Glow":toon("Glow","ffffff","ffffff",-.35,.12,"d8d8d8"),"Mask":toon("Mask","dcb0b4","f1d6d2",-.6,-.25,"cfccc6",True)}; im, cm = ink(), cut()
    look = dict(floor=flat("M_JF_Yard_Floor","4d6d74","3b555c",True),stone=flat("M_JF_Yard_Stone","84776b"),stone2=flat("M_JF_Yard_Wall","6e6f70"),wood=flat("M_JF_Yard_Wood","6b5145"),banner=flat("M_JF_Yard_Banner","cc5c33"),sky=flat("M_JF_Sky","6f9aa2","6f9aa2",two=True)); flat("M_JF_Foam","f0853c"); glass(); stain(); flat("M_JF_Blood","a3121f"); flat("M_JF_Blood_Ink","4a0c18"); sw = dict(Blade=flat("M_JF_Test_Blade","dfe8f2","9aa6bd"),Guard=flat("M_JF_Test_Guard","f0a24a"),Grip=flat("M_JF_Test_Grip","5a3626"),Pommel=flat("M_JF_Test_Guard","f0a24a"))
    for k, m in sw.items(): s = EA.load_asset(f"{G}/Props/Test_Sword/SM_Test_Sword_{k}"); s.set_material(0,m); EA.save_loaded_asset(s)
    chars = {w: fighter(w,base) for w in WHO}; [faces(w) for w in chars]; [fades(w) for w in chars]; level(chars,im,cm,look); EA.save_directory(G,True,True); say("ALL DONE")
except Exception: say("FAILED",traceback.format_exc())
LOG.close(); unreal.SystemLibrary.quit_editor()

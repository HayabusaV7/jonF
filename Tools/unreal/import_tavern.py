"""Brings the Two Moons tavern into Unreal and builds level 0 from Tavern_Layout.json: materials, props, lights, fog, color and the three characters.
UnrealEditor.exe JonF.uproject -ExecutePythonScript="import_tavern.py"      with JONF_SRC=<folder that holds import_unreal.py and a folder tavern>. JONF_ONLY=level skips meshes and textures, JONF_ONLY=new brings in what is not there yet, JONF_ONLY=Barrel,Stool brings in only meshes with those words"""
import unreal, os, sys, json, math, traceback
_S = os.environ.get("JONF_SRC","") or sys.argv[1]; exec(open(os.path.join(_S,"import_unreal.py"),encoding="utf-8").read().split("# ------------------------------------------------------------------ soft areas")[0])          # the same small helpers: say, fetch, mat, X, custom, scalar, vector, lin
T_ = os.path.join(SRC,"tavern"); W = G+"/World"; TV = W+"/Tavern"; TXD = W+"/Textures"; MD = W+"/Materials"; ONLY = os.environ.get("JONF_ONLY",""); J = json.load(open(os.path.join(T_,"Tavern_Layout.json"))); MP = unreal.MaterialProperty; C1, C3 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3; BM, SM = unreal.BlendMode, unreal.MaterialShadingModel
out = lambda m, e, pin, p: ME.connect_material_property(e,pin,p)
def done(m): ME.recompile_material(m); EA.save_loaded_asset(m); return m
def tex(name): return EA.load_asset(f"{TXD}/{name}")
def textures():
    for f in sorted(os.listdir(os.path.join(T_,"tex"))):
        if ONLY and EA.does_asset_exist(f"{TXD}/{f[:-4]}"): continue
        t = EA.load_asset(fetch(os.path.join(T_,"tex",f),TXD)[0]); n = f[:-4]; gray = os.path.exists(os.path.join(T_,"tex",n+"_N.png"))
        t.set_editor_property("compression_settings",unreal.TextureCompressionSettings.TC_NORMALMAP if n.endswith("_N") else unreal.TextureCompressionSettings.TC_MASKS if gray else unreal.TextureCompressionSettings.TC_DEFAULT); t.set_editor_property("srgb",not (gray or n.endswith("_N"))); EA.save_loaded_asset(t)
    say("textures done")
def sample(m, name, tx, x, y, kind, uv=None):
    s = X(m,unreal.MaterialExpressionTextureSampleParameter2D,x,y,parameter_name=name,texture=tx,sampler_type=kind)
    if uv: ME.connect_material_expressions(uv,"",s,"UVs")
    return s
ST = unreal.MaterialSamplerType
def world_master():
    """Painted wood, stone, cloth and metal: one gray texture, two colors, lighter worn edges, darker grime. Real light falls on it."""
    m = mat("M_JF_World",MD); a = sample(m,"Paint",tex("T_World_Wood"),-900,0,ST.SAMPLERTYPE_MASKS); n = sample(m,"Bump",tex("T_World_Wood_N"),-900,500,ST.SAMPLERTYPE_NORMAL); v = X(m,unreal.MaterialExpressionVertexColor,-900,250)
    c = custom(m,-400,0,"float t=saturate(P.r+V.r*.7-.2-.15); float3 c=lerp(D.rgb,L.rgb,t); c=lerp(c,E.rgb,V.g*Worn); return c*lerp(.35,1,V.b);",{"P":(a,"RGB"),"V":(v,""),"D":(vector(m,"Dark",(.1,.05,.03,1),-900,-600),"RGBA"),"L":(vector(m,"Light",(.4,.2,.1,1),-900,-400),"RGBA"),"E":(vector(m,"Edge",(.6,.4,.2,1),-900,-200),"RGBA"),"Worn":(scalar(m,"Worn",.65,-900,150),"")}); out(m,c,"",MP.MP_BASE_COLOR)
    r = custom(m,-400,250,"return saturate(R*(.55+.7*P.g)+(1-V.b)*.15-V.g*.08);",{"R":(scalar(m,"Rough",.6,-900,420),""),"P":(a,"RGB"),"V":(v,"")},C1); out(m,r,"",MP.MP_ROUGHNESS); out(m,scalar(m,"Metal",0,-400,420),"",MP.MP_METALLIC); out(m,scalar(m,"Shine",.4,-400,500),"",MP.MP_SPECULAR)
    b = custom(m,-400,600,"return normalize(float3(N.xy*Deep,N.z));",{"N":(n,"RGB"),"Deep":(scalar(m,"Deep",1,-900,700),"")}); out(m,b,"",MP.MP_NORMAL); return done(m)
def picture_master():
    m = mat("M_JF_World_Picture",MD); a = sample(m,"Picture",tex("T_World_Rug"),-600,0,ST.SAMPLERTYPE_COLOR); out(m,a,"RGB",MP.MP_BASE_COLOR); out(m,scalar(m,"Rough",.9,-600,300),"",MP.MP_ROUGHNESS); m.set_editor_property("two_sided",True); return done(m)
def inst(name, parent, nums={}, cols={}, tx={}):
    p = f"{MD}/{name}"; i = EA.load_asset(p) if EA.does_asset_exist(p) else AT.create_asset(name,MD,unreal.MaterialInstanceConstant,unreal.MaterialInstanceConstantFactoryNew()); ME.set_material_instance_parent(i,parent)
    for k, v in nums.items(): ME.set_material_instance_scalar_parameter_value(i,k,v)
    for k, v in cols.items(): ME.set_material_instance_vector_parameter_value(i,k,unreal.LinearColor(*lin(v),1))
    for k, v in tx.items(): ME.set_material_instance_texture_parameter_value(i,k,v)
    ME.update_material_instance(i); EA.save_loaded_asset(i); return i
def glow(name, code, ins, blend=BM.BLEND_OPAQUE, mask=None, two=False):
    m = mat(name,MD); m.set_editor_property("shading_model",SM.MSM_UNLIT); m.set_editor_property("blend_mode",blend); m.set_editor_property("two_sided",two); I = ins(m); out(m,custom(m,-300,0,code,I),"",MP.MP_EMISSIVE_COLOR)
    if mask: out(m,custom(m,-300,300,mask,I,C1),"",MP.MP_OPACITY_MASK if blend == BM.BLEND_MASKED else MP.MP_OPACITY)
    return done(m)
def specials():
    uv = lambda m: (X(m,unreal.MaterialExpressionTextureCoordinate,-900,0),""); tm = lambda m: (X(m,unreal.MaterialExpressionTime,-900,120),""); op = lambda m: (X(m,unreal.MaterialExpressionObjectPositionWS,-900,240),""); wp = lambda m: (X(m,unreal.MaterialExpressionWorldPosition,-900,360),""); vn = lambda m: (X(m,unreal.MaterialExpressionVertexNormalWS,-900,480),""); cv = lambda m: (X(m,unreal.MaterialExpressionCameraVectorWS,-900,600),""); S = {}
    # fire: a flame shape that sways, in three flat bands of color
    shape = "float y=1-A.y, t=T+dot(O,float3(.013,.021,.007)); float x=(A.x-.5)*2; x+=(sin(y*6-t*6.5)+.55*sin(y*13-t*10.3+1.7))*.17*y; float tip=.86+.10*sin(t*7.7)+.05*sin(t*13.1); float h=saturate(y/tip); float w=.60*pow(saturate(1-h),.62)*(.55+.45*smoothstep(0,.22,h))+.0001; float q=abs(x)/w+h*.18; "
    S["@Flame"] = glow("M_JF_Flame",shape+"return q<.42&&h<.55?float3(9,5.6,1.9):q<.74?float3(6.2,2.1,.30):float3(3.0,.55,.06);",lambda m: {"A":uv(m),"T":tm(m),"O":op(m)},BM.BLEND_MASKED,shape+"return (abs(x)<w&&y<tip)?1:0;",True)
    S["@Lamp"] = glow("M_JF_Lamp_Glass","float f=saturate(dot(normalize(N),V)); float k=1+.06*sin(T*9+O.x)+.05*sin(T*15.7+O.y); return lerp(float3(2.2,.75,.16),float3(5.4,3.0,1.05),f*f)*k;",lambda m: {"N":vn(m),"V":cv(m),"T":tm(m),"O":op(m)})
    S["@Crystal"] = glow("M_JF_Crystal","float f=saturate(dot(normalize(N),V)); float k=1+.10*sin(T*1.3+O.y*.01); return lerp(float3(.75,3.0,2.9),float3(.10,1.25,1.45),pow(f,.8))*k;",lambda m: {"N":vn(m),"V":cv(m),"T":tm(m),"O":op(m)})
    S["@Shroom"] = glow("M_JF_Shroom","float f=saturate(dot(normalize(N),V)); float u=saturate(N.z*.5+.5); float k=1+.14*sin(T*.9+O.x*.02); return (lerp(float3(.03,.32,.34),float3(.16,1.0,.86),u)+pow(1-f,3)*float3(.2,.9,.8))*k;",lambda m: {"N":vn(m),"V":cv(m),"T":tm(m),"O":op(m)})
    m = mat("M_JF_Moon_Glass",MD); m.set_editor_property("shading_model",SM.MSM_UNLIT); m.set_editor_property("two_sided",True); a = sample(m,"Picture",tex("T_World_Moon_Glass"),-700,0,ST.SAMPLERTYPE_COLOR); out(m,custom(m,-300,0,"return P*P*2.6+P*.35;",{"P":(a,"RGB")}),"",MP.MP_EMISSIVE_COLOR); S["@Moon"] = done(m)
    S["@Window"] = glow("M_JF_Window_Glass","return float3(.16,.30,.52);",lambda m: {"V":cv(m),"N":vn(m)},BM.BLEND_TRANSLUCENT,"float f=saturate(abs(dot(normalize(N),V))); return lerp(.42,.08,f);",True)
    glow("M_JF_Contact","return float3(.010,.006,.014);",lambda m: {"A":uv(m)},BM.BLEND_TRANSLUCENT,"float r=length((A-.5)*2); return .62*pow(saturate(1-r),1.3);")
    # a beam fades with its length, at its edges and when one looks along the sheet. Slow dust moves through it
    S["@Beam"] = glow("M_JF_Moonbeam","return float3(.42,.60,1.0);",lambda m: {"A":uv(m),"T":tm(m),"V":cv(m),"N":vn(m),"P":wp(m)},BM.BLEND_ADDITIVE,"float e=smoothstep(0,.16,A.y)*smoothstep(1,.84,A.y); float l=smoothstep(0,.05,A.x)*pow(saturate(1-A.x),1.4); float d=.75+.25*sin(P.x*.05+T*.23+sin(P.z*.06-T*.31)*2)*sin(P.y*.045-T*.17); float s=.86+.14*step(.06,abs(frac(A.y*2)-.5)); return .055*e*l*d*s*saturate(abs(dot(normalize(N),V))*2.2);",True)
    S["@Hills_Near"] = glow("M_JF_Hills_Near","return lerp(float3(.020,.045,.085),float3(.010,.020,.045),saturate(P.z/250));",lambda m: {"P":wp(m)},two=True); S["@Hills_Far"] = glow("M_JF_Hills_Far","return lerp(float3(.075,.13,.26),float3(.035,.065,.15),saturate(P.z/1100));",lambda m: {"P":wp(m)},two=True)
    S["@Ember"] = glow("M_JF_Ember","float k=.8+.25*sin(T*3.1+P.x*.3)+.15*sin(T*7.3+P.x*.7); return lerp(float3(3.4,.45,.05),float3(7,2.2,.4),saturate(k-.3))*k;",lambda m: {"T":tm(m),"P":wp(m)})
    S["@Steam"] = glow("M_JF_Steam","return float3(.55,.85,.95);",lambda m: {"A":uv(m),"T":tm(m),"V":cv(m),"N":vn(m),"P":wp(m)},BM.BLEND_ADDITIVE,"float2 q=float2(A.x*3.1+P.x*.004,A.y*2.2-T*.10); float n=sin(q.x*2.1+sin(q.y*3.3+T*.13)*1.3)*sin(q.y*4.1+sin(q.x*2.7-T*.09)*1.1); n=.55+.45*n; float e=smoothstep(0,.3,A.x)*smoothstep(1,.7,A.x)*smoothstep(0,.12,A.y)*pow(saturate(1-A.y),1.5); return .050*e*n*n*saturate(abs(dot(normalize(N),V))*2-.2);",True)
    m = mat("M_JF_Mirror",MD); out(m,custom(m,-300,0,"return float3(.80,.86,.92);",{"V":cv(m)}),"",MP.MP_BASE_COLOR); out(m,scalar(m,"Metal",1,-300,200),"",MP.MP_METALLIC); out(m,scalar(m,"Rough",.03,-300,300),"",MP.MP_ROUGHNESS); S["@Mirror"] = done(m); S["@Ramp"] = S["@Ember"]
    # water: clear at the edge, deep teal in the middle, small rings and ripples that bend the reflections
    m = mat("M_JF_Water",MD); m.set_editor_property("blend_mode",BM.BLEND_TRANSLUCENT); m.set_editor_property("translucency_lighting_mode",unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING); sd, pd = (X(m,unreal.MaterialExpressionSceneDepth,-900,-240),""), (X(m,unreal.MaterialExpressionPixelDepth,-900,-120),""); I = lambda: {"P":wp(m),"T":tm(m),"D":sd,"Z":pd,"V":cv(m)}; deep = "float w=saturate((D-Z)/55); float f=pow(1-saturate(V.z),3); "
    out(m,custom(m,-300,0,deep+"return lerp(float3(.05,.30,.30),float3(.004,.055,.075),w);",I()),"",MP.MP_BASE_COLOR); out(m,custom(m,-300,150,deep+"float foam=smoothstep(.10,.02,w+.03*sin(P.x*.21+T)*sin(P.y*.19-T*.8)); return lerp(float3(.01,.10,.10),float3(.0,.035,.045),w)+foam*float3(.10,.22,.22);",I()),"",MP.MP_EMISSIVE_COLOR); out(m,custom(m,-300,300,deep+"return saturate(.28+.55*w+.35*f);",I(),C1),"",MP.MP_OPACITY)
    out(m,custom(m,-300,450,"float2 p=P.xy; float2 g=0; g+=float2(.8,.6)*cos(dot(p,float2(.8,.6))*.16+T*1.1); g+=float2(-.5,.86)*cos(dot(p,float2(-.5,.86))*.23-T*1.4)*.8; g+=float2(.2,-.98)*cos(dot(p,float2(.2,-.98))*.41+T*1.9)*.5; return normalize(float3(g*.030,1));",{"P":wp(m),"T":tm(m)}),"",MP.MP_NORMAL); out(m,scalar(m,"Rough",.05,-300,600),"",MP.MP_ROUGHNESS); out(m,scalar(m,"Shine",.6,-300,700),"",MP.MP_SPECULAR); S["@Water"] = done(m)
    # night sky: dusk at the horizon, stars, a big pale moon where the light comes from and a small teal one
    sky = """float3 d=normalize(P); float h=saturate(d.z); float3 c=lerp(float3(.13,.17,.36),float3(.012,.020,.075),pow(h,.45)); c+=float3(.16,.07,.14)*exp(-h*9);
float2 g=float2(atan2(d.y,d.x)*42,asin(d.z)*42); float2 i=floor(g); float r=frac(sin(dot(i,float2(12.99,78.23)))*43758.5); float2 o=frac(float2(r*7.1,r*13.7))*.6+.2; float s=smoothstep(.10,.02,length(frac(g)-o))*step(.86,r); c+=s*float3(.8,.9,1.)*(.6+.4*sin(T*2+r*60))*saturate(d.z*5);
float3 M=normalize(float3(.36,.93,.135)); float a=degrees(acos(clamp(dot(d,M),-1,1))); float3 q=normalize(cross(M,float3(0,0,1))); float2 u=float2(dot(d,q),dot(d,cross(q,M)))*8; float spot=sin(u.x*5+1)*sin(u.y*6)+.6*sin(u.x*11)*sin(u.y*9+2); float3 mc=lerp(float3(1.5,1.35,1.0),float3(1.05,.92,.72),step(.35,spot)); c=lerp(c,mc,smoothstep(7.2,7.0,a)); c+=float3(.20,.20,.22)*exp(-max(a-7,0)*.16)*step(7.,a);
float3 K=normalize(float3(.19,.96,.20)); float b=degrees(acos(clamp(dot(d,K),-1,1))); c=lerp(c,float3(.35,1.15,1.05),smoothstep(2.9,2.75,b)); c+=float3(.04,.16,.15)*exp(-max(b-2.8,0)*.35)*step(2.8,b); return c;"""
    S["sky"] = glow("M_JF_Night_Sky",sky,lambda m: {"P":wp(m),"T":tm(m)},two=True); return S
def toon_pass():
    """Ink lines around things and softer steps in the light, drawn over the finished picture. Lines come from sudden changes in distance and direction, so flat walls stay clean."""
    m = mat("M_JF_Ink_Pass",MD); m.set_editor_property("material_domain",unreal.MaterialDomain.MD_POST_PROCESS)
    for n in ("BL_SCENE_COLOR_BEFORE_DOF","BL_BEFORE_TRANSLUCENCY","BL_BEFORE_TONEMAPPING"):
        if hasattr(unreal.BlendableLocation,n): m.set_editor_property("blendable_location",getattr(unreal.BlendableLocation,n)); say("ink pass at",n); break
    I = unreal.SceneTextureId; st = lambda k, y: (X(m,unreal.MaterialExpressionSceneTexture,-900,y,scene_texture_id=k),"Color"); ids = [I.PPI_POST_PROCESS_INPUT0,I.PPI_SCENE_DEPTH,I.PPI_WORLD_NORMAL,I.PPI_BASE_COLOR]; num = {"C":14,"D":1,"N":8,"B":5}
    code = """float2 uv=GetDefaultSceneTextureUV(Parameters,14); float2 px=View.ViewSizeAndInvSize.zw*View.ViewSizeAndInvSize.y/1080.*1.15;
float3 c=C.rgb; float d0=D.r; float i0=1./max(d0,1); float2 ex=float2(px.x,0), ey=float2(0,px.y);
float l=1./max(SceneTextureLookup(uv-ex,1,false).r,1), r=1./max(SceneTextureLookup(uv+ex,1,false).r,1), u=1./max(SceneTextureLookup(uv-ey,1,false).r,1), b=1./max(SceneTextureLookup(uv+ey,1,false).r,1);
float e=max(abs(l+r-2*i0),abs(u+b-2*i0))/i0; float ink=smoothstep(.018,.05,e);
float3 n0=N.xyz; float ang=max(1-dot(n0,SceneTextureLookup(uv+ex,8,false).xyz),1-dot(n0,SceneTextureLookup(uv+ey,8,false).xyz)); float has=step(.5,dot(n0,n0)); ink=max(ink,smoothstep(.45,.85,ang)*has*.55);
float lum=dot(c,float3(.3,.59,.11)), bl=dot(B.rgb,float3(.3,.59,.11)); float L=lum/(bl+.015);
if(bl>.004&&L<6){ float x=log2(max(L,.002))*Steps; float f=floor(x), t=smoothstep(.30,.70,x-f); float q=exp2((f+t)/Steps); c*=lerp(1,q/max(L,.002),Bands); }
float k=max(c.r,max(c.g,c.b)); if(bl>.004&&k>.75) c*=(.75+(1-exp(-(k-.75)*1.6))*.35)/k;
ink*=saturate(1.6-lum)*saturate(1.2-d0/6000); return lerp(c,c*.10+float3(.006,.003,.008),ink*Ink);"""
    e = custom(m,-300,0,code,{**{k:st(i,-200+n*200) for n, (k, i) in enumerate(zip("CDNB",ids))},"Steps":(scalar(m,"Steps",1.4,-900,700),""),"Bands":(scalar(m,"Bands",.45,-900,800),""),"Ink":(scalar(m,"Ink",.88,-900,900),"")}); out(m,e,"",MP.MP_EMISSIVE_COLOR); return done(m)
def meshes():
    n = 0
    for f in sorted(os.listdir(os.path.join(T_,"fbx"))):
        if ONLY and not any(o in f for o in ONLY.split(",") if o != "new") and not ("new" in ONLY.split(",") and not EA.does_asset_exist(f"{TV}/{f[:-4]}")): continue
        o = unreal.FbxImportUI(); [o.set_editor_property(k,v) for k, v in (("automated_import_should_detect_type",False),("mesh_type_to_import",unreal.FBXImportType.FBXIT_STATIC_MESH),("import_materials",False),("import_textures",False))]; d = o.get_editor_property("static_mesh_import_data"); [d.set_editor_property(k,v) for k, v in (("auto_generate_collision",False),("combine_meshes",True),("generate_lightmap_u_vs",True),("normal_import_method",unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS),("vertex_color_import_option",unreal.VertexColorImportOption.REPLACE))]; r = fetch(os.path.join(T_,"fbx",f),TV,o); s = EA.load_asset(r[0]) if r else None
        if not s: say("NO MESH",f); continue
        b = s.get_editor_property("body_setup"); b.set_editor_property("collision_trace_flag",unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE); EA.save_loaded_asset(s); n += 1
    say("meshes",n)
# where the lights of each part of the house burn: name, x0, y0, z0, x1, y1, z1 in Blender meters, and which parts one can see from there. The rest is switched off (PRF-1)
ZONES = (("Cellar",-6,-5,-5,9,12,-.3,"Cellar,Stairs"),("Hall",-6,-5,-.3,5.3,4.15,7,"Hall,Stairs,Wing"),("Stairs",-6,4.15,-.3,-1.8,12,2.95,"Stairs,Hall,Wing,Upper,Cellar"),("Wing",-1.8,4.0,-.3,9,12,2.95,"Wing,Hall,Stairs"),("Upper",-6,4.15,2.95,9,12,9,"Upper,Stairs"))
def level(MAT, ink):
    LS = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); AS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); mp = G+"/Maps/L00_Tavern"; say("level", "reused" if EA.does_asset_exist(mp) and LS.load_level(mp) else "new" if LS.new_level(mp) else "FAILED"); UW = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    if UW.get_editor_world().get_name() != "L00_Tavern": raise RuntimeError("level 0 is not open, so nothing was deleted")
    [AS.destroy_actor(z) for z in AS.get_all_level_actors()]; V = unreal.Vector; R = lambda y=0., p=0., r=0.: unreal.Rotator(roll=r,pitch=p,yaw=y); at = lambda p: V(p[0]*100,-p[1]*100,p[2]*100); OB = {}          # Blender to Unreal: the other way round in Y
    for p in J["put"]:
        s = EA.load_asset(f"{TV}/{p['mesh']}")
        if not s: say("missing",p["mesh"]); continue
        k = J["mesh"][p["mesh"]]; a = AS.spawn_actor_from_object(s,at(p["at"]),R(-p["yaw"],-p["pitch"],p["roll"])); a.set_actor_label(p["label"]); a.set_folder_path("Tavern/"+p["folder"]); a.set_actor_scale3d(V(*p["scale"])); c = a.static_mesh_component; c.set_material(0,MAT[k]); c.set_mobility(unreal.ComponentMobility.STATIC); a.set_editor_property("tags",["On:"+p["on"]]); soft = k in ("@Flame","@Beam","@Window","@Lamp","@Crystal","@Water","@Steam","@Ember","@Ramp") or p["folder"] == "Outside" or k == "@Moon"
        if soft: c.set_editor_property("cast_shadow",False)
        if k in ("@Flame","@Beam","@Hills_Near","@Hills_Far","@Water","@Steam") or p["mesh"] in ("SM_Pin",): c.set_collision_profile_name("NoCollision")
        if k == "@Ramp": c.set_collision_profile_name("InvisibleWall"); a.set_actor_hidden_in_game(True); c.set_editor_property("affect_distance_field_lighting",False)          # a smooth way up the stairs, nobody sees it
        if k == "@Flame": c.set_editor_property("affect_dynamic_indirect_lighting",False); c.set_editor_property("affect_distance_field_lighting",False)
        OB[p["label"]] = a
    for p in J["put"]:                                     # small things belong to what they stand on, so moving a table moves what is on it
        if p["on"] in OB and p["label"] in OB and not p["folder"].startswith("Room/Timber") and "Post" not in p["on"] and "Tie_Beam" not in p["on"]: OB[p["label"]].attach_to_actor(OB[p["on"]],"",unreal.AttachmentRule.KEEP_WORLD,unreal.AttachmentRule.KEEP_WORLD,unreal.AttachmentRule.KEEP_WORLD,False)
    col = lambda h: unreal.Color(*[int(h[i:i+2],16) for i in (0,2,4)][::1]) if False else unreal.LinearColor(*lin(h),1)
    KIND = {"fire":("ff8a3e",15.,900,True,10,.9),"chandelier":("ffd2a0",26.,1200,True,16,.35),"lantern":("ffbe7a",4.2,460,False,4,.5),"crystal":("6fe6e4",1.5,330,False,5,.7),"shroom":("46dcc8",.55,220,False,4,.4),"moon":("7f9dff",3.2,620,False,30,.8),"candle":("ffad5c",.50,190,False,1.5,.3),"hang":("ffc07c",8.5,620,True,6,.5),"sconce":("ffbe7a",3.4,420,True,4,.5),"hearth":("ff8a3e",9.,640,True,10,.9),"stove":("ff7a30",2.6,300,True,8,.5),"pit":("ffd2a0",24.,1000,True,16,.5),"cave":("5fe2e8",3.6,520,True,8,1.2)}; n = {}; CANDLES = [dict(kind="candle",at=[p["at"][0],p["at"][1],p["at"][2]+.07],on=p["label"]) for p in J["put"] if p["label"].startswith("FX_Candle") and p["folder"] != "Lights/Chandelier"]          # every candle on a table gives light. Those on the chandelier share its lamp
    for l in J["lamps"]+CANDLES:
        c_, i, rad, sh, src, vol = KIND[l["kind"]]; x_, y_, z_ = l["at"]; sh = sh or y_ > 2.9 or z_ < -.3 or l["kind"] == "moon"          # near the wing and inside it walls and floors hold the light back
        n[l["kind"]] = n.get(l["kind"],0)+1; a = AS.spawn_actor_from_class(unreal.PointLight,at(l["at"])); a.set_actor_label(f"L_{l['kind'].title()}_{n[l['kind']]:02d}"); a.set_folder_path("Tavern/Lights/Sources"); c = a.point_light_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_editor_property("intensity_units",unreal.LightUnits.CANDELAS); c.set_editor_property("intensity",i*(l.get("size",1.) if l["kind"] in ("shroom","cave") else 1)); c.set_light_color(col(c_)); c.set_editor_property("attenuation_radius",rad); c.set_editor_property("source_radius",src); c.set_editor_property("cast_shadows",sh); c.set_editor_property("volumetric_scattering_intensity",vol)
        if l.get("on") in OB: a.attach_to_actor(OB[l["on"]],"",unreal.AttachmentRule.KEEP_WORLD,unreal.AttachmentRule.KEEP_WORLD,unreal.AttachmentRule.KEEP_WORLD,False)
        if l["kind"] in ("fire","lantern","chandelier","candle","hang","sconce","hearth","stove","pit"): a.set_editor_property("tags",["Flicker"])
    s = AS.spawn_actor_from_class(unreal.DirectionalLight,V(0,900,900),unreal.MathLibrary.make_rot_from_x(V(.24,-.80,-.50))); s.set_actor_label("L_Moonlight"); s.set_folder_path("Tavern/Lights/Sources"); c = s.light_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_editor_property("intensity",9.); c.set_light_color(col("9dbdff")); c.set_editor_property("light_source_angle",.6); c.set_editor_property("volumetric_scattering_intensity",4.); c.set_editor_property("cast_volumetric_shadow",True); c.set_editor_property("atmosphere_sun_light",False)
    k = AS.spawn_actor_from_class(unreal.SkyLight,V(0,0,700)); k.set_actor_label("L_Night_Sky"); k.set_folder_path("Tavern/Lights/Sources"); c = k.light_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_editor_property("source_type",unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP); c.set_editor_property("cubemap",EA.load_asset("/Engine/EngineResources/GrayTextureCube") or EA.load_asset("/Engine/EngineResources/DefaultTextureCube")); c.set_editor_property("intensity",.55); c.set_light_color(col("6f86d8"))
    f = AS.spawn_actor_from_class(unreal.ExponentialHeightFog,V(0,0,0)); f.set_actor_label("FX_Haze"); f.set_folder_path("Tavern/Lights"); c = f.component; [c.set_editor_property(a,b) for a, b in (("fog_density",.022),("fog_height_falloff",.05),("start_distance",0.),("fog_max_opacity",.30))]
    for a, b in (("enable_volumetric_fog",True),("volumetric_fog",True)):
        try: c.set_editor_property(a,b)
        except Exception as e: pass
    for a, b in (("volumetric_fog_scattering_distribution",.35),("volumetric_fog_extinction_scale",1.4),("volumetric_fog_distance",1300.),("volumetric_fog_albedo",unreal.Color(225,228,255)),("fog_inscattering_luminance",unreal.LinearColor(.02,.035,.08,1)),("fog_inscattering_color",unreal.LinearColor(.02,.035,.08,1))):
        try: c.set_editor_property(a,b)
        except Exception as e: say("fog",a,"skipped")
    sky = AS.spawn_actor_from_object(EA.load_asset("/Engine/BasicShapes/Sphere"),V(0,0,0)); sky.set_actor_label("SM_Sky_Night"); sky.set_folder_path("Tavern/Outside"); sky.set_actor_scale3d(V(400,400,400)); c = sky.static_mesh_component; c.set_material(0,MAT["sky"]); c.set_editor_property("cast_shadow",False); c.set_collision_profile_name("NoCollision"); c.set_editor_property("affect_distance_field_lighting",False)
    v = AS.spawn_actor_from_class(unreal.PostProcessVolume,V(0,0,200)); v.set_actor_label("PP_Tavern"); v.set_folder_path("Tavern/Lights"); v.set_editor_property("unbound",True); q = v.get_editor_property("settings"); V4 = unreal.Vector4
    for a, b in (("color_saturation",V4(1,1,1,1.0)),("color_contrast",V4(1,1,1,1.06)),("color_gain_shadows",V4(.94,.98,1.10,1)),("color_gain_highlights",V4(1.05,1.0,.93,1)),("auto_exposure_method",unreal.AutoExposureMethod.AEM_MANUAL),("auto_exposure_apply_physical_camera_exposure",False),("auto_exposure_bias",0.),("lumen_scene_lighting_quality",1.),("lumen_final_gather_quality",1.),("lumen_max_reflection_bounces",1),("ambient_occlusion_intensity",.6),("lumen_front_layer_translucency_reflections",True)):
        try: q.set_editor_property("override_"+a,True); q.set_editor_property(a,b)
        except Exception as e: say("grade",a,"skipped")
    w = unreal.WeightedBlendable(); w.set_editor_property("weight",1.); w.set_editor_property("object",ink); wb = unreal.WeightedBlendables(); wb.set_editor_property("array",[w]); q.set_editor_property("weighted_blendables",wb); v.set_editor_property("settings",q)
    r = AS.spawn_actor_from_class(unreal.load_class(None,"/Script/JonF.JfRoom"),V(0,0,250)); r.set_actor_label("Room_Tavern"); r.set_folder_path("Tavern"); r.set_editor_property("title","Level 0: The Two Moons"); r.set_editor_property("zones",["%s;%d,%d,%d,%d,%d,%d;%s" % (n_,a*100,-e*100,c_*100,d_*100,-b*100,f_*100,see) for n_, a, b, c_, d_, e, f_, see in ZONES])
    ps = AS.spawn_actor_from_class(unreal.PlayerStart,V(-425,0,100),R(0)); ps.set_actor_label("Player_Start")
    for who, x, y, yaw in (("Brawler",2.15,.35,176),("Smith",.98,2.45,-140),("Scout",1.02,-2.72,100),("Singer",-1.20,.72,178),("Seer",-2.00,-3.10,70)):
        d = f"{G}/Characters/{who}"
        if not EA.does_asset_exist(f"{d}/SK_{who}"): say(who,"is not here yet"); continue
        a = AS.spawn_actor_from_class(unreal.load_class(None,"/Script/JonF.JfFighter"),V(x*100,-y*100,85),R(-yaw)); a.set_actor_label("SK_"+who); a.set_folder_path("Characters"); a.set_editor_property("who",who)
        for n_ in ("Idle","Hop","Stretch"): a.set_editor_property(n_.lower(),EA.load_asset(f"{d}/AN_{who}_{n_}"))
        a.set_editor_property("ink_material",EA.load_asset(G+"/Materials/M_JF_Ink")); a.set_editor_property("cut_material",EA.load_asset(G+"/Materials/M_JF_Cut")); b = a.get_editor_property("body"); b.set_skeletal_mesh_asset(EA.load_asset(f"{d}/SK_{who}")); b.set_relative_rotation(R(-90.),False,False)
    for i, (x, y, yaw, do) in enumerate(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"tavern_spots.json"),encoding="utf-8"))["spots"]):          # where people do things: see JfMind.h
        a = AS.spawn_actor_from_class(unreal.load_class(None,"/Script/JonF.JfSpot"),V(x*100,-y*100,85),R(-yaw)); a.set_actor_label(f"Spot_{i+1:02d}_{do.split(',')[0]}"); a.set_folder_path("Characters/Spots"); a.set_editor_property("moves",do)
    UW.get_editor_world().get_world_settings().set_editor_property("default_game_mode",unreal.load_class(None,"/Script/JonF.JfGameMode")); say("actors",len(AS.get_all_level_actors()),"level saved",LS.save_current_level())
try:
    if not ONLY or "new" in ONLY.split(","): textures()
    if ONLY != "level": meshes()
    a, b = world_master(), picture_master(); MAT = {k:inst("MI_World_"+k,a,dict(Rough=v[4],Metal=v[5],Deep={"Wood":.8,"Stone":1.2,"Plaster":.7,"Metal":.6,"Cloth":.7}[v[0]],Shine=.5 if v[4] < .4 else .35),dict(Dark=v[1],Light=v[2],Edge=v[3]),dict(Paint=tex("T_World_"+v[0]),Bump=tex(f"T_World_{v[0]}_N"))) for k, v in J["mats"].items()}
    MAT.update({"@"+k:inst("MI_World_"+k,b,dict(Rough=v),{},dict(Picture=tex("T_World_"+k))) for k, v in J["pictures"].items()}); MAT.update(specials()); level(MAT,toon_pass()); EA.save_directory(W,False,True); say("ALL DONE")
except Exception: say("FAILED",traceback.format_exc())
LOG.close(); os.environ.get("JONF_KEEP") or unreal.SystemLibrary.quit_editor()          # JONF_KEEP=1: called inside an editor that stays open

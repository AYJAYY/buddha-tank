"""Painted mock-up of the Bayon tower. The paint colours are approximate.
blender -b --python scripts/paint.py -- stl/16_bayon_tower.stl renders/16_bayon_tower_painted 1200 48 quarter"""
import os, sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,numpy as np,common as K,bayon
stl,out,res,smp,*views=sys.argv[sys.argv.index('--')+1:]; out=os.path.abspath(out)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.preferences.addon_enable(module='io_mesh_stl'); K.setup_scene(int(smp),int(res))
bpy.ops.import_mesh.stl(filepath=stl); me=bpy.context.selected_objects[0].data
n=len(me.polygons); c=np.empty(n*3); me.polygons.foreach_get('center',c); x,y,z=c.reshape(-1,3).T; x,y=np.abs(x),np.abs(y)
f=np.stack([np.broadcast_to(a,n) for a in bayon.parts(x,y,z)]); idx=f.argmin(0)
t,d=np.minimum(x,y),np.maximum(x,y)
idx[(idx==0)&(z>10.2)&(z<24.4)]=7                              # green wall behind the petals
k=1.8; u=np.abs(x-y)/2**.5/k; w=(z-37)/k; co=bayon.cobra(x,y,z)<bayon.coil(t,d,z)
idx[(idx==2)&co&(u<1.8)&(w<16.4)&((x+y)/2**.5/k>22)]=5         # gold belly
s=np.arctan2(t,d)/(np.pi/4)*4; bead=np.hypot(((s+.5)%1-.5)*6.6,z-101.4+2.4*(t/27)**2)
idx[(idx==4)&~((bead<2.7)|(z<60)|((t<2.9)&(np.abs(z-108)<4.6)))]=5
G=(.012,.042,.018)
col=[((.075,.036,.018),0,.8,.5),((.30,.145,.078),0,.9,.75),((.20,.085,.03),1,.38,0),((.30,.145,.078),0,.9,.9),((.80,.52,.12),1,.25,0),((.42,.25,.06),1,.36,.5),((.80,.52,.12),1,.25,0),(G,0,.8,0)]
for i,(rgb,met,ro,moss) in enumerate(col):
    m=bpy.data.materials.new(str(i)); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; b.inputs['Metallic'].default_value=met; b.inputs['Roughness'].default_value=ro; b.inputs['Base Color'].default_value=(*rgb,1)
    if moss:
        ao=nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs["Distance"].default_value=7; r=nt.nodes.new('ShaderNodeValToRGB')
        e=r.color_ramp.elements; e[0].position=.35; e[0].color=(*[g*moss+a*(1-moss) for g,a in zip(G,rgb)],1); e[1].position=.85; e[1].color=(*rgb,1)
        nt.links.new(ao.outputs['AO'],r.inputs[0]); nt.links.new(r.outputs[0],b.inputs['Base Color'])
    me.materials.append(m)
bpy.context.scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.13,.14,.16,1)
for l in [o for o in bpy.data.objects if o.type=='LIGHT']: l.data.energy*=.5
me.polygons.foreach_set('material_index',idx.astype(np.int32)); me.update()
V={'front':(-90,8,520,90),'quarter':(-62,12,500,90),'corner':(-45,8,520,90),'face':(-78,4,250,72)}
for v in views: a,e,D,h=V[v]; K.shoot(out+'_'+v+'.png',(0,0,h),a,e,D)

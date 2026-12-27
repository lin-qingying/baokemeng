import bpy, os
s=bpy.context.scene
s.cycles.samples=20
s.render.resolution_x=480; s.render.resolution_y=480
outdir=r"D:/code/精灵宝可梦/.ref/pikachu_ref"
for i,(vt,look,exp) in enumerate([('Khronos PBR Neutral','None',0.0),('Standard','None',-0.35),('AgX','AgX - Punchy',0.15)]):
    try:
        s.view_settings.view_transform=vt
        s.view_settings.look=look
        s.view_settings.exposure=exp
        s.render.filepath=os.path.join(outdir,f"vt_{i}_{vt.split()[0]}.png")
        bpy.ops.render.render(write_still=True)
        print('OK',vt,look,exp)
    except Exception as e:
        print('ERR',vt,e)

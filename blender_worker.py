import os
import sys
import time
import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
f_start = int(argv[0])
f_end = int(argv[1])
out_mp4 = argv[2]
res_w = int(argv[3])
res_h = int(argv[4])
test_mode = argv[5].lower() == "true"

sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x = res_w
sc.render.resolution_y = res_h
sc.render.resolution_percentage = 100
sc.render.fps = 24
sc.eevee.taa_render_samples = 4
sc.eevee.use_taa_reprojection = False
sc.eevee.shadow_step_count = 2
sc.eevee.shadow_resolution_scale = 0.5
sc.eevee.gi_diffuse_bounces = 0
sc.eevee.use_raytracing = False
if hasattr(sc.eevee, "use_shadow_jitter_overblur"):
    sc.eevee.use_shadow_jitter_overblur = False
sc.view_settings.view_transform = "AgX"

for o in bpy.data.objects:
    if o.type == "LIGHT":
        if o.data.type == "POINT":
            o.data.use_custom_distance = True
            o.data.cutoff_distance = 12.0
        if o.name not in ("Light_Moon_Sun", "Light_Day_Sun", "Light_Hosp_Main"):
            o.data.use_shadow = False

out_dir = os.path.dirname(out_mp4) or "."
os.makedirs(out_dir, exist_ok=True)

if test_mode:
    sc.render.image_settings.media_type = "IMAGE"
    sc.render.image_settings.file_format = "PNG"
    for name, fr in [("test_01_cold", 815), ("test_02_mirror", 2528), ("test_03_ej", 3481), ("test_04_car", 5872)]:
        sc.frame_set(fr)
        sc.render.filepath = os.path.join(out_dir, f"{name}.png")
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"TEST STILL {name} (f={fr}) took {time.time() - t0:.2f}s")

sc.render.image_settings.media_type = "VIDEO"
sc.render.ffmpeg.format = "MPEG4"
sc.render.ffmpeg.codec = "H264"
sc.render.ffmpeg.constant_rate_factor = "HIGH"
sc.render.ffmpeg.ffmpeg_preset = "REALTIME"
sc.render.filepath = out_mp4

sc.frame_start = f_start
sc.frame_end = f_end
t0 = time.time()
bpy.ops.render.render(animation=True)
dt = time.time() - t0
n_frames = f_end - f_start + 1
print(f"CHUNK DONE {f_start}..{f_end} ({n_frames}f) in {dt:.1f}s ({dt / n_frames:.3f} s/frame) -> {out_mp4}")

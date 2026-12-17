import json
import os
import subprocess
import sys

chunks_dir = sys.argv[1]
jobs_count = int(sys.argv[2])

tl = json.load(open("timeline.json", encoding="utf-8"))
total_frames = int(tl["total_frames"])

part_files = []
total_packets = 0
for idx in range(jobs_count):
    p = os.path.join(chunks_dir, f"part_{idx:02d}.mp4")
    if not os.path.exists(p):
        raise FileNotFoundError(f"Missing chunk: {p}")
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets",
         "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", p],
        capture_output=True, text=True, check=True
    )
    cnt = int(r.stdout.strip())
    total_packets += cnt
    part_files.append((p, cnt))
    print(f"Verified {os.path.basename(p)}: {cnt} frames")

if total_packets != total_frames:
    raise RuntimeError(f"Frame mismatch across chunks: got {total_packets}, expected {total_frames}")

os.makedirs("final", exist_ok=True)
concat_txt = "final/concat_list.txt"
with open(concat_txt, "w", encoding="utf-8") as fh:
    for p, _ in part_files:
        fh.write(f"file '{os.path.abspath(p)}'\n")

raw_concat = "final/raw_concat.mp4"
subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_txt, "-c", "copy", raw_concat], check=True)

out_mp4 = "final/Beast_of_Christmas_Past_YouTube_1920x1080.mp4"
subprocess.run([
    "ffmpeg", "-y",
    "-i", raw_concat,
    "-i", "final_audio_48k.m4a",
    "-i", "The_Beast_of_Christmas_Past_English.srt",
    "-map", "0:v:0",
    "-map", "1:a:0",
    "-map", "2:s:0",
    "-vf", "scale=1920:1080:flags=lanczos,unsharp=3:3:0.35",
    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
    "-c:a", "copy",
    "-c:s", "mov_text", "-metadata:s:s:0", "language=eng",
    "-movflags", "+faststart",
    "-shortest",
    out_mp4,
], check=True)

os.remove(raw_concat)

# Extract 4 verification frames & run ffprobe quality report
for label, ts in [("spot_01_cold", 14), ("spot_02_inst", 46), ("spot_03_krampus", 645), ("spot_04_scar", 1198)]:
    subprocess.run([
        "ffmpeg", "-y", "-ss", str(ts), "-i", out_mp4, "-frames:v", "1", f"final/{label}.png", "-loglevel", "error"
    ], check=True)

probe = subprocess.run([
    "ffprobe", "-v", "error",
    "-show_entries", "format=duration,size,bit_rate:stream=index,codec_type,codec_name,width,height,r_frame_rate,nb_frames,sample_rate,channels",
    "-of", "default=noprint_wrappers=0", out_mp4
], capture_output=True, text=True, check=True)

report = f"TOTAL CHUNKS: {jobs_count}\nTOTAL VIDEO PACKETS: {total_packets}/{total_frames}\n\n{probe.stdout}"
with open("final/QUALITY_REPORT.txt", "w", encoding="utf-8") as fh:
    fh.write(report)
print(report)

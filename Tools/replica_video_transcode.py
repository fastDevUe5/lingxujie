"""LXJ-463 follow-up probe: build an H.264/AAC MP4 from the research 4V artifacts and check it.

The raw MPEG-1 Program Stream cannot be opened by Windows Media Foundation (LXJ-463), but WMF
does open a derived H.264/AAC MP4. This tool rebuilds that derived file from the hash-pinned
research outputs (read-only) and verifies it by decoding it back.

    $env:PYTHONPATH='C:\\Users\\tk\\Desktop\\moxiang-study\\.scratch\\pylibs'
    & 'C:\\Users\\tk\\.dsh\\dsh-runtimes\\dsh-primary-runtime\\dependencies\\python\\python.exe' `
        Tools\\replica_video_transcode.py

Needs numpy and PyAV 19.1.0 (the DSH Python has numpy; the research wheel is in PYTHONPATH).
The project's `py` (3.12.10) has no numpy, so `py Tools\\replica_video_transcode.py` fails at
`import numpy`.

Inputs (research area, read-only):
  Reports/video-pcm.json         0646AAD2...F626C
  extracted/video-pcm/Intro.video.es  A5C3717A...D06C62  (19,200,552 bytes, 1,747 frames, 720x540)
  extracted/video-pcm/Intro.audio.mp2 04244774...87DE747  (933,303 bytes, 44.1 kHz stereo)

Output: Saved/ReplicaVideo/transcode/Intro.h264.mp4 (derived copy, **not** an imported asset and
not committed).  Encoders: libx264 (crf 18, preset medium) and AAC 192 kbit/s, both from the
PyAV 19.1.0 wheel (sha256 08f65c24..., pinned by research block 4U).

This is a feasibility probe for the owner's option (1), not a delivery: no UE asset and no player
are created here.
"""

import hashlib
import json
import os
import sys
from fractions import Fraction

import av
import numpy as np

RESEARCH_ROOT = r"C:\Users\tk\Desktop\moxiang-study"
REPORT = os.path.join(RESEARCH_ROOT, "Reports", "video-pcm.json")
VIDEO_ES = os.path.join(RESEARCH_ROOT, "extracted", "video-pcm", "Intro.video.es")
AUDIO_ES = os.path.join(RESEARCH_ROOT, "extracted", "video-pcm", "Intro.audio.mp2")
EXPECTED = {
    REPORT: "0646aad2f73c53eb38cd3c97fe18917018fb6d1787c7046f160f8cd2d41f626c",
    VIDEO_ES: "a5c3717abf57495e1bcd044991f06287da3aaf5c5d53e9a561b794bafcd06c62",
    AUDIO_ES: "04244774fb8ee79842bb61064bfee17e790f3e17828cf9ec4df518a9087de747",
}
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(PROJECT_ROOT, "Saved", "ReplicaVideo", "transcode")
OUTPUT = os.path.join(OUTPUT_DIR, "Intro.h264.mp4")
REPORT_OUT = os.path.join(OUTPUT_DIR, "transcode.json")
FRAMES = 1747
WIDTH, HEIGHT = 720, 540
FPS = Fraction(30000, 1001)
AUDIO_RATE = 44100
AUDIO_CHANNELS = 2
AUDIO_SAMPLES = 2572416


def log(message):
    print(message, flush=True)


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def check_inputs():
    problems = []
    for path, expected in EXPECTED.items():
        if not os.path.isfile(path):
            problems.append("missing: %s" % path)
        elif sha256_file(path) != expected:
            problems.append("hash differs: %s" % path)
    return problems


def decode_audio(blob):
    codec = av.CodecContext.create("mp2", "r")
    chunks = []
    offset = 0
    while offset + 4 <= len(blob):
        head = blob[offset:offset + 4]
        if head[0] != 0xFF or (head[1] & 0xE0) != 0xE0:
            break
        padding = (head[2] >> 1) & 1
        size = 144 * 128000 // AUDIO_RATE + padding
        for frame in codec.decode(av.Packet(blob[offset:offset + size])):
            chunks.append(frame.to_ndarray())
        offset += size
    for frame in codec.decode(None):
        chunks.append(frame.to_ndarray())
    pcm = np.concatenate(chunks, axis=1)
    return pcm, offset


def encode():
    audio_blob = open(AUDIO_ES, "rb").read()
    pcm, consumed = decode_audio(audio_blob)
    if pcm.shape != (AUDIO_CHANNELS, AUDIO_SAMPLES) or pcm.dtype != np.int16:
        raise ValueError("unexpected audio PCM %r %s" % (pcm.shape, pcm.dtype))
    if consumed != 933302:
        raise ValueError("MP2 consumed %d bytes, expected 933302" % consumed)

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out = av.open(OUTPUT, "w")
    ov = out.add_stream("libx264", rate=FPS)
    ov.cctx.width = WIDTH
    ov.cctx.height = HEIGHT
    ov.cctx.pix_fmt = "yuv420p"
    ov.cctx.options = {"crf": "18", "preset": "medium", "threads": "8"}
    oa = out.add_stream("aac", rate=AUDIO_RATE)
    oa.cctx.layout = "stereo"
    oa.cctx.bit_rate = 192000

    audio_f = pcm.astype(np.float32) / 32768.0
    for start in range(0, pcm.shape[1], 1024):
        block = audio_f[:, start:start + 1024]
        if block.shape[1] < 1024:
            block = np.pad(block, ((0, 0), (0, 1024 - block.shape[1])))
        frame = av.AudioFrame.from_ndarray(np.ascontiguousarray(block), format="fltp", layout="stereo")
        frame.sample_rate = AUDIO_RATE
        frame.pts = start
        frame.time_base = Fraction(1, AUDIO_RATE)
        for packet in oa.encode(frame):
            out.mux(packet)
    for packet in oa.encode(None):
        out.mux(packet)

    vin = av.open(VIDEO_ES, format="mpegvideo")
    vs = vin.streams.video[0]
    vs.codec_context.thread_type = "NONE"
    index = 0
    for frame in vin.decode(vs):
        if (frame.width, frame.height) != (WIDTH, HEIGHT):
            raise ValueError("frame %d has unexpected size" % index)
        frame.pts = index * 1001
        frame.time_base = Fraction(1, 30000)
        for packet in ov.encode(frame):
            out.mux(packet)
        index += 1
    for packet in ov.encode(None):
        out.mux(packet)
    vin.close()
    out.close()
    return index


def verify():
    container = av.open(OUTPUT)
    video = [stream for stream in container.streams if stream.type == "video"]
    audio = [stream for stream in container.streams if stream.type == "audio"]
    if len(video) != 1 or len(audio) != 1:
        raise ValueError("expected 1 video + 1 audio stream")
    v = video[0]
    a = audio[0]
    dims = (int(v.cctx.width), int(v.cctx.height))
    video_name = v.cctx.name
    audio_name = a.cctx.name
    frame_rate = str(v.average_rate)
    sample_rate = int(a.cctx.sample_rate)
    channels = int(a.cctx.channels)
    duration = float(container.duration / 1000000.0) if container.duration else None
    frames = sum(1 for _ in container.decode(v))
    container.close()
    container = av.open(OUTPUT)
    a = [stream for stream in container.streams if stream.type == "audio"][0]
    samples = sum(frame.samples for frame in container.decode(a))
    container.close()
    return {
        "video_codec": video_name,
        "audio_codec": audio_name,
        "width": dims[0],
        "height": dims[1],
        "frame_rate": frame_rate,
        "video_frames": frames,
        "audio_sample_rate": sample_rate,
        "audio_channels": channels,
        "audio_samples": samples,
        "duration_seconds": duration,
    }


def main():
    problems = check_inputs()
    if problems:
        for problem in problems:
            log("  PROBLEM: %s" % problem)
        log("TRANSCODE: FAIL (inputs)")
        return 1
    frames = encode()
    info = verify()
    ok = (frames == FRAMES and info["video_frames"] == FRAMES
          and (info["width"], info["height"]) == (WIDTH, HEIGHT)
          and info["audio_samples"] >= AUDIO_SAMPLES
          and info["audio_sample_rate"] == AUDIO_RATE
          and info["audio_channels"] == AUDIO_CHANNELS)
    report = {
        "inputs": {path: EXPECTED[path] for path in EXPECTED},
        "output": {
            "path": os.path.relpath(OUTPUT, PROJECT_ROOT).replace("\\", "/"),
            "bytes": os.path.getsize(OUTPUT),
            "sha256": sha256_file(OUTPUT),
        },
        "expected": {"frames": FRAMES, "width": WIDTH, "height": HEIGHT,
                     "audio_samples": AUDIO_SAMPLES, "audio_rate": AUDIO_RATE},
        "measured": info,
        "ok": bool(ok),
    }
    with open(REPORT_OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    log("TRANSCODE_OUTPUT: %s (%d bytes, sha256 %s)"
        % (report["output"]["path"], report["output"]["bytes"], report["output"]["sha256"]))
    log("TRANSCODE_VIDEO: %s %dx%d %s frames=%d"
        % (info["video_codec"], info["width"], info["height"], info["frame_rate"], info["video_frames"]))
    log("TRANSCODE_AUDIO: %s %d Hz %d ch samples=%d"
        % (info["audio_codec"], info["audio_sample_rate"], info["audio_channels"], info["audio_samples"]))
    log("TRANSCODE_DURATION: %s" % info["duration_seconds"])
    log("TRANSCODE: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

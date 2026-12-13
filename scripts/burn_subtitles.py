#!/usr/bin/env python3
"""영상에 SRT 또는 ASS 자막을 입혀(번인) 새 MP4를 만듭니다. 원본은 수정하지 않습니다.

사용법 (프로젝트 폴더에서):
    .venv/bin/python scripts/burn_subtitles.py input/내영상.mp4 subtitles/내영상.zh.srt
    .venv/bin/python scripts/burn_subtitles.py input/내영상.mp4 subtitles/내영상.ko.srt --font ko

결과: output/<영상이름>_subtitled.mp4  (같은 이름이 있으면 _2, _3 ... 을 붙여 새로 만듦)
- SRT는 --font 로 고른 폰트(zh=Noto Sans CJK SC, ko=Noto Sans CJK KR), 흰 글씨+검은 테두리로 입힘
- ASS는 파일 안에 적힌 스타일을 그대로 사용
"""
import argparse
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "fonts")
OUT = os.path.join(ROOT, "output")
FONT_NAMES = {"zh": "Noto Sans CJK SC", "ko": "Noto Sans CJK KR"}


def free_path(path):
    if not os.path.exists(path):
        return path
    base, ext = os.path.splitext(path)
    n = 2
    while os.path.exists(f"{base}_{n}{ext}"):
        n += 1
    return f"{base}_{n}{ext}"


def esc(p):
    return p.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


def main():
    ap = argparse.ArgumentParser(description="자막 번인")
    ap.add_argument("video")
    ap.add_argument("subs", help=".srt 또는 .ass")
    ap.add_argument("--font", choices=FONT_NAMES, default="zh", help="SRT용 폰트 (기본 zh)")
    ap.add_argument("--size", type=int, default=11, help="SRT 글자 크기 (기본 11, 세로영상 기준 약 70px)")
    a = ap.parse_args()
    for p in (a.video, a.subs):
        if not os.path.isfile(p):
            sys.exit(f"파일을 찾을 수 없습니다: {p}")

    sub = os.path.abspath(a.subs)
    if sub.lower().endswith(".ass"):
        vf = f"ass='{esc(sub)}':fontsdir='{esc(FONTS)}'"
    else:
        style = (f"FontName={FONT_NAMES[a.font]},FontSize={a.size},Bold=1,"
                 f"PrimaryColour=&H00FFFFFF,OutlineColour=&H00202020,Outline=1,Shadow=0,MarginV=40")
        vf = f"subtitles='{esc(sub)}':fontsdir='{esc(FONTS)}':charenc=UTF-8:force_style='{style}'"

    os.makedirs(OUT, exist_ok=True)
    name = os.path.splitext(os.path.basename(a.video))[0]
    out = free_path(os.path.join(OUT, f"{name}_subtitled.mp4"))
    cmd = ["ffmpeg", "-hide_banner", "-n", "-i", a.video, "-vf", vf,
           "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out]
    print("실행:", " ".join(cmd))
    code = subprocess.call(cmd)
    if code == 0:
        print(f"완료: {os.path.relpath(out, ROOT)}")
    sys.exit(code)


if __name__ == "__main__":
    main()

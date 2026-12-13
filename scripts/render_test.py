#!/usr/bin/env python3
"""3초 테스트 MP4를 만들어 중국어(간체)·한국어 자막 렌더링을 검사합니다.

사용법 (프로젝트 폴더에서):
    .venv/bin/python scripts/render_test.py

만드는 파일 (tests/ 폴더, 이미 있으면 덮어쓰지 않고 이름 뒤에 번호를 붙임):
    test_zh_ko.ass / test_zh_ko.srt      테스트 자막
    test_zh_ko_ass.mp4                   ASS 자막을 입힌 3초 영상
    test_zh_ko_srt.mp4                   SRT 자막을 입힌 3초 영상
    frames/*.png                         확인용 프레임
    report.txt                           자동 검사 결과
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "fonts")
TESTS = os.path.join(ROOT, "tests")

ZH_FONT = "Noto Sans CJK SC"   # 중국어 간체
KO_FONT = "Noto Sans CJK KR"   # 한국어
W, H, DUR = 1080, 1920, 3

ZH_LINES = ["你好，世界！自动剪辑测试", "简体中文：视频·字幕·说话·谢谢"]
KO_LINES = ["안녕하세요! 자동 편집 테스트", "한국어: 똠방각하 뷁 읽기 쉬운 자막"]


def free_path(path):
    """기존 파일을 덮어쓰지 않도록, 있으면 _2, _3 ... 을 붙인 새 이름을 돌려줍니다."""
    if not os.path.exists(path):
        return path
    base, ext = os.path.splitext(path)
    n = 2
    while os.path.exists(f"{base}_{n}{ext}"):
        n += 1
    return f"{base}_{n}{ext}"


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def write_subs(ass_path, srt_path):
    ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: ZH,{ZH_FONT},72,&H00FFFFFF,&H00FFFFFF,&H00202020,&H80000000,-1,0,0,0,100,100,2,0,1,5,2,8,80,80,360,1
Style: KO,{KO_FONT},68,&H0000E5FF,&H00FFFFFF,&H00202020,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,2,80,80,420,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:03.00,ZH,,0,0,0,,{ZH_LINES[0]}\\N{ZH_LINES[1]}
Dialogue: 0,0:00:00.00,0:00:03.00,KO,,0,0,0,,{KO_LINES[0]}\\N{KO_LINES[1]}
"""
    srt = (
        "1\n00:00:00,000 --> 00:00:01,500\n" + "\n".join(ZH_LINES) + "\n\n"
        "2\n00:00:01,500 --> 00:00:03,000\n" + "\n".join(KO_LINES) + "\n"
    )
    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(ass)
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write(srt)


def esc(p):
    """FFmpeg 필터 안에 넣을 경로 이스케이프."""
    return p.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


def render(sub_filter, out):
    # 배경: 색 그라데이션 + 움직이는 패턴(자막과 겹쳐도 읽히는지 확인), 1kHz 테스트음
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "verbose", "-n",
        "-f", "lavfi", "-i", f"gradients=s={W}x{H}:d={DUR}:r=30:c0=0x1d3557:c1=0xe76f51:speed=0.02:seed=7",
        "-f", "lavfi", "-i", f"sine=frequency=1000:sample_rate=48000:duration={DUR}",
        "-vf", sub_filter,
        "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p", "-crf", "18",
        "-c:a", "aac", "-b:a", "128k", "-ac", "2",
        "-movflags", "+faststart", "-t", str(DUR), out,
    ]
    return run(cmd)


def probe(path):
    code, out, err = run(["ffprobe", "-v", "error", "-print_format", "json",
                          "-show_streams", "-show_format", path])
    return json.loads(out) if code == 0 else None


def glyph_check():
    """폰트 파일에 자막의 모든 글자가 들어 있는지 검사(없으면 □ 로 깨짐)."""
    from fontTools.ttLib import TTCollection
    coll = TTCollection(os.path.join(FONTS, "NotoSansCJK-Bold.ttc"))
    faces = {f["name"].getDebugName(1): f for f in coll.fonts}
    missing = {}
    for fam, lines in ((ZH_FONT, ZH_LINES), (KO_FONT, KO_LINES)):
        cmap = faces[fam].getBestCmap()
        miss = sorted({c for c in "".join(lines) if not c.isspace() and ord(c) not in cmap})
        missing[fam] = miss
    return missing


def text_drawn(frame_png, bg_png):
    """자막 프레임과 자막 없는 배경 프레임을 비교해 위/아래 자막 영역에 실제로 글자가 그려졌는지 확인."""
    import numpy as np
    from PIL import Image
    a = np.asarray(Image.open(frame_png).convert("L"), dtype=np.int16)
    b = np.asarray(Image.open(bg_png).convert("L"), dtype=np.int16)
    diff = np.abs(a - b) > 40
    top = diff[300:700].mean()      # 중국어 자막 영역
    bottom = diff[1250:1550].mean()  # 한국어 자막 영역
    return float(top), float(bottom)


def main():
    os.makedirs(os.path.join(TESTS, "frames"), exist_ok=True)
    report = []
    ok = True

    ass_p = free_path(os.path.join(TESTS, "test_zh_ko.ass"))
    srt_p = free_path(os.path.join(TESTS, "test_zh_ko.srt"))
    write_subs(ass_p, srt_p)

    missing = glyph_check()
    for fam, miss in missing.items():
        report.append(f"[글자 포함 검사] {fam}: " + ("모든 글자 있음" if not miss else f"없는 글자 {miss}"))
        ok &= not miss

    fd = esc(FONTS)
    jobs = [
        ("ASS", f"ass='{esc(ass_p)}':fontsdir='{fd}'", free_path(os.path.join(TESTS, "test_zh_ko_ass.mp4"))),
        ("SRT", f"subtitles='{esc(srt_p)}':fontsdir='{fd}':charenc=UTF-8:"
                f"force_style='FontName={ZH_FONT},FontSize=11,Bold=1,Outline=1,MarginV=60'",
         free_path(os.path.join(TESTS, "test_zh_ko_srt.mp4"))),
        ("배경(자막 없음)", "null", free_path(os.path.join(TESTS, "frames", "_background.mp4"))),
    ]
    outputs = {}
    for name, flt, out in jobs:
        code, _, err = render(flt, out)
        glyph_warn = [l for l in err.splitlines() if re.search(r"Glyph 0x[0-9A-Fa-f]+ not found", l)]
        font_lines = sorted({l.split("] ", 1)[-1] for l in err.splitlines() if "fontselect:" in l})
        report.append(f"[렌더링 {name}] 종료코드 {code} -> {os.path.relpath(out, ROOT)}")
        for l in font_lines:
            report.append(f"    사용 폰트 {l}")
        if glyph_warn:
            report.append(f"    경고: 폰트에 없는 글자 {len(glyph_warn)}건 -> {glyph_warn[:3]}")
        if code != 0:
            report.append("    FFmpeg 오류:\n" + "\n".join(err.splitlines()[-15:]))
        ok &= code == 0 and not glyph_warn
        outputs[name] = out

    for name in ("ASS", "SRT"):
        info = probe(outputs[name])
        if not info:
            report.append(f"[ffprobe {name}] 읽기 실패"); ok = False; continue
        v = next(s for s in info["streams"] if s["codec_type"] == "video")
        a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
        dur = float(info["format"]["duration"])
        good = (v["codec_name"] == "h264" and v["width"] == W and v["height"] == H
                and v["pix_fmt"] == "yuv420p" and abs(dur - DUR) < 0.1 and a is not None)
        report.append(f"[ffprobe {name}] {v['codec_name']} {v['width']}x{v['height']} {v['pix_fmt']} "
                      f"{v['r_frame_rate']}fps, 오디오 {a['codec_name'] if a else '없음'}, 길이 {dur:.3f}s -> "
                      + ("정상" if good else "이상"))
        ok &= good

    # 프레임 추출 및 글자가 실제로 그려졌는지 검사
    for t in (0.5, 2.5):
        bg = os.path.join(TESTS, "frames", f"_bg_{t}.png")
        run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", outputs["배경(자막 없음)"], "-frames:v", "1", bg])
        for name in ("ASS", "SRT"):
            png = free_path(os.path.join(TESTS, "frames", f"{name.lower()}_{t}s.png"))
            code, _, err = run(["ffmpeg", "-v", "error", "-n", "-ss", str(t), "-i", outputs[name],
                                "-frames:v", "1", png])
            top, bottom = text_drawn(png, bg)
            if name == "ASS":
                drawn = top > 0.01 and bottom > 0.01
                where = f"위(중국어) {top:.1%}, 아래(한국어) {bottom:.1%}"
            else:
                drawn = bottom > 0.01
                where = f"아래 자막 영역 {bottom:.1%}"
            report.append(f"[프레임 {name} {t}s] {os.path.relpath(png, ROOT)}: 글자 픽셀 {where} -> "
                          + ("글자 그려짐" if drawn else "글자 없음!"))
            ok &= code == 0 and drawn
        os.remove(bg)
    os.remove(outputs["배경(자막 없음)"])

    report.append("")
    report.append("종합 결과: " + ("통과 (자막 렌더링 환경 정상)" if ok else "실패 - 위 항목 확인 필요"))
    rp = free_path(os.path.join(TESTS, "report.txt"))
    with open(rp, "w", encoding="utf-8") as f:
        f.write("\n".join(report) + "\n")
    print("\n".join(report))
    print(f"\n보고서: {os.path.relpath(rp, ROOT)}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

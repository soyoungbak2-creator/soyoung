#!/usr/bin/env python3
"""로컬 Whisper로 영상/음성의 말소리를 자막(SRT)으로 만듭니다. 인터넷에 음성을 올리지 않습니다.

사용법 (프로젝트 폴더에서):
    .venv/bin/python scripts/transcribe.py input/내영상.mp4            # 언어 자동 감지
    .venv/bin/python scripts/transcribe.py input/내영상.mp4 --lang zh  # 중국어(간체로 출력 유도)
    .venv/bin/python scripts/transcribe.py input/내영상.mp4 --lang ko  # 한국어

결과: subtitles/<영상이름>.<언어>.srt  (같은 이름이 있으면 _2, _3 ... 을 붙여 새로 만듦)
모델: models/whisper/ 에 저장된 모델만 사용 (기본 small)
"""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(ROOT, "models", "whisper")
SUBS = os.path.join(ROOT, "subtitles")

PROMPTS = {
    # 중국어는 번체로 나오는 경우가 있어 간체 문장을 예시로 줘서 간체 출력을 유도
    "zh": "以下是普通话的句子，请使用简体中文。",
    "ko": "다음은 한국어 문장입니다.",
}


def free_path(path):
    if not os.path.exists(path):
        return path
    base, ext = os.path.splitext(path)
    n = 2
    while os.path.exists(f"{base}_{n}{ext}"):
        n += 1
    return f"{base}_{n}{ext}"


def ts(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def main():
    ap = argparse.ArgumentParser(description="로컬 Whisper 자막 생성")
    ap.add_argument("media", help="영상 또는 음성 파일 경로")
    ap.add_argument("--lang", default=None, help="zh(중국어), ko(한국어) 등. 생략하면 자동 감지")
    ap.add_argument("--model", default="small", help="models/whisper 안의 모델 이름 (기본 small)")
    a = ap.parse_args()

    if not os.path.isfile(a.media):
        sys.exit(f"파일을 찾을 수 없습니다: {a.media}")
    model_file = os.path.join(MODELS, f"{a.model}.pt")
    if not os.path.isfile(model_file):
        sys.exit(f"모델 파일이 없습니다: {model_file}\n"
                 f"README_자동편집환경.md 의 '모델 다시 받기'를 참고하세요.")

    import whisper  # 무거운 라이브러리라 여기서 불러옴
    print(f"모델 불러오는 중: {a.model} (CPU)")
    model = whisper.load_model(model_file, device="cpu")
    print("음성 인식 중... (영상 1분당 CPU로 수십 초~몇 분 걸릴 수 있음)")
    result = model.transcribe(
        a.media, language=a.lang, fp16=False, verbose=False,
        initial_prompt=PROMPTS.get(a.lang),
    )
    lang = a.lang or result.get("language", "xx")

    os.makedirs(SUBS, exist_ok=True)
    name = os.path.splitext(os.path.basename(a.media))[0]
    out = free_path(os.path.join(SUBS, f"{name}.{lang}.srt"))
    with open(out, "w", encoding="utf-8") as f:
        for i, seg in enumerate(result["segments"], 1):
            f.write(f"{i}\n{ts(seg['start'])} --> {ts(seg['end'])}\n{seg['text'].strip()}\n\n")
    print(f"감지/지정 언어: {lang}, 자막 {len(result['segments'])}줄")
    print(f"저장: {os.path.relpath(out, ROOT)}")


if __name__ == "__main__":
    main()

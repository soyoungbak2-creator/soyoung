# 영상 자동 편집 환경 (중국어 간체 · 한국어 자막)

## 폴더 구조

```
soyoung/
├── input/       ← ① 편집할 원본 영상을 여기에 넣으세요 (git에는 올라가지 않음)
├── subtitles/   ← ② Whisper가 만든 자막(.srt)과 직접 고친 자막(.srt/.ass)
├── output/      ← ③ 완성된 MP4 (기존 퍼피 요가 결과물은 그대로 유지)
├── work/        ← 중간 작업 파일 (지워도 되는 임시 파일, git 제외)
├── fonts/       ← 자막 폰트 Noto Sans CJK SC / KR
├── models/      ← 로컬 Whisper 모델 (small.pt, git 제외)
├── scripts/     ← 자동화 스크립트
│   ├── check_env.sh        환경 점검
│   ├── render_test.py      3초 자막 테스트 영상 렌더링 + 자동 검사
│   ├── transcribe.py       로컬 Whisper 음성 인식 → SRT
│   └── burn_subtitles.py   영상에 자막 입히기 → output/
├── tests/       ← 환경 테스트 결과 (테스트 MP4, 확인용 프레임, report.txt)
└── .venv/       ← Python 가상환경 (Whisper 설치 위치, git 제외)
```

모든 스크립트는 **기존 파일을 덮어쓰지 않습니다.** 같은 이름이 있으면 `_2`, `_3`을 붙여 새 파일로 저장합니다.
원본 영상은 읽기만 합니다.

## 설치된 것

| 항목 | 내용 |
|---|---|
| 운영체제 | Ubuntu 24.04.5 LTS (x86_64), 클라우드 작업 환경 |
| FFmpeg / FFprobe | 6.1.1 (Ubuntu 공식 패키지), `/usr/bin/ffmpeg`, `/usr/bin/ffprobe` |
| 자막 렌더링 | libass, freetype, fontconfig, fribidi, harfbuzz 포함 → `ass`, `subtitles` 필터로 ASS·SRT 모두 번인 가능 |
| 폰트 | `Noto Sans CJK SC`(중국어 간체), `Noto Sans CJK KR`(한국어), Ubuntu 공식 `fonts-noto-cjk` |
| Python | 3.13, 가상환경 `.venv/` |
| 음성 인식 | `openai-whisper` 20250625 (OpenAI 공식 오픈소스, **내 컴퓨터 CPU에서 실행**), 모델 `small`(461MB) |

유료 API는 쓰지 않으며, 음성은 외부로 업로드하지 않습니다. 인터넷은 처음에 프로그램과 모델 파일을 **내려받을 때만** 썼습니다.

## 사용 순서

```bash
cd /home/user/soyoung

# 0) 환경 점검 (모두 정상인지)
bash scripts/check_env.sh

# 1) 원본 영상을 input/ 에 넣기  (예: input/vlog01.mov)

# 2) 말소리를 자막으로 (언어를 알면 --lang 지정이 더 정확)
.venv/bin/python scripts/transcribe.py input/vlog01.mov --lang zh   # 중국어 → subtitles/vlog01.zh.srt
.venv/bin/python scripts/transcribe.py input/vlog01.mov --lang ko   # 한국어 → subtitles/vlog01.ko.srt

# 3) subtitles/ 의 .srt 를 메모장 등으로 열어 오타·줄바꿈 수정

# 4) 자막 입히기
.venv/bin/python scripts/burn_subtitles.py input/vlog01.mov subtitles/vlog01.zh.srt --font zh
#   → output/vlog01_subtitled.mp4
```

## 테스트 결과 (tests/)

- `tests/test_zh_ko_ass.mp4`: ASS 자막(위: 중국어 간체 흰색, 아래: 한국어 노란색), 3초, 1080×1920, H.264/yuv420p, AAC
- `tests/test_zh_ko_srt.mp4`: SRT 자막(0~1.5초 중국어, 1.5~3초 한국어)
- `tests/frames/*.png`: 0.5초·2.5초 프레임. 직접 열어 확인 가능
- `tests/report.txt`: 자동 검사 결과. 모든 글자가 폰트에 있는지, FFmpeg 오류·"글자 없음" 경고, 영상 규격, 실제로 글자가 그려졌는지 → **통과**
- 다시 검사하려면: `.venv/bin/python scripts/render_test.py`

## 참고 · 주의

- **Whisper 정확도**: 프로그램 동작은 확인했습니다. 다만 이 폴더에는 또렷한 중국어·한국어 말소리가 담긴 영상이 없어 인식 정확도까지는 검증하지 못했습니다. 기존 퍼피 요가 영상은 대부분 음악이라 의미 없는 문장이 나왔습니다. 음악만 있는 구간에서 Whisper가 없는 말을 지어내는 일이 있으니 결과 자막은 꼭 한 번 읽어 보세요.
- **속도**: CPU만 사용하므로 `small` 모델로 영상 1분에 대략 수십 초~몇 분이 걸립니다.
- **중국어 번체/간체**: `--lang zh`를 주면 간체로 나오도록 유도합니다. 그래도 번체가 섞이면 직접 고쳐 주세요.
- **SRT 글자 크기**: `burn_subtitles.py --size 11`이 세로 영상(1920px) 기준 약 70px입니다. 크게 하려면 숫자를 키우세요.

## 모델 다시 받기

`models/`는 git에 올리지 않으므로 새 작업 환경에서는 다시 받아야 합니다(`openaipublic.azureedge.net` 접속 필요).

```bash
.venv/bin/python -c "import whisper; whisper.load_model('small', download_root='models/whisper', device='cpu')"
```

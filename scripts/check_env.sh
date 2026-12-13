#!/usr/bin/env bash
# 영상 자동 편집 환경 점검. 사용법 (프로젝트 폴더에서): bash scripts/check_env.sh
cd "$(dirname "$0")/.." || exit 1
ok=1
say() { printf '%-28s %s\n' "$1" "$2"; }

say "운영체제" "$(. /etc/os-release && echo "$PRETTY_NAME") ($(uname -m))"
say "여유 저장공간" "$(df -h . | awk 'NR==2{print $4" 남음 / 전체 "$2}')"

for b in ffmpeg ffprobe; do
  if p=$(command -v $b); then say "$b 경로" "$p ($($b -version | head -1 | cut -d' ' -f3))"
  else say "$b" "없음"; ok=0; fi
done

cfg=$(ffmpeg -hide_banner -buildconf 2>/dev/null)
for lib in libass libfreetype libfontconfig libfribidi libharfbuzz libx264; do
  grep -q -- "--enable-$lib" <<<"$cfg" && say "  $lib" "지원" || { say "  $lib" "미지원"; ok=0; }
done
flt=$(ffmpeg -hide_banner -filters 2>/dev/null)
for f in ass subtitles; do
  grep -qE " $f +V->V" <<<"$flt" && say "  필터 $f" "있음" || { say "  필터 $f" "없음"; ok=0; }
done

for fam in "Noto Sans CJK SC" "Noto Sans CJK KR"; do
  fc-list : family | grep -qx "$fam" && say "폰트 $fam" "설치됨(시스템)" || { say "폰트 $fam" "없음"; ok=0; }
done
ls fonts/NotoSansCJK-*.ttc >/dev/null 2>&1 && say "프로젝트 fonts/" "$(ls fonts | tr '\n' ' ')" || { say "프로젝트 fonts/" "비어 있음"; ok=0; }

if [ -x .venv/bin/python ]; then
  say "Python(.venv)" "$(.venv/bin/python --version 2>&1)"
  v=$(.venv/bin/python -c 'import importlib.metadata as m; print(m.version("openai-whisper"))' 2>/dev/null) \
    && say "  openai-whisper" "$v" || { say "  openai-whisper" "없음"; ok=0; }
else say "Python(.venv)" "없음"; ok=0; fi
ls models/whisper/*.pt >/dev/null 2>&1 && say "Whisper 모델" "$(cd models/whisper && ls -1 *.pt | tr '\n' ' ')" || { say "Whisper 모델" "없음"; ok=0; }

echo
[ $ok = 1 ] && echo "결과: 모두 정상" || { echo "결과: 빠진 항목이 있습니다 (README_자동편집환경.md 참고)"; exit 1; }

# fonts

자막 번인에 쓰는 폰트를 두는 곳입니다. 스크립트는 FFmpeg에 `fontsdir=fonts`로 이 폴더를 알려 줍니다.

| 파일 | 자막에서 쓰는 이름 | 용도 |
|---|---|---|
| NotoSansCJK-Bold.ttc / NotoSansCJK-Regular.ttc | `Noto Sans CJK SC` | 중국어 간체 |
| (같은 파일) | `Noto Sans CJK KR` | 한국어 |

- 출처: Ubuntu 공식 패키지 `fonts-noto-cjk`(Google·Adobe Noto CJK, SIL Open Font License 1.1). 상업적 사용 가능.
- `Noto Sans CJK SC`는 Google Fonts의 "Noto Sans SC"와 글자 모양이 같은 폰트이며, 한자·한글·가나가 모두 들어 있습니다.
- .ttc 파일은 용량이 커서(각 약 20MB) git에 올리지 않습니다. 없으면 `cp /usr/share/fonts/opentype/noto/NotoSansCJK-{Regular,Bold}.ttc fonts/` 로 다시 복사하세요.
- 다른 폰트를 쓰려면 .ttf/.otf 파일을 이 폴더에 넣고, ASS 스타일의 Fontname 또는 `burn_subtitles.py`의 폰트 이름을 그 폰트 이름으로 바꾸면 됩니다.

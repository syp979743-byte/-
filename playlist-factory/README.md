# 플레이리스트 공장 (Playlist Factory) — Ball Race

공이 트랙을 타고 내려가며 중간중간 **복제 게이트**를 지날 때마다 숫자가
늘어나고, 페그에 부딪혀 통통 튀면서 결승선까지 경주하는 "볼 레이스"
영상을 자동으로 만드는 도구다. 지금 버전은 영상 한 편(에피소드)을
만드는 것까지만 한다 — 여러 편을 이어붙여 1시간짜리로 만드는 기능은
아직 없다.

## 맥에서 처음 쓰는 법

1. 이 폴더(`playlist-factory`) 전체를 맥으로 가져온다.
2. **`START HERE.command`를 더블클릭**한다.
   - 처음이면 필요한 것(Homebrew, Python, ffmpeg, Claude Code, evolink.ai
     키)을 자동으로 설치한다. 이미 있는 건 건너뛰니 몇 번을 눌러도
     안전하다.
   - 설치가 끝나면 Claude Code가 뜬다.
3. Claude Code에게 이렇게 말한다:
   ```
   1 hour playlist - make one episode
   ```
   그러면 `generate_episode.py`를 실행해서 영상 한 편을 `output/` 폴더에
   만들어 준다.

## 직접 돌리는 법 (터미널)

```bash
cd playlist-factory
./.venv/bin/python generate_episode.py --title "Ball Race #1"
```

주요 옵션: `--duration`(초), `--balls`(시작 공 개수), `--gates`(복제
게이트 개수), `--width`/`--height`(영상 크기), `--fps`.

## 폴더 구성

| 파일/폴더 | 설명 |
|---|---|
| `START HERE.command` | 맥에서 더블클릭하는 진입점 |
| `설치.sh` | 설치 스크립트 (자동 실행됨, 직접 돌려도 됨) |
| `generate_episode.py` | 에피소드 한 편을 만드는 실행 스크립트 |
| `ball_race/` | 물리 시뮬레이션 + 렌더링 + 썸네일 코드 |
| `keys.local.json` | evolink.ai API 키 (설치 때 만들어짐, git에는 안 올라감) |
| `output/` | 결과물(mp4, 썸네일)이 저장되는 곳 |

## 참고

- 소리는 외부 음원 없이 코드로 직접 합성한다 (공 튕기는 소리, 복제될 때
  띵 소리, 결승선 팡파르). 소리를 빼고 싶으면 `--mute` 옵션을 쓴다.
- evolink.ai는 썸네일 이미지 생성에 쓰인다. 키가 없거나 호출이 실패해도
  영상 안의 한 장면을 썸네일로 대신 쓰기 때문에 전체 과정이 멈추지는
  않는다.
- `CLAUDE.md`에 Claude Code가 이 프로젝트를 어떻게 다뤄야 하는지 적어
  놨다.

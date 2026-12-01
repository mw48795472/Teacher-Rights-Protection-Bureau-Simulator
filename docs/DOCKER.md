# Docker Desktop으로 시뮬레이터 실행하기 (처음 하는 분용)

파이썬이나 패키지를 컴퓨터에 따로 깔지 않고, **Docker Desktop** 하나로 이 앱을 내 컴퓨터에서 띄우는 방법입니다.
처음부터 끝까지 순서대로 따라 하면 브라우저에서 `http://localhost:8501` 로 앱이 열립니다.

## 먼저 알아 두면 좋은 말 세 가지

| 말 | 쉽게 말하면 |
|---|---|
| **이미지(image)** | 앱과 앱이 필요한 프로그램을 통째로 담은 "설치 파일 묶음". 한 번 만들어 두면 계속 씁니다. |
| **컨테이너(container)** | 이미지를 실제로 켜서 돌아가고 있는 "실행 중인 앱". 껐다 켰다 할 수 있습니다. |
| **Dockerfile** | 이미지를 어떻게 만들지 적어 둔 설명서. 이 저장소에 이미 들어 있으니 고칠 필요 없습니다. |

명령어는 **터미널**에 입력합니다.
- Windows: 시작 메뉴에서 **PowerShell** 을 검색해 엽니다.
- Mac: Spotlight(⌘ + Space)에서 **터미널(Terminal)** 을 검색해 엽니다.

---

## 1단계. Docker Desktop 설치

### Windows
1. [Docker Desktop 다운로드 페이지](https://www.docker.com/products/docker-desktop/)에서 **Download for Windows** 를 누릅니다.
2. 받은 `Docker Desktop Installer.exe` 를 실행합니다. 설치 화면에서 **Use WSL 2 instead of Hyper-V** 가 체크되어 있으면 그대로 둡니다.
3. 설치가 끝나면 컴퓨터를 **재시작**합니다.
4. 재시작 후 Docker Desktop이 "WSL을 업데이트하라"고 하면, PowerShell을 **관리자 권한으로 실행**해서 아래를 입력하고 다시 재시작합니다.
   ```powershell
   wsl --install
   ```
5. Docker Desktop을 열어 약관에 동의합니다. 로그인은 건너뛰어도(Skip) 됩니다.

### Mac
1. [Docker Desktop 다운로드 페이지](https://www.docker.com/products/docker-desktop/)에서 내 Mac에 맞는 것을 받습니다.
   - 화면 왼쪽 위 사과 메뉴 → **이 Mac에 관하여** 에서 칩이 **Apple M1/M2/M3/M4** 면 *Apple Silicon*, **Intel** 이면 *Intel chip* 을 고릅니다.
2. 받은 `Docker.dmg` 를 열고 고래 아이콘을 **Applications(응용 프로그램)** 폴더로 끌어다 놓습니다.
3. 응용 프로그램에서 **Docker** 를 실행하고 약관에 동의합니다. 비밀번호를 물으면 Mac 로그인 비밀번호를 넣습니다.

### 설치 확인 (공통)
Docker Desktop 창 왼쪽 아래에 **Engine running**(초록색)이 보이면 준비 완료입니다. 터미널에서도 확인할 수 있습니다.
```bash
docker --version
```
`Docker version 2x.x.x ...` 처럼 버전이 나오면 됩니다.

---

## 2단계. 앱 코드 내려받기

둘 중 편한 방법 하나를 고릅니다.

**방법 A. 압축 파일로 받기 (Git을 몰라도 됨)**
1. [저장소 페이지](https://github.com/mw48795472/teacher-rights-protection-bureau-simulator)에서 초록색 **Code** 버튼 → **Download ZIP** 을 누릅니다.
2. 받은 ZIP을 원하는 곳(예: 바탕화면)에 압축 풉니다.

**방법 B. Git으로 받기 (Git이 설치되어 있다면)**
```bash
git clone https://github.com/mw48795472/teacher-rights-protection-bureau-simulator.git
```

그다음 터미널에서 그 폴더로 들어갑니다. `cd` 뒤에 한 칸 띄우고, 폴더를 터미널 창에 **끌어다 놓으면** 경로가 자동으로 입력됩니다.
```bash
cd teacher-rights-protection-bureau-simulator
```
폴더 안에 `Dockerfile` 과 `README.md` 가 보이면 제대로 들어온 것입니다 (Windows는 `dir`, Mac은 `ls` 로 확인).

---

## 3단계. 키 파일(.env) 만들기 (선택)

키가 없어도 앱은 켜집니다. 다만 **Claude 설명** 같은 기능은 `ANTHROPIC_API_KEY` 가 있어야 켜집니다.

1. 폴더 안의 `.env.example` 을 복사해 이름을 `.env` 로 바꿉니다.
   - Windows PowerShell: `copy .env.example .env`
   - Mac 터미널: `cp .env.example .env`
2. `.env` 를 메모장(Mac은 텍스트 편집기)으로 열고, 가진 키만 `=` 뒤에 붙여 넣고 저장합니다.
   ```
   ANTHROPIC_API_KEY=sk-ant-여기에-내-키
   ```
   - `=` 앞뒤에 띄어쓰기나 따옴표를 넣지 않습니다.
   - 다른 키(`LAW_OC`, `GOOGLE_TRANSLATE_API_KEY` 등)는 비워 둬도 됩니다. 각 키의 용도는 [README](../README.md#키-설정-env)에 있습니다.

> `.env` 는 이미지 안에 들어가지 않고(`.dockerignore` 에서 제외), 실행할 때만 앱에 전달됩니다. 깃허브에도 올라가지 않습니다.

---

## 4단계. 빌드하고 실행하기

방법이 두 가지입니다. **처음이라면 방법 1(한 줄)** 을 권합니다.

### 방법 1. 한 줄로 끝내기 (docker compose)
```bash
docker compose up --build -d
```
- 처음 한 번은 필요한 프로그램을 내려받느라 **3~10분** 걸립니다. 다음부터는 몇 초면 됩니다.
- `.env` 가 있으면 자동으로 읽고, 없으면 키 없이 실행됩니다.
- 컴퓨터를 다시 켠 뒤 Docker Desktop이 켜지면 앱도 자동으로 다시 켜집니다.

### 방법 2. 두 줄로 나눠서 하기 (docker build + docker run)
```bash
docker build -t teacher-sim .
docker run -d --name teacher-sim -p 8501:8501 --env-file .env teacher-sim
```
- 첫 줄 끝의 **점(.)** 은 "지금 폴더"라는 뜻이니 빠뜨리지 마세요.
- `.env` 를 만들지 않았다면 두 번째 줄에서 `--env-file .env` 를 지웁니다.
- `-p 8501:8501` 은 "내 컴퓨터의 8501번 문을 앱의 8501번 문에 연결"한다는 뜻입니다.

---

## 5단계. 브라우저로 열기

브라우저 주소창에 아래를 입력합니다.

**http://localhost:8501**

"교권보호국 시뮬레이터" 홈 화면이 보이면 성공입니다. 왼쪽 사이드바에 `Claude 설명: 켜짐` 이 보이면 키도 제대로 들어간 것입니다.

> 처음 켠 직후 10~20초 정도는 화면이 비어 있을 수 있습니다. 잠시 뒤 새로고침해 보세요.

---

## 6단계. Docker Desktop 화면에서 끄고 켜기

명령어 없이 Docker Desktop 창에서 다 할 수 있습니다.

1. 왼쪽 메뉴에서 **Containers** 를 누르면 `teacher-sim` 이 보입니다.
   - 상태가 초록색 **Running** 이면 켜져 있는 것입니다.
   - **Port(s)** 칸의 `8501:8501` 을 누르면 브라우저로 바로 열립니다.
2. 오른쪽의 버튼으로 조작합니다.
   - ■ **Stop**: 앱 끄기
   - ▶ **Start**: 다시 켜기
   - ↻ **Restart**: 껐다 켜기 (`.env` 를 고친 뒤에는 Restart가 아니라 아래 "다시 만들기"가 필요)
   - 🗑 **Delete**: 컨테이너 지우기 (이미지는 남아 있어서 다시 만들 수 있음)
3. 컨테이너 이름을 누르고 **Logs** 탭을 보면 앱이 출력하는 메시지(오류 포함)를 볼 수 있습니다.
4. 왼쪽 **Images** 메뉴에는 만들어 둔 `teacher-sim` 이미지가 있습니다.

터미널로 하고 싶다면:

| 하고 싶은 것 | compose로 실행했을 때 | build+run으로 실행했을 때 |
|---|---|---|
| 끄기 | `docker compose stop` | `docker stop teacher-sim` |
| 다시 켜기 | `docker compose start` | `docker start teacher-sim` |
| 로그 보기 | `docker compose logs -f` | `docker logs -f teacher-sim` |
| 완전히 지우기 | `docker compose down` | `docker rm -f teacher-sim` |

### 코드를 새로 받았거나 `.env` 를 고쳤을 때
이미지를 다시 만들고 컨테이너를 새로 띄워야 바뀐 내용이 들어갑니다.
- compose: `docker compose up --build -d` 를 다시 입력
- build+run: `docker rm -f teacher-sim` → 4단계 방법 2의 두 줄을 다시 입력

---

## 7단계 (발표 전, 선택). 에이전트 시뮬레이션 결과 미리 저장하기

에이전트 시뮬레이션은 Claude로 한 번 돌리면 1분 넘게 걸립니다. 발표 때 시나리오를 고르자마자 결과가 뜨게 하려면
시나리오 13개를 미리 돌려 `data/agent_runs/` 에 저장해 둡니다 (세 구조 = 기존 분산 구조·교권보호단·참고용 드라마식, 최대 행동 15회, English 대본 포함).
`.env` 에 `ANTHROPIC_API_KEY` 가 있어야 합니다. 키는 결과 파일에 들어가지 않습니다.

앱 폴더에서 이미지를 새로 만든 뒤(4단계), 아래 한 줄을 입력합니다. 시나리오마다 진행 상황이 한 줄씩 나오고 전체 20~30분쯤 걸립니다.

**Mac / Linux**
```bash
docker compose build
docker compose run --rm -v "$PWD/data/agent_runs:/app/data/agent_runs" app python -m agents.precompute
```

**Windows (PowerShell)**
```powershell
docker compose build
docker compose run --rm -v "${PWD}/data/agent_runs:/app/data/agent_runs" app python -m agents.precompute
```

- `-v ...` 는 컨테이너가 만든 결과를 내 컴퓨터의 `data/agent_runs` 폴더에 바로 남기게 합니다. 이게 없으면 결과가 컨테이너와 함께 사라집니다.
- 중간에 끊기거나 실패한 시나리오가 있으면 같은 명령을 다시 입력하세요. 이미 저장된 시나리오는 건너뜁니다. 예전에 두 구조(교권보호단·드라마식)로만 저장한 파일은 기존 분산 구조가 빠져 있어 자동으로 다시 만듭니다. 전부 다시 만들려면 끝에 `--force` 를 붙입니다.
- 끝나면 `docker compose up --build -d` 로 앱을 다시 만들어야 저장된 결과가 이미지에 들어갑니다.
- 저장된 결과는 git에 커밋해 두면 다른 컴퓨터·배포 환경에서도 그대로 뜹니다 (`git add data/agent_runs && git commit`).

화면에서는 시나리오를 고르면 저장된 결과가 바로 나오고, **새로 실행** 을 누르면 그때 Claude로 다시 돌립니다.

---

## 자주 나오는 오류

| 화면에 나온 말 | 원인과 해결 |
|---|---|
| `docker: command not found` / `'docker'은(는) ... 인식되지 않습니다` | Docker Desktop이 설치되지 않았거나 터미널을 설치 전에 열었습니다. 터미널을 닫고 새로 열어 보세요. |
| `Cannot connect to the Docker daemon` / `error during connect ... pipe/dockerDesktopLinuxEngine` | Docker Desktop이 꺼져 있습니다. Docker Desktop을 실행하고 **Engine running** 이 될 때까지 기다린 뒤 다시 입력하세요. |
| (Windows) `WSL 2 installation is incomplete` / `Virtualization support not detected` | 관리자 PowerShell에서 `wsl --install` 후 재시작. 그래도 안 되면 BIOS에서 가상화(Intel VT-x / AMD-V, SVM)를 켜야 합니다. |
| `failed to read dockerfile: open Dockerfile: no such file or directory` | 앱 폴더 밖에서 명령을 입력했습니다. 2단계의 `cd` 로 폴더 안에 들어간 뒤 다시 하세요. |
| `open .env: no such file or directory` (`couldn't find env file`) | `.env` 를 만들지 않았습니다. 3단계대로 만들거나, `--env-file .env` 를 빼고 실행하세요. |
| `Bind for 0.0.0.0:8501 failed: port is already allocated` | 8501번을 이미 다른 것이 쓰고 있습니다(예전에 띄운 컨테이너나 직접 켠 Streamlit). Docker Desktop **Containers** 에서 다른 것을 Stop 하거나, 실행 명령에서 `-p 8502:8501` 로 바꾸고 `http://localhost:8502` 로 접속하세요. |
| `Conflict. The container name "/teacher-sim" is already in use` | 같은 이름의 컨테이너가 남아 있습니다. `docker rm -f teacher-sim` 후 다시 실행하세요. |
| 빌드 중 `pip install` 단계에서 오래 멈춤 / `Read timed out` | 인터넷이 느리거나 끊겼습니다. 같은 명령을 다시 입력하면 이어서 진행됩니다. 회사·학교 망이라면 보안 프로그램이 막을 수 있으니 다른 망에서 시도해 보세요. |
| 브라우저에 "사이트에 연결할 수 없음" | 컨테이너가 아직 켜지는 중이거나 꺼졌습니다. Docker Desktop **Containers** 에서 Running인지, **Logs** 에 오류가 없는지 확인하세요. 주소는 `https` 가 아니라 `http://localhost:8501` 입니다. |
| 사이드바에 `Claude 설명: 꺼짐` | 키가 전달되지 않았습니다. `.env` 의 줄이 `ANTHROPIC_API_KEY=sk-ant-...` 모양인지(띄어쓰기·따옴표 없음) 확인하고, 컨테이너를 **다시 만들어야** 합니다 (위 "`.env` 를 고쳤을 때"). |
| (Mac) 디스크 공간 부족 | Docker Desktop **Images** 에서 쓰지 않는 이미지를 지우거나, 터미널에서 `docker system prune` 을 입력합니다. |

## 다 쓰고 정리하기

- 앱만 끄기: Docker Desktop **Containers** 에서 Stop
- 컨테이너와 이미지까지 지우기: `docker compose down --rmi all` (또는 `docker rm -f teacher-sim` 후 Images에서 `teacher-sim` 삭제)
- 이미지 크기는 약 1.3GB 입니다.

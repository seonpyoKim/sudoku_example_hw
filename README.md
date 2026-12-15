# 초고속 스도쿠 풀이 및 시각화 GUI (`sudoku_example_hw`)

**PySide6 (Qt6)** 기반 그래픽 스도쿠 보드와 파이썬 최고 속도의 **Bitmask 제약 전파(Naked/Hidden Singles) + MRV(Minimum Remaining Values) 백트래킹** 알고리즘을 결합한 스도쿠 풀이 시각화 애플리케이션입니다.

## 주요 기능

- **초고속 알고리즘**: 각 행·열·3×3 박스를 9비트 정수 비트마스크(`0x1FF`)로 관리하고 `int.bit_count()` 및 비트 연산 기반의 Naked/Hidden Single 연쇄 전파 + MRV 분기를 수행하여 일반 퍼즐은 **0.05 ~ 0.3 ms**, 극한 난이도 퍼즐(*Arto Inkala's Hardest Sudoku*)도 **수 밀리초 이내**에 풀이합니다.
- **실시간 풀이 과정 시각화**:
  - **초록색 (Propagate)**: Naked Single / Hidden Single 논리 확정
  - **주황색 (MRV Guess)**: 최소 후보 칸 분기 시도
  - **빨간색 (Backtrack)**: 모순 감지 및 되돌리기
  - **후보 숫자 (Pencil Marks)**: 빈칸 내부 1~9 미니 숫자를 통해 제약 전파로 후보가 소거되는 과정을 실시간으로 표시
- **난이도별 유일해 퍼즐 생성**: 쉬움(Easy), 보통(Medium), 어려움(Hard), 전문가(Expert) 유일해 보장 생성기 및 극한 벤치마크 예제 제공
- **직접 출제 및 입력**: 마우스 클릭 및 키보드(`방향키`, `WASD`, `1`~`9`, `Backspace`/`Delete`/`0`)로 자유롭게 숫자 입력 및 실시간 중복 충돌 검사 지원
- **속도 제어 및 통계 대시보드**: 속도 조절 슬라이더, 일시정지/재개, 한 단계씩 진행(Step), 즉시 완료 기능 및 순수 알고리즘 소요 시간(`ms`)·탐색 통계 제공

## 환경 설정 및 실행 방법

### 1. Conda 가상환경(`sudoku`) 생성 및 활성화

```powershell
conda create -n sudoku python=3.12 -y
conda activate sudoku
pip install -r requirements.txt
```

### 2. GUI 애플리케이션 실행

```powershell
conda activate sudoku
python main.py
```

### 3. 자동화 테스트 실행

```powershell
$env:QT_QPA_PLATFORM="offscreen"
conda run -n sudoku pytest -v
```

### 4. 무설치 단일 실행 파일 (`SudokuVisualizer.exe`) 빌드 및 배포

Python이나 Conda가 설치되지 않은 일반 Windows 10/11(64-bit) 사용자에게 전달할 **단일 `.exe` 파일**을 원클릭으로 생성합니다:

```powershell
conda activate sudoku
pip install -r requirements-build.txt
powershell -ExecutionPolicy Bypass -File .\scripts\build_exe.ps1
```

- 빌드가 완료되면 **`dist\SudokuVisualizer.exe`** 파일 하나가 생성되며, 자동으로 Python/Conda가 제거된 격리 환경(`Clean-PATH`)에서 자가 진단(`--self-test`) 검증까지 수행합니다.
- **배포 방법**: 생성된 `dist\SudokuVisualizer.exe` 파일 **단 하나만** 메신저·이메일·클라우드 드라이브·USB 등으로 전달하면 받는 사람은 별도 설치 없이 더블클릭만으로 실행할 수 있습니다.
- *(참고)* 개인 배포용 실행 파일 특성상 다른 PC에서 최초 실행 시 Windows의 *SmartScreen("Windows의 PC 보호")* 안내가 뜰 수 있으며, 이 경우 **[추가 정보] → [실행]** 을 누르면 정상 기동됩니다.

## 프로젝트 구조

```text
sudoku_example_hw/
├── .agents/skills/commit/SKILL.md  # 작업 단위별 원자적 Git 커밋 워크플로우 스킬
├── main.py                         # PySide6 GUI 애플리케이션 진입점
├── requirements.txt                # 의존성 패키지 목록
├── sudoku_app/
│   ├── board.py                    # 9x9 보드 상태, 충돌 감지, 후보 비트마스크 모델
│   ├── solver.py                   # Bitmask 제약 전파 + MRV 초고속 솔버 및 스텝 트레이서
│   ├── generator.py                # 유일해 보장 난이도별 스도쿠 퍼즐 생성기
│   └── ui/
│       ├── styles.py               # 모던 컬러 팔레트 및 Qt 스타일시트(QSS)
│       ├── board_widget.py         # QPainter 안티앨리어싱 커스텀 보드 위젯
│       └── main_window.py          # 컨트롤 대시보드, 타이머 시각화 엔진 및 통계 뷰
└── tests/
    ├── test_solver.py              # 솔버 정확성, 속도 및 스텝 리플레이 테스트
    ├── test_generator.py           # 난이도별 퍼즐 생성 및 유일해 보장 테스트
    └── test_ui_headless.py         # Offscreen Qt 기반 GUI 통합 테스트
```

# Magna Carta Hiena — USB 플래시 드라이브 및 SD 카드 관리 스위트

**Languages:** [English](README.md) | [Русский](README.ru.md) | [中文](README.zh-CN.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português](README.pt-BR.md) | [العربية](README.ar.md) | [日本語](README.ja.md) | [हिन्दी](README.hi.md) | [한국어](README.ko.md)

**USB 플래시 드라이브와 SD 카드의 전체 수명 주기를 관리하는 데스크톱 유틸리티 —— 진단, 펌웨어 수준 수리, 데이터 복구 및 안전한 삭제.**

> Windows 10/11 전용 · Python 3.11+ · CustomTkinter GUI · Matplotlib · pywin32 / WMI / SetupAPI (ctypes) · ReportLab / Jinja2. 저수준 디스크 작업에는 관리자 권한이 필요합니다.

## 기능

- **가짜 용량 감지** —— 용량을 거짓으로 보고하는 드라이브 식별
- **속도 벤치마크** —— 순차 읽기/쓰기 처리량 측정
- **오류 스캔 및 CRC 도구** —— 불량 블록 스캔, CHKDSK, 포맷, 0 채우기
- **USB 디스크립터 읽기** —— 장치 완전 열거 (ChipGenius 무료 대체)
- **펌웨어 수리/프로그래밍**, 주요 컨트롤러 지원: Phison (PS2251, PS2303), Alcor Micro (AU6987–AU6989), Silicon Motion/SMI (SM3257, SM3267, SM328x), Chipsbank (CBM2096, CBM2098, CBM2198); 대량 생산 (MP) 도구 다운로드: Phison MPALL, AlcorMP, SMI MPTool, Chipsbank MPTool, Realtek MPTool, ENE UT165 MPTool
- **SD 카드 실제 용량 잠금** —— 실제 사용 가능 용량으로 제한된 파티션 생성
- **데이터 복구** —— 삭제되거나 손실된 파일 복구
- **안전한 삭제** —— 되돌릴 수 없는 데이터 파기
- **다국어 GUI** —— 10가지 언어, 다크/라이트 테마, PDF / HTML / JSON 보고서 내보내기

## 설치 및 빠른 시작

```bash
git clone https://github.com/zuluchakahuaka-nwc/Magna_Card_A_Hiena.git
cd Magna_Card_A_Hiena/MagnaCartaHiena
pip install -r requirements.txt
python main.py
```

또는 `install.bat`(종속성 설치) 또는 `run.bat`(가상 환경 생성 후 실행)을 실행하세요. 휴대용 exe 빌드는 `python build.py --all`.

## 사용법

1. 응용 프로그램을 **관리자 권한으로** 실행하세요.
2. USB 드라이브 또는 SD 카드를 삽입하세요.
3. 사이드바에서 장치를 선택하세요.
4. 탭을 전환하세요: 정보 · 용량 테스트 · 속도 · 오류 · CRC · 수리 · 복구 · 삭제 · 보고서 · 설정.

## 경고

이 도구는 저수준 디스크 작업을 수행합니다. **삭제, 수리 및 펌웨어 기능은 데이터를 영구적으로 파기할 수 있습니다.** 본인 소유의 드라이브에서만 사용하고 **항상 미리 데이터를 백업**하세요. 본인 책임하에 사용하십시오.

## 라이선스

MIT —— [LICENSE](LICENSE) 참조.

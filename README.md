# KOSDAQ Top 100 Corporate Analysis

## 프로젝트 개요
이 프로젝트는 DART(전자공시시스템)와 공정위(공정거래위원회) API를 활용하여, 지정된 기업들의 자회사 및 계열사 정보를 수집하고 분석하는 도구입니다.

주요 기능:
- **DART 자회사 조회**: 지정된 기업의 자회사 정보를 수집합니다.
- **공정위 계열사 조회**: 기업집단 정보를 기반으로 계열사 정보를 수집합니다.
- **데이터 통합 및 저장**: 수집된 데이터를 통합하여 CSV 파일로 저장합니다.

## 시스템 요구사항
- Python 3.x
- 필수 라이브러리:
    - `opendartreader`
    - `pandas`
    - `requests`
    - `python-dotenv`

## 설치 및 설정

1. **필수 라이브러리 설치**
   ```bash
   pip install opendartreader pandas requests python-dotenv
   ```

2. **환경 변수 설정**
   프로젝트 루트 디렉토리에 `.env` 파일을 생성하고, 발급받은 API 키를 입력하세요.
   API 키는 보안을 위해 코드에 직접 포함하지 않고 `.env` 파일로 관리합니다.

   `.env` 파일 예시:
   ```env
   DART_API_KEY=your_dart_api_key_here
   FTC_API_KEY=your_ftc_api_key_here
   ```

## 사용 방법

1. **데이터 수집 실행**
   ```bash
   python main.py
   ```
   실행 시 `dart_corp_code.pkl` (DART 기업 코드 캐시) 및 `code.csv` (업종 코드) 등을 참조하여 데이터를 수집합니다.

2. **테스트 실행**
   API 연결 상태를 확인하려면 `test.py`를 실행하세요.
   ```bash
   python test.py
   ```

## 출력 산출물
실행이 완료되면 다음과 같은 CSV 파일이 생성됩니다:
1. `1_DART_자회사_최종.csv`: DART API를 통해 수집된 자회사 정보
2. `2_FTC_계열사_최종.csv`: 공정위 API를 통해 수집된 계열사 정보
3. `3_통합본_최종.csv`: 위 두 데이터를 통합한 최종 결과물

## 주의사항
- `dart_corp_code.pkl` 파일은 DART 기업 코드 목록을 캐싱한 파일입니다. 필요에 따라 삭제 후 재실행하면 최신 목록을 다시 다운로드합니다.
- API 호출 제한(Rate Limit)에 주의하세요.

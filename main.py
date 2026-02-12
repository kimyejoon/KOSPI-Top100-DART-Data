import OpenDartReader
import pandas as pd
import requests
import zipfile
import io
import xml.etree.ElementTree as ET
import re
import time
import os
from dotenv import load_dotenv

load_dotenv()

# -----------------------------------------------------------------------------
# [필수] API 키 입력
# -----------------------------------------------------------------------------
DART_API_KEY = os.getenv('DART_API_KEY')
FTC_API_KEY = os.getenv('FTC_API_KEY')

dart = OpenDartReader(DART_API_KEY)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

session = requests.Session()
retries = Retry(total=5, backoff_factor=1, status_forcelist=[500, 502, 503, 504])
session.mount('http://', HTTPAdapter(max_retries=retries))
session.mount('https://', HTTPAdapter(max_retries=retries))
HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/91.0.4472.124 Safari/537.36'}

# -----------------------------------------------------------------------------
# [입력] 기업 리스트 (순서 고정)
# -----------------------------------------------------------------------------
TARGET_NAMES = [
    "삼성전자(주)", "(주)하이닉스반도체", "엘지에너지솔루션", "삼성바이오로직스(주)", "현대자동차(주)", 
    "현대중공업(주)", "에스케이스퀘어 주식회사", "삼성테크윈(주)", "두산중공업(주)", "기아자동차(주)", 
    "케이비금융지주(주)", "셀트리온", "삼성에버랜드", "엔에이치엔(주) 구.네이버컴(주)", "(주)신한금융지주회사", 
    "대우조선해양(주)", "현대모비스(주)", "삼성생명보험(주)", "한국전력공사", "현대일렉트릭앤에너지시스템(주)", 
    "현대중공업㈜", "주식회사 카카오", "(주)하나금융지주", "(주)포스코", "고려아연(주)", 
    "삼성화재해상보험(주)", "(주)엘지화학", "삼성중공업(주)", "삼성SDI(주)", "현대로템(주)", 
    "우리금융지주", "삼성전기(주)", "(주)메리츠금융지주", "에이치엠엠 주식회사", "에스케이씨앤씨(주)", 
    "삼성에피스홀딩스(주)", "효성중공업(주)", "SK이노베이션(주)", "(주)케이티앤지", "중소기업은행", 
    "포스코퓨처엠", "엘지전자(주)", "엘에스산전㈜", "주식회사 하이브", "에이치디현대(주)", 
    "미래에셋증권(주)", "한미반도체(주)", "현대글로비스 주식회사", "삼성에스디에스(주)", "주식회사 케이티", 
    "(주)엘지", "두산(주)", "크래프톤", "에스케이텔레콤(주)", "한국항공우주산업(주)", 
    "한화시스템(주)", "한국카카오(주)", "엘아이지넥스원 주식회사", "에스케이바이오팜(주)", "삼양식품(주)", 
    "한국투자금융지주(주)", "현대오토에버(주)", "동부화재해상보험(주)", "에스오일(주)", "(주)유한양행", 
    "(주)이수페타시스", "주식회사 에이피알", "현대글로벌서비스 주식회사", "(주)대우인터내셔널", "(주)대한항공", 
    "한진칼", "키움증권(주)", "현대건설(주)", "엔에이치투자증권(주)", "(주)아모레퍼시픽", 
    "한국타이어(주)", "주식회사 카카오페이", "삼성증권(주)", "(주)엘에스", "엘지이노텍(주)", 
    "삼성카드(주)", "(주)엘지유플러스", "코웨이(주)", "(주)한화", "(주)엘지씨엔에스", 
    "엘지디스플레이(주)", "한미약품(주)", "두산밥캣 주식회사", "맥쿼리자산운용(주)", "두산로보틱스(주)", 
    "(주)GS", "제일제당(주)", "비에스금융지주(주)", "JB금융지주(주)", "엔씨소프트", 
    "한화석유화학(주)", "삼성엔지니어링(주)", "대한전선(주)", "(주)포스코디엑스", "넷마블게임즈"
]

# -----------------------------------------------------------------------------
# 1. 매핑 테이블
# -----------------------------------------------------------------------------
NAME_MAPPING = {
    # [고객님 지정 매핑]
    "(주)엘지씨엔에스": "LG씨엔에스",   
    "엘지씨엔에스": "LG씨엔에스",
    "엘에스산전㈜": "엘에스일렉트릭",   
    "엘에스산전": "엘에스일렉트릭",
    "중소기업은행": "기업은행",
    "넷마블게임즈": "넷마블",
    
    # [기타 필수 매핑]
    "(주)하이닉스반도체": "SK하이닉스",
    "삼성테크윈(주)": "한화에어로스페이스", "두산중공업(주)": "두산에너빌리티", "기아자동차(주)": "기아",
    "삼성에버랜드": "삼성물산", "엔에이치엔(주) 구.네이버컴(주)": "NAVER", "(주)신한금융지주회사": "신한지주",
    "대우조선해양(주)": "한화오션", "현대중공업(주)": "HD현대중공업", "현대중공업㈜": "HD현대중공업",
    "현대일렉트릭앤에너지시스템(주)": "HD현대일렉트릭", "케이비금융지주(주)": "KB금융", "(주)하나금융지주": "하나금융지주",
    "(주)포스코": "POSCO홀딩스", "에스케이씨앤씨(주)": "SK", "에이치엠엠 주식회사": "HMM", "에이치디현대(주)": "HD현대",
    "(주)케이티앤지": "KT&G", "주식회사 케이티": "케이티", "한국카카오(주)": "카카오뱅크",
    "한국투자금융지주(주)": "한국금융지주", "동부화재해상보험(주)": "DB손해보험", "에스오일(주)": "S-Oil",
    "(주)대우인터내셔널": "포스코인터내셔널", "(주)대한항공": "대한항공", "엔에이치투자증권(주)": "NH투자증권",
    "한국타이어(주)": "한국타이어앤테크놀로지", "(주)GS": "GS", "제일제당(주)": "CJ제일제당",
    "비에스금융지주(주)": "BNK금융지주", "한화석유화학(주)": "한화솔루션", "삼성엔지니어링(주)": "삼성E&A",
    "(주)포스코디엑스": "포스코DX", "현대글로벌서비스 주식회사": "HD현대마린솔루션", "엘아이지넥스원 주식회사": "LIG넥스원",
    "에스케이스퀘어 주식회사": "SK스퀘어", "엘지에너지솔루션": "LG에너지솔루션", "(주)엘지화학": "LG화학",
    "엘지전자(주)": "LG전자", "(주)엘지": "LG", "에스케이텔레콤(주)": "SK텔레콤", "한국항공우주산업(주)": "한국항공우주",
    "주식회사 하이브": "하이브", "주식회사 카카오": "카카오", "삼성생명보험(주)": "삼성생명", "(주)엘에스": "LS",
    "엘지이노텍(주)": "LG이노텍", "(주)엘지유플러스": "LG유플러스", "엘지디스플레이(주)": "LG디스플레이",
    "맥쿼리자산운용(주)": "맥쿼리인프라", "에스케이바이오팜(주)": "SK바이오팜"
}

def clean_name_for_search(name):
    if name in NAME_MAPPING: return NAME_MAPPING[name]
    clean = re.sub(r'\(.*?\)|주식회사|㈜', '', name).strip()
    return clean

# -----------------------------------------------------------------------------
# 2. DART DB & 업종코드
# -----------------------------------------------------------------------------
MASTER_DB = pd.DataFrame()
INDUSTRY_CODE_MAP = {}

def load_master_db_cached():
    file_path = "dart_corp_code.pkl"
    print("1. [다운로드] DART DB 서버 요청 및 정렬 중...")
    try:
        url = 'https://opendart.fss.or.kr/api/corpCode.xml'
        r = session.get(url, params={'crtfc_key': DART_API_KEY}, verify=False)
        with zipfile.ZipFile(io.BytesIO(r.content)) as z:
            with z.open('CORPCODE.xml') as f:
                root = ET.parse(f).getroot()
        corp_list = []
        for child in root:
            stock_cd = child.find('stock_code').text.strip()
            corp_list.append({
                'corp_code': child.find('corp_code').text.strip(),
                'stock_code': stock_cd, 
                'corp_name': child.find('corp_name').text.strip(),
                'clean_name': re.sub(r'\(.*?\)|주식회사|㈜', '', child.find('corp_name').text.strip()).strip()
            })
        
        df = pd.DataFrame(corp_list)
        df['has_stock'] = df['stock_code'].apply(lambda x: 0 if x else 1)
        df = df.sort_values(by=['has_stock', 'corp_code'])
        df.to_pickle(file_path)
        return df
    except: return pd.DataFrame()

def load_industry_code_db():
    print("0. [설정] 'code.csv' 로드 중...")
    csv_file = "code.csv"
    if not os.path.exists(csv_file): return
    try:
        try: df = pd.read_csv(csv_file, encoding='cp949', header=3, dtype=str)
        except: df = pd.read_csv(csv_file, encoding='utf-8', header=3, dtype=str)
        name_cols = [c for c in df.columns if '분류' in str(c)]
        for _, row in df.iterrows():
            raw_code = str(row.iloc[2]).strip()
            if raw_code.lower() == 'nan' or not raw_code: continue
            for col in name_cols:
                name = str(row[col]).strip()
                if name and name.lower() != 'nan': INDUSTRY_CODE_MAP[name] = raw_code
        print(f"   -> [성공] {count}개 업종코드 로드 완료.")
    except: pass

def find_industry_code_by_name(name):
    if not name: return ""
    return INDUSTRY_CODE_MAP.get(name.strip(), "")

def find_stock_code_by_name(name):
    if not name or MASTER_DB.empty: return ""
    clean_n = re.sub(r'\(.*?\)|주식회사|㈜', '', name).strip()
    found = MASTER_DB[MASTER_DB['clean_name'] == clean_n]
    if not found.empty:
        code = found.iloc[0]['stock_code']
        return code if code and code.strip() else ""
    return ""

def get_dart_company_details(corp_code):
    try:
        url = 'https://opendart.fss.or.kr/api/company.json'
        params = {'crtfc_key': DART_API_KEY, 'corp_code': corp_code}
        res = session.get(url, params=params, verify=False).json()
        if res.get('status') == '000':
            return {
                'bizr_no': res.get('bizr_no', ''),
                'induty_code': res.get('induty_code', ''), 
                'induty_name': res.get('induty_name', ''),
                'ceo_nm': res.get('ceo_nm', '')
            }
    except: pass
    return {'bizr_no': '', 'induty_code': '', 'induty_name': '', 'ceo_nm': ''}

# -----------------------------------------------------------------------------
# 3. 공정위 그룹 조회
# -----------------------------------------------------------------------------
GROUP_CODE_MAP = {}
GROUP_NAME_LOOKUP = {}
GROUP_AFFILIATE_CACHE = {} 

def get_group_code_map():
    print("2. [공정위] 대규모기업집단 코드 확보 중...")
    base_url = "http://apis.data.go.kr/1130000/appnGroupSttusList/appnGroupSttusListApi"
    query = f"?serviceKey={FTC_API_KEY}&pageNo=1&numOfRows=200&presentnYear=202405"
    
    g_map = {}
    c_map = {}
    try:
        res = session.get(base_url + query, headers=HEADERS, verify=False, timeout=10)
        root = ET.fromstring(res.content)
        if not root.findall('.//appnGroupSttus'):
            query = query.replace('202405', '202305')
            res = session.get(base_url + query, headers=HEADERS, verify=False)
            root = ET.fromstring(res.content)

        for item in root.findall('.//appnGroupSttus'):
            name = item.find('unityGrupNm').text.strip()
            code = item.find('unityGrupCode').text.strip()
            if name and code: 
                g_map[name] = code
                c_map[code] = name
        
        manual_mapping = {
            '현대차': '현대자동차', '기아': '현대자동차', '현대모비스': '현대자동차', '현대글로비스': '현대자동차',
            '기아자동차': '현대자동차', '현대건설': '현대자동차', '현대오토에버': '현대자동차', '현대로템': '현대자동차',
            'SK': '에스케이', 'SK하이닉스': '에스케이', '하이닉스반도체': '에스케이', 'SK이노베이션': '에스케이', 'SK스퀘어': '에스케이',
            'SK텔레콤': '에스케이', 'SK바이오팜': '에스케이', 'SKC&C': '에스케이',
            'LG': '엘지', 'LG에너지솔루션': '엘지', 'LG화학': '엘지', 'LG전자': '엘지', 'LG유플러스': '엘지',
            'LG이노텍': '엘지', 'LG디스플레이': '엘지', 'LG CNS': '엘지', '엘지씨엔에스': '엘지',
            'POSCO': '포스코', 'POSCO홀딩스': '포스코', '포스코퓨처엠': '포스코', '대우인터내셔널': '포스코', '포스코DX': '포스코',
            '삼성테크윈': '한화', '한화에어로스페이스': '한화', '한화오션': '한화', '대우조선해양': '한화', '한화시스템': '한화',
            '한화솔루션': '한화', '한화석유화학': '한화', '한화생명': '한화',
            'HD현대': 'HD현대', 'HD현대중공업': 'HD현대', '현대중공업': 'HD현대', '현대일렉트릭': 'HD현대', 'HD현대마린솔루션': 'HD현대',
            '대한항공': '한진', '한진칼': '한진',
            '고려아연': '영풍', 'S-Oil': '에쓰-오일', '에스오일': '에쓰-오일', 'HMM': '에이치엠엠',
            'LS': '엘에스', 'LS ELECTRIC': '엘에스', '엘에스산전': '엘에스', '엘에스일렉트릭': '엘에스',
            '카카오뱅크': '카카오', '카카오페이': '카카오', '한국카카오': '카카오',
            '삼성에스디에스': '삼성', '삼성E&A': '삼성', '삼성엔지니어링': '삼성', '삼성에버랜드': '삼성',
            '두산에너빌리티': '두산', '두산중공업': '두산', '두산밥캣': '두산', '두산로보틱스': '두산',
            'DL': 'DL', '대림': 'DL', 'HDC': '에이치디씨', '현대산업개발': '에이치디씨',
            'KT': '케이티', 'KT&G': '케이티앤지', 'NAVER': '네이버', 'NHN': '네이버', '넷마블': '넷마블',
            'CJ': '씨제이', '제일제당': '씨제이', '롯데': '롯데', '신세계': '신세계',
            'DB': 'DB', '동부화재': 'DB', 'LIG넥스원': '엘지', 
            '셀트리온': '셀트리온', 'IBK': '중소기업은행', '기업은행': '중소기업은행'
        }
        for k, v in manual_mapping.items():
            if v in g_map: 
                g_map[k] = g_map[v]
            
        print(f"   -> [성공] {len(g_map)}개 그룹 코드 준비.")
        return g_map, c_map
    except: return {}, {}

def get_ftc_affiliates_pagination(group_code):
    if not group_code: return []
    if group_code in GROUP_AFFILIATE_CACHE: return GROUP_AFFILIATE_CACHE[group_code]
    
    base_url = "http://apis.data.go.kr/1130000/affiliationCompSttusList/affiliationCompSttusListApi"
    all_affiliates = []
    page = 1
    
    while True:
        query = f"?serviceKey={FTC_API_KEY}&pageNo={page}&numOfRows=50&unityGrupCode={group_code}&presentnYear=202405"
        full_url = base_url + query
        try:
            res = session.get(full_url, headers=HEADERS, verify=False, timeout=15)
            if res.status_code != 200: break
            try: root = ET.fromstring(res.content)
            except ET.ParseError:
                if page == 1:
                    query = query.replace('202405', '202305')
                    res = session.get(base_url + query, headers=HEADERS, verify=False)
                    root = ET.fromstring(res.content)
                else: break

            items = root.findall('.//affiliationCompSttus')
            if not items: items = root.findall('.//item')
            if not items: break
            
            for item in items:
                def get_t(tag):
                    n = item.find(tag)
                    return n.text if n is not None else ''
                comp_name = get_t('entrprsNm')
                induty_nm = get_t('indutyNm')
                induty_code = get_t('indutyCode')
                if not induty_code and induty_nm: induty_code = find_industry_code_by_name(induty_nm)
                stock_code = find_stock_code_by_name(comp_name)
                
                all_affiliates.append({
                    '법인명': comp_name,
                    '사업자번호': get_t('bizrno'),
                    '대표자': get_t('rprsntvNm'),
                    '업종': induty_nm,
                    '업종코드': induty_code,
                    '종목코드': stock_code
                })
            page += 1
            time.sleep(0.1)
        except: break
            
    GROUP_AFFILIATE_CACHE[group_code] = all_affiliates
    return all_affiliates

# -----------------------------------------------------------------------------
# [New] 최신 자회사 데이터 조회 로직 
# -----------------------------------------------------------------------------
def get_dart_subsidiaries_filtered(parent_corp_code):
    if not parent_corp_code: return []
    filtered_list = []
    
    priority_list = [
        ('2025', '11011'), ('2025', '11014'), ('2025', '11012'), ('2025', '11013'),
        ('2024', '11011'), ('2024', '11014'), ('2024', '11012'), ('2024', '11013'),
        ('2023', '11011')
    ]
    
    try:
        url = 'https://opendart.fss.or.kr/api/otrCprInvstmntSttus.json'
        found_real_data = False
        
        for year, reprt_code in priority_list:
            if found_real_data: break
            params = {'crtfc_key': DART_API_KEY, 'corp_code': parent_corp_code, 'bsns_year': year, 'reprt_code': reprt_code}
            try:
                res = session.get(url, params=params, verify=False, timeout=5).json()
                if res.get('status') == '000':
                    raw_list = res.get('list', [])
                    temp_filtered = []
                    valid_count = 0
                    
                    for item in raw_list:
                        s_name = item.get('inv_prm', '').strip()
                        purpose = item.get('invstmnt_purps', '') or ''
                        if s_name in ['-', '합계', '소계', '계', '총계']: continue
                        if '해외법인' in purpose or '투자조합' in purpose: continue
                        
                        valid_count += 1
                        s_biz, s_ind_code, s_ind_name, s_ceo = '', '', '', ''
                        s_stock_code = ''
                        
                        if not MASTER_DB.empty and s_name:
                            clean_s = re.sub(r'\(.*?\)|주식회사|㈜', '', s_name).strip()
                            found = MASTER_DB[MASTER_DB['clean_name'] == clean_s]
                            if not found.empty:
                                s_stock_code = found.iloc[0]['stock_code']
                                s_code_target = found.iloc[0]['corp_code']
                                det = get_dart_company_details(s_code_target)
                                s_biz = det['bizr_no']
                                s_ind_code = det['induty_code'] 
                                s_ind_name = det['induty_name']
                                s_ceo = det['ceo_nm']
                        
                        if not s_ind_code and s_ind_name:
                            s_ind_code = find_industry_code_by_name(s_ind_name)
                        
                        item['enriched_biz'] = s_biz
                        item['enriched_ind_code'] = s_ind_code
                        item['enriched_ind_name'] = s_ind_name
                        item['enriched_stock_code'] = s_stock_code
                        item['enriched_ceo'] = s_ceo
                        item['data_source'] = f"{year}({reprt_code})"
                        temp_filtered.append(item)
                    
                    if valid_count > 0:
                        filtered_list = temp_filtered
                        found_real_data = True
            except: continue
    except: pass
    return filtered_list

# -----------------------------------------------------------------------------
# 5. 메인 실행
# -----------------------------------------------------------------------------
def run_main():
    global MASTER_DB, GROUP_CODE_MAP, GROUP_NAME_LOOKUP, GROUP_AFFILIATE_CACHE
    load_industry_code_db()
    MASTER_DB = load_master_db_cached()
    GROUP_CODE_MAP, GROUP_NAME_LOOKUP = get_group_code_map()
    
    print("3. 지정된 기업 목록 분석 시작...")

    rows_dart = []
    rows_ftc = []
    rows_combined = []
    
    for i, input_name in enumerate(TARGET_NAMES):
        rank = i + 1
        search_name = clean_name_for_search(input_name)
        
        p_corp_code, p_biz, p_ceo, p_grp_nm, p_stock_code = None, '', '', '', ''
        
        if not MASTER_DB.empty:
            # 1차 시도: 매핑된 이름으로 검색
            p_match = MASTER_DB[MASTER_DB['clean_name'] == search_name]
            
            # 2차 시도: 실패 시, 혹시 모를 한글/영문 변환 (LG씨엔에스 -> 엘지씨엔에스)
            if p_match.empty and "LG" in search_name:
                fallback_name = search_name.replace("LG", "엘지")
                p_match = MASTER_DB[MASTER_DB['clean_name'] == fallback_name]
            if p_match.empty and "LS" in search_name:
                fallback_name = search_name.replace("LS", "엘에스")
                p_match = MASTER_DB[MASTER_DB['clean_name'] == fallback_name]
            
            # 3차 시도: 괄호 제거 원본 이름
            if p_match.empty:
                temp_clean = re.sub(r'\(.*?\)|주식회사|㈜', '', input_name).strip()
                p_match = MASTER_DB[MASTER_DB['clean_name'] == temp_clean]
            
            if not p_match.empty:
                p_corp_code = p_match.iloc[0]['corp_code']
                p_stock_code = p_match.iloc[0]['stock_code']
                try:
                    info = dart.company(p_corp_code)
                    if info:
                        p_biz, p_ceo = info.get('bizr_no', ''), info.get('ceo_nm', '')
                        p_grp_nm = info.get('grp_nm', '').strip()
                except: pass
        
        # [디버깅 로그]
        if not p_corp_code:
            print(f"   [!!! 경고 !!!] '{input_name}' (검색키워드:{search_name}) -> DART 코드를 찾을 수 없습니다.")
        elif not p_stock_code:
            print(f"   [정보] '{input_name}' (식별:{search_name}) -> 비상장/종목코드 없음 (정상)")
        
        target_g_code = None
        target_g_name = ""
        
        if p_grp_nm in GROUP_CODE_MAP: target_g_code = GROUP_CODE_MAP[p_grp_nm]
        if not target_g_code:
            if search_name in GROUP_CODE_MAP: target_g_code = GROUP_CODE_MAP[search_name]
            else:
                for g_name, g_code in GROUP_CODE_MAP.items():
                    if g_name in search_name:
                        target_g_code = g_code; p_grp_nm = g_name; break
        
        if target_g_code and target_g_code in GROUP_NAME_LOOKUP:
            target_g_name = GROUP_NAME_LOOKUP[target_g_code]

        subs_list = get_dart_subsidiaries_filtered(p_corp_code)
        
        group_list = []
        if target_g_code:
            group_list = get_ftc_affiliates_pagination(target_g_code)
        
        print(f"[{rank}/{len(TARGET_NAMES)}] {input_name} (식별:{search_name}) -> 자회사 {len(subs_list)}개 / 계열사 {len(group_list)}개")

        base_data = {
            'NO': rank, '입력법인명': input_name, 'DART식별명': search_name, '모기업_종목코드': p_stock_code,
            '모기업_사업자번호': p_biz, '모기업_대표자': p_ceo
        }

        # [1] DART
        if not subs_list:
            row = base_data.copy()
            row.update({'자회사명': '-', '자회사_대표자': '', '지분율': '', '출자목적': '', '자회사_종목코드': '', '자회사_사업자번호': '', '자회사_업종명': '', '자회사_업종코드': ''})
            rows_dart.append(row)
        else:
            for sub in subs_list:
                row = base_data.copy()
                row.update({
                    '자회사명': sub.get('inv_prm'),
                    '자회사_대표자': sub.get('enriched_ceo', ''),
                    '지분율': f"{sub.get('trmend_blce_qota_rt', '0')}%",
                    '출자목적': sub.get('invstmnt_purps', ''),
                    '자회사_종목코드': sub.get('enriched_stock_code', ''),
                    '자회사_사업자번호': sub.get('enriched_biz', ''),
                    '자회사_업종명': sub.get('enriched_ind_name', ''),
                    '자회사_업종코드': sub.get('enriched_ind_code', '')
                })
                rows_dart.append(row)

        # [2] FTC
        if not group_list:
            row = base_data.copy()
            row.update({'기업집단명': '미대상', '계열사명': '미대상/없음', '계열사_대표자': '', '계열사_종목코드': '', '계열사_사업자번호': '', '계열사_업종': '', '계열사_업종코드': ''})
            rows_ftc.append(row)
        else:
            for grp in group_list:
                row = base_data.copy()
                row.update({
                    '기업집단명': target_g_name,
                    '계열사명': grp.get('법인명'),
                    '계열사_대표자': grp.get('대표자'),
                    '계열사_종목코드': grp.get('종목코드', ''),
                    '계열사_사업자번호': grp.get('사업자번호'),
                    '계열사_업종': grp.get('업종'),
                    '계열사_업종코드': grp.get('업종코드')
                })
                rows_ftc.append(row)

        # [3] Combined
        max_len = max(len(subs_list), len(group_list))
        if max_len == 0: max_len = 1
        
        for k in range(max_len):
            row = base_data.copy()
            if k < len(subs_list):
                sub = subs_list[k]
                row.update({
                    '자회사명': sub.get('inv_prm'),
                    '자회사_대표자': sub.get('enriched_ceo', ''),
                    '자회사_지분율': f"{sub.get('trmend_blce_qota_rt', '0')}%",
                    '자회사_종목코드': sub.get('enriched_stock_code', ''),
                    '자회사_사업자번호': sub.get('enriched_biz', ''),
                    '자회사_업종': sub.get('enriched_ind_name', ''),
                    '자회사_업종코드': sub.get('enriched_ind_code', ''),
                    '자회사_출자목적': sub.get('invstmnt_purps', '')
                })
            else:
                row.update({'자회사명': '', '자회사_대표자': '', '자회사_지분율': '', '자회사_종목코드': '', '자회사_사업자번호': '', '자회사_업종': '', '자회사_업종코드': '', '자회사_출자목적': ''})
            
            if k < len(group_list):
                grp = group_list[k]
                row.update({
                    '기업집단명': target_g_name,
                    '계열사명': grp.get('법인명'),
                    '계열사_대표자': grp.get('대표자'),
                    '계열사_종목코드': grp.get('종목코드', ''),
                    '계열사_사업자번호': grp.get('사업자번호'),
                    '계열사_업종': grp.get('업종'),
                    '계열사_업종코드': grp.get('업종코드')
                })
            else:
                row.update({'기업집단명': '', '계열사명': '', '계열사_대표자': '', '계열사_종목코드': '', '계열사_사업자번호': '', '계열사_업종': '', '계열사_업종코드': ''})
            
            rows_combined.append(row)

    print("\n[저장 중...]")
    pd.DataFrame(rows_dart).to_csv("1_DART_자회사_최종.csv", index=False, encoding='utf-8-sig')
    pd.DataFrame(rows_ftc).to_csv("2_FTC_계열사_최종.csv", index=False, encoding='utf-8-sig')
    pd.DataFrame(rows_combined).to_csv("3_통합본_최종.csv", index=False, encoding='utf-8-sig')
    print("완료!")

if __name__ == "__main__":
    run_main()
import streamlit as st
import requests
from bs4 import BeautifulSoup
from datetime import datetime

# --- 1. 세션 상태 초기화 (입력값 고정) ---
if 'ticker' not in st.session_state: st.session_state.ticker = "005380"
if 'fixed_price' not in st.session_state: st.session_state.fixed_price = 549000
if 'base_date' not in st.session_state: st.session_state.base_date = datetime(2026, 1, 21).date()

# --- 2. 데이터 추출 함수 (최대한 가볍게 수정) ---
def get_naver_html(url):
    try:
        # 타임아웃을 2초로 줄여 무한 대기를 원천 차단
        res = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=2)
        res.raise_for_status()
        return BeautifulSoup(res.text, 'html.parser')
    except:
        return None

def fetch_all_data(ticker, target_date):
    # 1) 과거 코스피 종가 (네이버 금융 일별 시세)
    base_k = None
    soup = get_naver_html(f"https://finance.naver.com/sise/sise_index_day.naver?code=KOSPI&page=1")
    if soup:
        d_str = target_date.strftime('%Y%m%d')
        rows = soup.select('table.type_1 tr')
        for r in rows:
            dt = r.select_one('td.date')
            if dt and dt.text.strip().replace('.', '') == d_str:
                base_k = float(r.select_one('td.number_1').text.replace(',', ''))
                break
        if not base_k and soup.select_one('td.number_1'): # 날짜 못찾으면 최신값
            base_k = float(soup.select_one('td.number_1').text.replace(',', ''))

    # 2) 현재 주가 및 시간외 가격
    curr_p, over_p = None, None
    soup = get_naver_html(f"https://finance.naver.com/item/main.naver?code={ticker}")
    if soup:
        curr_p = int(soup.select_one(".today .no_today .blind").text.replace(",", ""))
        ot_tag = soup.select_one(".no_overtime .blind")
        if ot_tag: over_p = int(ot_tag.text.replace(",", ""))

    # 3) 현재 코스피 지수
    curr_k = None
    soup = get_naver_html("https://finance.naver.com/sise/sise_index.naver?code=KOSPI")
    if soup:
        curr_k = float(soup.select_one("#now_value").text.replace(",", ""))
        
    return base_k, curr_p, over_p, curr_k

# --- 3. UI 구성 (요청하신 문구로 100% 반영) ---
st.set_page_config(page_title="주식 계산기", layout="wide")
st.title("📈 주식 계산기") # 제목 수정

with st.sidebar:
    st.header("⚙️ 기준 설정")
    # 요청하신 대로 '주식코드', '코스피 기준날짜'로 명칭 변경
    st.session_state.ticker = st.text_input("주식코드", value=st.session_state.ticker)
    st.session_state.fixed_price = st.number_input("나의 고정 기준가 (원)", value=st.session_state.fixed_price)
    st.session_state.base_date = st.date_input("코스피 기준날짜", value=st.session_state.base_date)
    st.divider()
    st.caption("분석 버튼을 누르면 실시간 데이터를 가져옵니다.")

# --- 4. 분석 실행 ---
if st.button("🔍 현재가 불러오기 및 비교 분석"):
    status = st.empty()
    status.info("🔄 데이터를 불러오는 중입니다... (3초 이상 걸리면 학교 보안망 차단일 수 있습니다)")
    
    base_k, curr_p, over_p, curr_k = fetch_all_data(st.session_state.ticker, st.session_state.base_date)
    
    if base_k and curr_p and curr_k:
        status.empty() # 로딩 메시지 제거
        
        # 수익률 계산
        s_perf = (curr_p - st.session_state.fixed_price) / st.session_state.fixed_price * 100
        m_perf = (curr_k - base_k) / base_k * 100
        diff = s_perf - m_perf

        c1, c2, c3 = st.columns(3)
        with c1: st.metric("정규장 현재가", f"{curr_p:,}원", f"{s_perf:.2f}%")
        with c2: 
            if over_p: st.metric("시간외 단일가", f"{over_p:,}원", f"{((over_p-curr_p)/curr_p*100):.2f}%")
            else: st.write("시간외 데이터 없음")
        with c3: st.metric("현재 코스피 지수", f"{curr_k:,.2f}", f"{m_perf:.2f}%")

        st.divider()
        st.subheader(f"⚖️ 시장 대비 수익률 차이: {diff:+.2f}%p")
        if diff >= 0: st.success(f"현재 시장보다 **{diff:.2f}%p** 높은 성과를 내고 있습니다! 💪")
        else: st.warning(f"현재 시장보다 **{abs(diff):.2f}%p** 하락 중입니다. 힘내세요! ⚠️")
    else:
        status.error("❌ 데이터를 가져오지 못했습니다. 학교 인터넷이 아닌 스마트폰 핫스팟으로 다시 시도해 보세요.")
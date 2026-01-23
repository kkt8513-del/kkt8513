import streamlit as st
import requests
from bs4 import BeautifulSoup
from datetime import datetime

# --- 1. 설정값 고정 (session_state 초기화) ---
if 'ticker' not in st.session_state: st.session_state.ticker = "005380"
if 'fixed_price' not in st.session_state: st.session_state.fixed_price = 549000
if 'base_date' not in st.session_state: st.session_state.base_date = datetime(2026, 1, 21).date()

def safe_get(url, label):
    """데이터를 가져오다 멈추면 즉시 화면에 알림을 띄웁니다."""
    try:
        # 타임아웃을 2.5초로 설정하여 학교 망의 무한 대기 방지
        res = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=2.5)
        res.raise_for_status()
        return BeautifulSoup(res.text, 'html.parser')
    except Exception as e:
        st.error(f"❌ {label} 데이터를 가져오는 중 차단되었습니다. (원인: {e})")
        return None

# --- 2. UI 구성 ---
st.set_page_config(page_title="주식 계산기", layout="wide")
st.title("📊 주식 계산기")

with st.sidebar:
    st.header("⚙️ 기준 설정")
    # key 설정을 통해 사용자가 입력한 값이 세션에 고정됩니다.
    st.text_input("주식코드", key="ticker")
    st.number_input("나의 고정 기준가 (원)", key="fixed_price")
    st.date_input("코스피 기준날짜", key="base_date")
    st.divider()
    st.info("💡 학교 보안망에서는 가급적 '스마트폰 핫스팟' 사용을 권장합니다.")

# --- 3. 분석 실행 (단계별 진행 표시) ---
if st.button("🔍 현재가 불러오기 및 비교 분석"):
    # 어느 단계에서 멈추는지 보여주는 상태바
    with st.status("🚀 데이터를 단계별로 불러오는 중...", expanded=True) as status:
        
        st.write("1️⃣ 기준일 코스피 지수 조회 중...")
        base_k = None
        soup = safe_get(f"https://finance.naver.com/sise/sise_index_day.naver?code=KOSPI&page=1", "과거 코스피")
        if soup:
            d_str = st.session_state.base_date.strftime('%Y%m%d')
            rows = soup.select('table.type_1 tr')
            for r in rows:
                dt = r.select_one('td.date')
                if dt and dt.text.strip().replace('.', '') == d_str:
                    base_k = float(r.select_one('td.number_1').text.replace(',', ''))
                    break
            if not base_k: # 날짜 못 찾으면 첫 줄(최신) 가져오기
                base_k = float(soup.select_one('td.number_1').text.replace(',', ''))
        
        st.write("2️⃣ 현재 주식 가격 조회 중...")
        curr_p, over_p = None, None
        s_soup = safe_get(f"https://finance.naver.com/item/main.naver?code={st.session_state.ticker}", "현재 주가")
        if s_soup:
            curr_p = int(s_soup.select_one(".today .no_today .blind").text.replace(",", ""))
            ot_tag = s_soup.select_one(".no_overtime .blind")
            if ot_tag: over_p = int(ot_tag.text.replace(",", ""))
            
        st.write("3️⃣ 현재 코스피 지수 조회 중...")
        curr_k = None
        k_soup = safe_get("https://finance.naver.com/sise/sise_index.naver?code=KOSPI", "실시간 코스피")
        if k_soup:
            curr_k = float(k_soup.select_one("#now_value").text.replace(",", ""))

        if base_k and curr_p and curr_k:
            status.update(label="✅ 분석 완료!", state="complete", expanded=False)
            
            # 결과 출력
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
            st.subheader(f"⚖️ 시장 대비 성적: {diff:+.2f}%p")
            if diff >= 0: st.success("시장 지수보다 더 좋은 수익률을 기록 중입니다! 🚀")
            else: st.warning("시장 지수보다 하락 폭이 큽니다. 힘내세요! ⚠️")
        else:
            status.update(label="❌ 데이터 불러오기 실패", state="error")
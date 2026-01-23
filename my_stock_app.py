import streamlit as st
import requests
from bs4 import BeautifulSoup
from datetime import datetime

# --- 1. 나만의 기본값 설정 (여기를 선생님의 정보로 바꾸면 새로고침해도 유지됩니다) ---
# TIGER 코스피(091160), TIGER 코리아TOP10(292150) 등 자주 보시는 코드를 넣으세요.
MY_DEFAULT_TICKER = "005380"       # <--- 주식코드 기본값 수정
MY_DEFAULT_PRICE = 549000          # <--- 나의 기준가 기본값 수정
MY_DEFAULT_DATE = datetime(2026, 1, 21).date() # <--- 코스피 기준일 기본값 수정

# 세션 상태 초기화 (입력한 값이 세션 동안 유지되도록 함)
if 'ticker' not in st.session_state: st.session_state.ticker = MY_DEFAULT_TICKER
if 'fixed_price' not in st.session_state: st.session_state.fixed_price = MY_DEFAULT_PRICE
if 'base_date' not in st.session_state: st.session_state.base_date = MY_DEFAULT_DATE

def get_html(url):
    try:
        res = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=3)
        return BeautifulSoup(res.text, 'html.parser') if res.status_code == 200 else None
    except:
        return None

# --- 2. UI 구성 ---
st.set_page_config(page_title="주식 계산기", layout="wide")
st.title("📊 주식 계산기") # 제목 수정 완료

with st.sidebar:
    st.header("⚙️ 기준 설정")
    # key 설정을 통해 입력한 값이 새로고침 전까지는 계속 유지됩니다.
    st.text_input("주식코드", key="ticker") 
    st.number_input("나의 고정 기준가 (원)", key="fixed_price")
    st.date_input("코스피 기준날짜", key="base_date")
    st.divider()
    st.info("💡 새로고침 시 초기화를 방지하려면 코드 상단의 MY_DEFAULT 값을 수정하세요.")

# --- 3. 분석 로직 ---
if st.button("🔍 현재가 불러오기 및 비교 분석"):
    msg = st.empty()
    msg.info("⏳ 실시간 데이터를 분석 중입니다...")

    # A. 과거 코스피 조회
    soup_h = get_html(f"https://finance.naver.com/sise/sise_index_day.naver?code=KOSPI&page=1")
    base_k = None
    if soup_h:
        d_str = st.session_state.base_date.strftime('%Y.%m.%d')
        for r in soup_h.select('table.type_1 tr'):
            dt = r.select_one('td.date')
            if dt and dt.text.strip() == d_str:
                base_k = float(r.select_one('td.number_1').text.replace(',', ''))
                break
        if not base_k: base_k = float(soup_h.select_one('td.number_1').text.replace(',', ''))

    # B. 주식 현재가 및 시간외 거래가 조회
    soup_s = get_html(f"https://finance.naver.com/item/main.naver?code={st.session_state.ticker}")
    curr_p, over_p = None, None
    if soup_s:
        curr_p = int(soup_s.select_one(".today .no_today .blind").text.replace(",", ""))
        ot_tag = soup_s.select_one(".no_overtime .blind")
        if ot_tag: over_p = int(ot_tag.text.replace(",", ""))

    # C. 실시간 코스피 조회
    soup_k = get_html("https://finance.naver.com/sise/sise_index.naver?code=KOSPI")
    curr_k = float(soup_k.select_one("#now_value").text.replace(",", "")) if soup_k else None

    if base_k and curr_p and curr_k:
        msg.empty()
        # 수익률 계산
        s_perf = (curr_p - st.session_state.fixed_price) / st.session_state.fixed_price * 100
        m_perf = (curr_k - base_k) / base_k * 100
        diff = s_perf - m_perf

        col1, col2, col3 = st.columns(3)
        with col1:
            # 주식 가격을 크게(value), 퍼센트를 작게(delta) 표시
            st.metric(label="🚩 주식 현재가", value=f"{curr_p:,}원", delta=f"{s_perf:.2f}%")
        with col2:
            if over_p:
                ot_perf = (over_p - curr_p) / curr_p * 100
                st.metric(label="🕒 시간외 거래가", value=f"{over_p:,}원", delta=f"{ot_perf:+.2f}%")
            else:
                st.subheader("🕒 시간외 거래가")
                st.write("데이터 없음 (16시 이후)")
        with col3:
            # 코스피 지수를 크게(value) 표시
            st.metric(label="📉 코스피 지수", value=f"{curr_k:,.2f}", delta=f"{m_perf:.2f}%")
            st.caption(f"기준일({st.session_state.base_date}) 지수: {base_k:,.2f}")

        st.divider()
        st.subheader(f"⚖️ 시장 대비 수익률 차이: {diff:+.2f}%p")
        if diff >= 0: st.success(f"시장보다 **{diff:.2f}%p** 더 높은 수익률을 기록 중입니다! 🚀")
        else: st.warning(f"시장보다 **{abs(diff):.2f}%p** 하락 중입니다. ⚠️")
    else:
        msg.error("❌ 데이터를 가져오지 못했습니다. 학교 보안망 차단 시 핫스팟을 사용해 보세요.")
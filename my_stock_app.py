import streamlit as st
import requests
from bs4 import BeautifulSoup
from datetime import datetime

# --- 세션 상태 초기화 ---
if 'ticker' not in st.session_state:
    st.session_state.ticker = "005380"
if 'fixed_price' not in st.session_state:
    st.session_state.fixed_price = 549000
if 'base_date' not in st.session_state:
    st.session_state.base_date = datetime(2026, 1, 21)
if 'base_kospi' not in st.session_state:
    st.session_state.base_kospi = 4952.53

# --- 데이터 추출 함수 (타임아웃 및 오류 처리 강화) ---
def get_realtime_data(ticker_code):
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
        
        # 1. 주식 가격 가져오기 (5초 내 응답 없으면 중단)
        stock_url = f"https://finance.naver.com/item/main.naver?code={ticker_code}"
        stock_res = requests.get(stock_url, headers=headers, timeout=5)
        stock_soup = BeautifulSoup(stock_res.text, 'html.parser')
        price_tag = stock_soup.select_one(".today .no_today .blind")
        
        if not price_tag:
            return "주식 코드를 찾을 수 없습니다.", None
        current_price = int(price_tag.text.replace(",", ""))

        # 2. 코스피 지수 가져오기
        kospi_url = "https://finance.naver.com/sise/sise_index.naver?code=KOSPI"
        kospi_res = requests.get(kospi_url, headers=headers, timeout=5)
        kospi_soup = BeautifulSoup(kospi_res.text, 'html.parser')
        kospi_tag = kospi_soup.select_one("#now_value")
        
        if not kospi_tag:
            return "코스피 지수를 가져올 수 없습니다.", None
        current_kospi = float(kospi_tag.text.replace(",", ""))
        
        return current_price, current_kospi
    except requests.exceptions.Timeout:
        return "네트워크 연결 시간이 초과되었습니다 (학교 방화벽 확인 필요)", None
    except Exception as e:
        return f"오류 발생: {str(e)}", None

# --- UI 구성 ---
st.set_page_config(page_title="주식 비교 관리기", layout="wide")
st.title("🚀 실시간 주식 vs 시장 수익률 비교")

with st.sidebar:
    st.header("⚙️ 설정")
    st.session_state.ticker = st.text_input("종목 코드", value=st.session_state.ticker)
    st.session_state.fixed_price = st.number_input("나의 고정 기준가", value=st.session_state.fixed_price)
    st.session_state.base_date = st.date_input("코스피 기준일", value=st.session_state.base_date)
    st.session_state.base_kospi = st.number_input("기준일 지수", value=st.session_state.base_kospi)

# 버튼 클릭 시 로직
if st.button("📊 분석 및 업데이트"):
    status_text = st.empty() # 진행 상태를 표시할 빈 공간
    status_text.info("🔍 데이터를 불러오는 중입니다...")
    
    curr_price, curr_kospi = get_realtime_data(st.session_state.ticker)
    
    # 결과가 숫자인지 확인 (오류 메시지가 아니면)
    if isinstance(curr_price, int) and isinstance(curr_kospi, float):
        status_text.empty() # 진행중 메시지 삭제
        
        # 수익률 계산 및 화면 출력 (기존과 동일)
        stock_perf = (curr_price - st.session_state.fixed_price) / st.session_state.fixed_price * 100
        market_perf = (curr_kospi - st.session_state.base_kospi) / st.session_state.base_kospi * 100
        diff = stock_perf - market_perf

        col1, col2 = st.columns(2)
        col1.metric("현재가", f"{curr_price:,}원", f"{stock_perf:.2f}%")
        col2.metric("코스피", f"{curr_kospi:,.2f}", f"{market_perf:.2f}%")
        
        st.divider()
        st.subheader(f"시장 대비 성적: {diff:+.2f}%p")
        if diff >= 0: st.success("잘 방어하고 있습니다!")
        else: st.warning("시장보다 더 하락했습니다.")
    else:
        # 오류 발생 시 메시지 출력
        status_text.error(curr_price)
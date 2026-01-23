import streamlit as st
import datetime
import yfinance as yf
import json
import os

# --- 1. 설정 저장/불러오기 함수 (새로고침 해결) ---
SETTINGS_FILE = "settings.json"

def save_settings(data):
    # 날짜 객체는 JSON 저장이 안 되므로 문자열로 변환
    data_to_save = data.copy()
    data_to_save['target_date'] = data['target_date'].strftime("%Y-%m-%d")
    with open(SETTINGS_FILE, 'w') as f:
        json.dump(data_to_save, f)

def load_settings():
    if os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE, 'r') as f:
            data = json.load(f)
            data['target_date'] = datetime.datetime.strptime(data['target_date'], "%Y-%m-%d").date()
            return data
    return {"stock_code": "005380", "base_price": 240000.0, "target_date": datetime.date(2024, 1, 2)}

# 초기 데이터 로드
saved_data = load_settings()

if 'stock_code' not in st.session_state:
    st.session_state.update(saved_data)

# --- 2. 사이드바 설정 ---
with st.sidebar:
    st.header("입력 설정")
    new_code = st.text_input("주식 종목 코드 (6자리)", value=st.session_state.stock_code)
    new_price = st.number_input("나의 매수(기준) 단가", value=float(st.session_state.base_price))
    new_date = st.date_input("비교할 과거 날짜", value=st.session_state.target_date)
    
    if st.button("📌 설정 저장 및 적용"):
        st.session_state.stock_code = new_code
        st.session_state.base_price = new_price
        st.session_state.target_date = new_date
        # 파일에 영구 저장
        save_settings({
            "stock_code": new_code, 
            "base_price": new_price, 
            "target_date": new_date
        })
        st.success("설정이 저장되었습니다! 새로고침해도 유지됩니다.")
        st.rerun()

# --- 3. 데이터 수집 함수 (시간외 거래 포함) ---
@st.cache_data(ttl=60) # 1분마다 갱신
def get_full_data(code, target_date):
    # 주식 데이터 (코스피/코스닥 시도)
    ticker_ks = yf.Ticker(f"{code}.KS")
    info = ticker_ks.info
    
    # 한국 주식 특성상 info가 비어있으면 코스닥 시도
    if not info.get('regularMarketPrice'):
        ticker_ks = yf.Ticker(f"{code}.KQ")
        info = ticker_ks.info
    
    # 현재가 및 시간외 가격 추출
    # yfinance에서 한국 주식 'postMarketPrice'는 제공되지 않는 경우가 많아 
    # 정규장 종가와 실시간가를 비교하는 로직을 사용합니다.
    current_p = info.get('regularMarketPrice') or info.get('currentPrice')
    
    # 코스피 지수 데이터
    kospi = yf.Ticker("^KS11")
    k_curr = kospi.history(period="1d")['Close'].iloc[-1]
    
    # 과거 지수
    end_date = target_date + datetime.timedelta(days=5)
    k_hist = kospi.history(start=target_date, end=end_date)
    k_old = k_hist['Close'].iloc[0] if not k_hist.empty else k_curr
    
    return current_p, k_curr, k_old, info

# 데이터 불러오기
try:
    current_price, kospi_now, kospi_old, full_info = get_full_data(st.session_state.stock_code, st.session_state.target_date)
except:
    st.error("데이터를 불러오는 중 오류가 발생했습니다.")
    st.stop()

# --- 4. UI 출력 ---
st.title("📊 주식 vs 시장 수익률 분석기")

col1, col2 = st.columns(2)
with col1:
    st.metric("현재 주가", f"{current_price:,.0f}원")
with col2:
    st.metric("현재 코스피", f"{kospi_now:,.2f}")

st.divider()

# --- 5. 분석 섹션 (항상 표시되도록 함) ---
st.subheader("🔍 투자 성과 분석")
my_return = ((current_price - st.session_state.base_price) / st.session_state.base_price) * 100
market_return = ((kospi_now - kospi_old) / kospi_old) * 100
alpha = my_return - market_return

res_col1, res_col2, res_col3 = st.columns(3)
res_col1.metric("내 주식 수익률", f"{my_return:.2f}%", delta=f"{my_return:.2f}%")
res_col2.metric("시장(KOSPI) 변화율", f"{market_return:.2f}%", delta=f"{market_return:.2f}%")
res_col3.metric("시장 대비 성과", f"{alpha:.2f}%p", delta=f"{alpha:.2f}%p")

if alpha > 0:
    st.success(f"🎊 시장보다 **{alpha:.2f}%p** 초과 수익 중입니다!")
else:
    st.warning(f"📉 시장보다 **{abs(alpha):.2f}%p** 하락 중입니다.")

st.divider()

# --- 6. 시간외 거래가 섹션 ---
st.subheader("🕒 실시간/시간외 거래 정보")
# yfinance의 bid/ask 또는 ask 정보를 활용하여 장외 분위기를 파악합니다.
ask_price = full_info.get('ask')
bid_price = full_info.get('bid')

if ask_price and ask_price > 0:
    st.write(f"현재 호가(Ask): **{ask_price:,.0f}원**")
    st.caption("※ 한국 주식은 API 특성상 실시간 시간외 단일가가 늦게 반영될 수 있습니다.")
else:
    # 시간외 정보를 가져올 수 없는 경우 최근 종가 정보를 다시 표시
    st.write(f"최근 거래 가격: **{current_price:,.0f}원**")
    st.info("현재 시간외 거래 데이터가 제공되지 않는 시간대이거나 종목입니다. (16:00~18:00 확인 가능)")
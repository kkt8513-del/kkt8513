import streamlit as st
import yfinance as yf
import pandas as pd
from datetime import datetime

# 앱 설정 및 제목
st.set_page_config(page_title="주식/코스피 비교 관리기", layout="wide")
st.title("📊 주식 vs 코스피 상대 수익률 비교")

# 1. 왼쪽 사이드바 설정 영역
with st.sidebar:
    st.header("⚙️ 기준 설정")
    ticker = st.text_input("종목 코드 입력", "005930.KS")
    # 사용자님이 원하는 '고정 기준가' (이 금액은 변하지 않습니다)
    fixed_price = st.number_input("나의 고정 기준가 (원)", min_value=0, value=70000)
    # 코스피 지수의 0% 기준점이 될 날짜
    base_date = st.date_input("코스피 지수 기준일", datetime(2024, 1, 2))

if st.button("🔍 현재가 불러오기 및 비교 분석"):
    with st.spinner('실시간 데이터를 불러오는 중...'):
        # 주식 및 코스피 데이터 가져오기
        stock = yf.Ticker(ticker)
        stock_hist = stock.history(period="1d")
        
        kospi = yf.Ticker("^KS11")
        kospi_hist = kospi.history(start=base_date)
        
        if stock_hist.empty or kospi_hist.empty:
            st.error("데이터를 가져오지 못했습니다. 종목 코드나 날짜를 확인해 주세요.")
        else:
            # 2. 데이터 추출
            current_stock_price = stock_hist['Close'].iloc[-1] # 현재 주식 가격
            base_kospi_val = kospi_hist['Close'].iloc[0]      # 기준일 코스피 지수
            current_kospi_val = kospi_hist['Close'].iloc[-1]  # 현재 코스피 지수
            
            # 3. 변동률 계산
            # 내 주식 변동률: (현재가 - 고정가) / 고정가
            stock_perf = (current_stock_price - fixed_price) / fixed_price * 100
            # 코스피 변동률: (현재지수 - 기준일지수) / 기준일지수
            market_perf = (current_kospi_val - base_kospi_val) / base_kospi_val * 100
            # 상대적 차이 (손절 기준)
            diff = stock_perf - market_perf

            # 4. 화면 표시 (결과 리포트)
            st.divider()
            
            # 주식 변동 현황
            st.subheader("1️⃣ 내 주식 변동 현황")
            col1, col2, col3 = st.columns(3)
            col1.metric("나의 고정 기준가", f"{fixed_price:,.0f}원")
            col2.metric("현재 주식 가격", f"{current_stock_price:,.0f}원")
            col3.metric("고정가 대비 변동", f"{stock_perf:.2f}%", delta=f"{stock_perf:.2f}%")
            
            # 코스피 변동 현황
            st.subheader("2️⃣ 코스피 지수 변동 현황")
            col4, col5, col6 = st.columns(3)
            col4.metric(f"기준일({base_date}) 지수", f"{base_kospi_val:,.2f}")
            col5.metric("현재 코스피 지수", f"{current_kospi_val:,.2f}")
            col6.metric("지수 변동률", f"{market_perf:.2f}%", delta=f"{market_perf:.2f}%")
            
            st.divider()

            # 최종 분석 결과
            st.subheader("3️⃣ 최종 비교 분석 및 알림")
            
            # 지수 대비 하락폭이 크면 빨간색 delta 표시
            st.metric("코스피 지수 대비 상대 수익률", f"{diff:.2f}%p", 
                      delta=f"{diff:.2f}%p", delta_color="inverse")

            if diff <= -10:
                st.error(f"🚨 [손절 권고] 지수보다 {abs(diff):.2f}%p 더 많이 하락한 상태입니다!")
                st.write(f"현재 주식은 {stock_perf:.1f}% 변한 반면, 코스피는 {market_perf:.1f}% 변했습니다.")
            else:
                st.success(f"✅ [보유 가능] 지수 대비 변동폭이 아직 {diff:.2f}%p로 안정권입니다.")
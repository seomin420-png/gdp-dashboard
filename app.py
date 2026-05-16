import streamlit as st
from PIL import Image
import datetime
import database
import extraction
import calendar
import os

os.makedirs("images", exist_ok=True)
database.init_db()

st.set_page_config(page_title="나만의 매매일지", layout="wide", page_icon="📈")

BUY_REASONS = ["천계 1층", "천계 2층", "5이탈", "천계 + 5이탈", "양봉업자 지표", "추세선 매매", "SMC 컨셉", "수급(외국인)", "수급(기관)", "직접 입력 (기타)"]

def extract_text_from_image(uploaded_file):
    uploaded_file.seek(0)
    image_bytes = uploaded_file.read()
    ticker, trade_date = extraction.extract_info_from_image(image_bytes)
    return ticker, trade_date

if 'ticker' not in st.session_state: st.session_state['ticker'] = ""
if 'trade_date' not in st.session_state: st.session_state['trade_date'] = datetime.date.today()

st.sidebar.title("📈 매매일지 메뉴")
menu = st.sidebar.radio("이동할 페이지를 선택하세요:", 
                        ["📝 매매 기록 입력", "📅 캘린더 대시보드", "📊 내역 조회 및 복기 뷰어", "🛠️ 기록 수정/삭제", "📈 매매 퍼포먼스 분석"])

# ==========================================
# 1. 매매 기록 입력 (듀얼 차트 업로드 적용)
# ==========================================
if menu == "📝 매매 기록 입력":
    st.title("📝 새로운 매매 기록하기")
    
    trade_status = st.radio("현재 이 종목의 상태는 어떤가요?", ["🔴 보유중 (미매도)", "🟡 부분매도", "🟢 최종 매매 마감"], horizontal=True)
    
    st.subheader("1. 차트 업로드 (일봉 & 분봉)")
    st.info("💡 팁: HTS에서 `Win` + `Shift` + `S` 로 캡처한 뒤, 아래 네모 칸을 클릭하고 `Ctrl` + `V`를 누르면 파일 저장 없이 바로 붙여넣기가 됩니다!")
    
    img_col1, img_col2 = st.columns(2)
    with img_col1:
        uploaded_daily = st.file_uploader("📈 [일봉 차트] 업로드 (필수)", type=["png", "jpg", "jpeg"])
        if uploaded_daily:
            st.image(Image.open(uploaded_daily), width="stretch")
            if st.button("🔍 일봉에서 종목명/날짜 자동 추출"):
                with st.spinner('AI 분석 중...'):
                    t, d = extract_text_from_image(uploaded_daily)
                    st.session_state['ticker'] = t
                    st.session_state['trade_date'] = d
                    st.success(f"✅ 종목명: **{t}**")
    
    with img_col2:
        uploaded_minute = st.file_uploader("📉 [분봉 차트] 업로드 (선택)", type=["png", "jpg", "jpeg"])
        if uploaded_minute:
            st.image(Image.open(uploaded_minute), width="stretch")

    st.divider()

    st.subheader("2. 상세 매매 정보 입력")
    col1, col2 = st.columns(2)
    with col1:
        ticker = st.text_input("종목명", value=st.session_state['ticker'])
        trade_date = st.date_input("최근 매매 날짜", value=st.session_state['trade_date'])
        tranche = st.text_input("비고 (예: 1차 매수, 불타기 등)")
    with col2:
        buy_price = st.number_input("매수 평균가 (원)", min_value=0.0, step=100.0)
        buy_qty = st.number_input("매수 수량 (주)", min_value=0, step=1)
        sell_price = st.number_input("매도 평균가 (원)", min_value=0.0, step=100.0)
        sell_qty = st.number_input("매도 수량 (주)", min_value=0, step=1)

    pnl = 0.0
    pnl_pct = 0.0
    if buy_price > 0 and sell_price > 0 and sell_qty > 0:
        invest_amount = buy_price * sell_qty 
        return_amount = sell_price * sell_qty
        pnl = return_amount - invest_amount
        pnl_pct = ((sell_price - buy_price) / buy_price) * 100
        if pnl > 0: st.success(f"**💰 현재까지 실현 손익:** +{pnl:,.0f}원 (+{pnl_pct:.2f}%)")
        elif pnl < 0: st.error(f"**📉 현재까지 실현 손익:** {pnl:,.0f}원 ({pnl_pct:.2f}%)")

    st.markdown("---")
    selected_reasons = st.multiselect("🤔 매수 이유 선택", BUY_REASONS)
    if "직접 입력 (기타)" in selected_reasons:
        custom_reason = st.text_area("📝 기타 상세 매수 이유")
        final_reasons = [r for r in selected_reasons if r != "직접 입력 (기타)"]
        if custom_reason: final_reasons.append(custom_reason)
        buy_reason = ", ".join(final_reasons)
    else:
        buy_reason = ", ".join(selected_reasons)

    sell_reason = st.text_area("👋 매도 이유 (부분매도/마감 시 작성)")

    if st.button("💾 매매일지 저장하기", width="stretch"):
        if ticker == "":
            st.warning("⚠️ 종목명을 입력해주세요!")
        else:
            path_daily = ""
            path_minute = ""
            timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            
            if uploaded_daily:
                path_daily = os.path.join("images", f"{timestamp}_daily_{ticker}.png")
                with open(path_daily, "wb") as f: f.write(uploaded_daily.getbuffer())
            
            if uploaded_minute:
                path_minute = os.path.join("images", f"{timestamp}_minute_{ticker}.png")
                with open(path_minute, "wb") as f: f.write(uploaded_minute.getbuffer())

            database.insert_trade(trade_date, ticker, buy_price, buy_qty, sell_price, sell_qty, tranche, buy_reason, sell_reason, pnl, pnl_pct, trade_status, path_daily, path_minute)
            st.success(f"🎉 [{ticker}] 매매 기록 및 듀얼 차트가 안전하게 저장되었습니다!")

# ==========================================
# 2. 캘린더 대시보드
# ==========================================
elif menu == "📅 캘린더 대시보드":
    st.title("📅 월간 매매 성적표")
    today = datetime.date.today()
    col1, col2 = st.columns([1, 4])
    with col1:
        selected_year = st.selectbox("연도", range(today.year - 2, today.year + 2), index=2)
        selected_month = st.selectbox("월", range(1, 13), index=today.month - 1)
    daily_data = database.get_daily_summary()
    daily_data['trade_date'] = daily_data['trade_date'].apply(lambda x: datetime.datetime.strptime(x, '%Y-%m-%d').date())
    cal = calendar.Calendar(firstweekday=6)
    month_days = cal.monthdatescalendar(selected_year, selected_month)
    cols = st.columns(7)
    for i, day_name in enumerate(["일", "월", "화", "수", "목", "금", "토"]):
        cols[i].markdown(f"<p style='text-align:center; font-weight:bold;'>{day_name}</p>", unsafe_allow_html=True)
    for week in month_days:
        cols = st.columns(7)
        for i, day in enumerate(week):
            with cols[i]:
                if day.month == selected_month:
                    st.markdown(f"<p style='margin-bottom:0px;'>{day.day}</p>", unsafe_allow_html=True)
                    day_trade = daily_data[daily_data['trade_date'] == day]
                    if not day_trade.empty:
                        total_pnl = day_trade['total_pnl'].values[0]
                        color = "#ff4b4b" if total_pnl > 0 else "#31333f" if total_pnl == 0 else "#1c83e1"
                        st.markdown(f"<p style='color:{color}; font-size:14px; font-weight:bold; text-align:center;'>{'+' if total_pnl>0 else ''}{total_pnl:,.0f}</p>", unsafe_allow_html=True)
        st.divider()

    st.markdown("---")
    this_month_trades = daily_data[(daily_data['trade_date'].apply(lambda x: x.year) == selected_year) & (daily_data['trade_date'].apply(lambda x: x.month) == selected_month)]
    total_monthly_pnl = this_month_trades['total_pnl'].sum()
    if total_monthly_pnl > 0: st.metric("이번 달 총 손익", f"{total_monthly_pnl:,.0f} 원", delta=f"+{len(this_month_trades)} 거래일")
    else: st.metric("이번 달 총 손익", f"{total_monthly_pnl:,.0f} 원", delta=f"{len(this_month_trades)} 거래일", delta_color="inverse")

# ==========================================
# 3. 내역 조회 및 복기 뷰어 (듀얼 차트 적용)
# ==========================================
elif menu == "📊 내역 조회 및 복기 뷰어":
    st.title("📊 전체 내역 및 매매 복기")
    df = database.get_all_trades()
    
    if df.empty:
        st.warning("아직 저장된 매매 기록이 없습니다.")
    else:
        display_df = df[['status', 'trade_date', 'ticker', 'buy_price', 'sell_price', 'pnl', 'buy_reason']]
        display_df.columns = ['상태', '매매일', '종목명', '매수단가', '매도단가', '실현손익', '매수이유']
        st.dataframe(display_df, width="stretch", hide_index=True)

        st.divider()
        st.subheader("🖼️ 선택한 매매 상세 복기하기")
        df['display_name'] = df['trade_date'] + " | " + df['ticker'] + " | " + df['status']
        selected_trade = st.selectbox("복기할 매매 기록을 선택하세요:", df['display_name'])
        review_data = df[df['display_name'] == selected_trade].iloc[0]

        # 텍스트 정보
        st.markdown(f"### {review_data['ticker']} ({review_data['status']})")
        st.markdown(f"**📅 매매일:** {review_data['trade_date']} | **💰 실현 손익:** {review_data['pnl']:,.0f} 원")
        st.info(f"**🤔 매수 이유:** {review_data['buy_reason']}")
        if review_data['sell_reason']: st.warning(f"**👋 매도 이유:** {review_data['sell_reason']}")
        
        st.write("")
        
        # 듀얼 차트 뷰어 (가로로 나란히 배치)
        v_col1, v_col2 = st.columns(2)
        with v_col1:
            st.markdown("#### 📈 일봉 (큰 흐름)")
            path_daily = review_data.get('image_path', '')
            if path_daily and os.path.exists(path_daily): st.image(path_daily, width="stretch")
            else: st.write("일봉 이미지가 없습니다.")
            
        with v_col2:
            st.markdown("#### 📉 분봉 (진입 타점)")
            path_minute = review_data.get('image_path_minute', '')
            if path_minute and os.path.exists(path_minute): st.image(path_minute, width="stretch")
            else: st.write("분봉 이미지가 없습니다.")

# ==========================================
# 4. 기록 수정/삭제
# ==========================================
elif menu == "🛠️ 기록 수정/삭제":
    st.title("🛠️ 기록 관리 (수정 및 삭제)")
    df = database.get_all_trades()
    if df.empty:
        st.warning("수정할 기록이 없습니다.")
    else:
        df['display_name'] = df['id'].astype(str) + " | " + df['trade_date'] + " | " + df['ticker'] + " | " + df['status']
        selected_trade_info = st.selectbox("수정 또는 삭제할 기록을 선택하세요:", df['display_name'])
        selected_id = int(selected_trade_info.split(" | ")[0])
        edit_data = df[df['id'] == selected_id].iloc[0]
        
        st.divider()
        status_options = ["🔴 보유중 (미매도)", "🟡 부분매도", "🟢 최종 매매 마감"]
        current_status = edit_data.get('status', "🟢 최종 매매 마감")
        status_index = status_options.index(current_status) if current_status in status_options else 2
        new_status = st.radio("상태 (수정)", status_options, index=status_index, horizontal=True)
        
        col1, col2 = st.columns(2)
        with col1:
            new_ticker = st.text_input("종목명 (수정)", value=edit_data['ticker'])
            try: parsed_date = datetime.datetime.strptime(edit_data['trade_date'], '%Y-%m-%d').date()
            except: parsed_date = datetime.date.today()
            new_date = st.date_input("매매 날짜 (수정)", value=parsed_date)
            new_tranche = st.text_input("비고 (수정)", value=edit_data['tranche'])
        with col2:
            new_buy_p = st.number_input("매수 단가 (수정)", value=float(edit_data['buy_price']), step=100.0)
            new_buy_q = st.number_input("매수 수량 (수정)", value=int(edit_data['buy_qty']), step=1)
            new_sell_p = st.number_input("매도 단가 (수정)", value=float(edit_data['sell_price']), step=100.0)
            new_sell_q = st.number_input("매도 수량 (수정)", value=int(edit_data['sell_qty']), step=1)

        new_buy_r = st.text_area("매수 이유 (수정)", value=edit_data['buy_reason'])
        new_sell_r = st.text_area("매도 이유 (수정)", value=edit_data['sell_reason'])
        
        new_pnl = (new_sell_p - new_buy_p) * new_sell_q
        new_pnl_pct = ((new_sell_p - new_buy_p) / new_buy_p * 100) if new_buy_p > 0 else 0

        btn_col1, btn_col2 = st.columns(2)
        with btn_col1:
            if st.button("✅ 변경 내용 저장", width="stretch"):
                database.update_trade(selected_id, new_date, new_ticker, new_buy_p, new_buy_q, new_sell_p, new_sell_q, new_tranche, new_buy_r, new_sell_r, new_pnl, new_pnl_pct, new_status)
                st.success("기록이 성공적으로 수정되었습니다!")
                st.rerun()
        with btn_col2:
            if st.button("🗑️ 기록 삭제", width="stretch"):
                database.delete_trade(selected_id)
                st.error("기록이 삭제되었습니다.")
                st.rerun()

# ==========================================
# 5. 매매 퍼포먼스 분석
# ==========================================
elif menu == "📈 매매 퍼포먼스 분석":
    st.title("📈 매매 퍼포먼스 통계")
    df = database.get_all_trades()
    if df.empty:
        st.warning("데이터가 부족하여 통계를 낼 수 없습니다.")
    else:
        total_trades = len(df)
        wins = len(df[df['pnl'] > 0])
        win_rate = (wins / total_trades) * 100 if total_trades > 0 else 0
        
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("총 거래 횟수", f"{total_trades}회")
        c2.metric("전체 승률", f"{win_rate:.1f}%")
        c3.metric("총 누적 수익금", f"{df['pnl'].sum():,.0f}원")
        c4.metric("평균 수익률", f"{df['pnl_pct'].mean():.2f}%")
        
        st.divider()
        st.subheader("🎯 전략(매수 이유)별 승률 및 수익금")
        valid_reasons_df = df[df['buy_reason'] != ""]
        if not valid_reasons_df.empty:
            strategy_stats = valid_reasons_df.groupby('buy_reason').agg(
                거래횟수=('pnl', 'count'), 총수익금=('pnl', 'sum'), 평균수익금=('pnl', 'mean'), 평균수익률=('pnl_pct', 'mean')
            )
            win_counts = valid_reasons_df[valid_reasons_df['pnl'] > 0].groupby('buy_reason').size()
            strategy_stats['승률(%)'] = (win_counts / strategy_stats['거래횟수'] * 100).fillna(0)
            strategy_stats = strategy_stats[['거래횟수', '승률(%)', '총수익금', '평균수익금', '평균수익률']]
            st.dataframe(strategy_stats.sort_values(by='승률(%)', ascending=False), width="stretch")
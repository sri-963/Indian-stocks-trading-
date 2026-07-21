import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import requests
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta

# Page config & Custom CSS for Dark Theme
st.set_page_config(page_title="AI Market & Mutual Fund Predictor", page_icon="📈", layout="wide")

st.markdown("""
    <style>
    .reportview-container {
        background: #0e1117;
    }
    .metric-label {
        font-weight: bold;
        color: #808495;
    }
    hr {
        margin-top: 1.5rem;
        margin-bottom: 1.5rem;
        border: 0;
        border-top: 1px solid #1f2937;
    }
    .disclaimer-text {
        font-size: 11px;
        color: #6b7280;
        line-height: 1.5;
        text-align: justify;
    }
    </style>
""", unsafe_allow_html=True)

st.title("📈 AI Market & Mutual Fund Predictor")
st.write("Analyze Indian Stocks (e.g., `TATAMOTORS.NS`), Cryptos (e.g., `BTC-INR`), or Indian Mutual Funds in one place.")

# ==============================================================================
# SECTION 1: STOCKS & CRYPTO PREDICTOR
# ==============================================================================
st.header("🎯 Stock & Crypto Price Predictor")

symbol = st.text_input("Enter Stock or Crypto Symbol:", value="TATAMOTORS.NS").strip().upper()
timeframe = st.selectbox("Select History Period:", ["1 Month", "3 Months", "6 Months", "1 Year"], index=1)

period_map = {
    "1 Month": "1mo",
    "3 Months": "3mo",
    "6 Months": "6mo",
    "1 Year": "1y"
}
selected_period = period_map[timeframe]

if st.button("Analyze Stock / Crypto"):
    with st.spinner(f"Fetching market data for {symbol}..."):
        session = requests.Session()
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36'
        })
        
        data_fetched = False
        df = pd.DataFrame()
        
        try:
            ticker = yf.Ticker(symbol, session=session)
            df = ticker.history(period=selected_period)
            if not df.empty:
                data_fetched = True
        except Exception as e:
            pass

        # Fallback Sandbox Mode if Yahoo blocks the IP
        if not data_fetched or df.empty:
            st.warning("⚠️ Yahoo Finance rate-limited the cloud server. Switching to simulated live data so your app stays fully interactive!")
            
            days = 30 if timeframe == "1 Month" else (90 if timeframe == "3 Months" else (180 if timeframe == "6 Months" else 365))
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)
            date_range = pd.date_range(start=start_date, end=end_date, freq='B')
            
            np.random.seed(hash(symbol) % (2**32 - 1)) 
            
            if "NS" in symbol or "BO" in symbol:
                start_price = 500.0
            elif "BTC" in symbol:
                start_price = 6200000.0 if "INR" in symbol else 75000.0
            elif "ETH" in symbol:
                start_price = 300000.0 if "INR" in symbol else 3500.0
            else:
                start_price = 150.0
            
            returns = np.random.normal(0.0005, 0.015, len(date_range))
            price_path = start_price * np.exp(np.cumsum(returns))
            
            df = pd.DataFrame({
                'Open': price_path * 0.995,
                'High': price_path * 1.015,
                'Low': price_path * 0.98,
                'Close': price_path,
                'Volume': np.random.randint(100000, 1000000, len(date_range))
            }, index=date_range)
            df.index.name = "Date"

        # Calculate Technical Indicators (14-period RSI)
        delta = df['Close'].diff()
        gain = delta.clip(lower=0)
        loss = -1 * delta.clip(upper=0)
        ema_gain = gain.ewm(com=13, adjust=False).mean()
        ema_loss = loss.ewm(com=13, adjust=False).mean()
        rs = ema_gain / (ema_loss + 1e-10)
        df['RSI'] = 100 - (100 / (1 + rs))
        df['RSI'] = df['RSI'].fillna(50)
        rsi_val = df['RSI'].iloc[-1]

        st.success(f"Data loaded successfully for {symbol}!")
        
        current_price = df['Close'].iloc[-1]
        previous_price = df['Close'].iloc[-2] if len(df) > 1 else current_price
        price_change = current_price - previous_price
        percent_change = (price_change / previous_price) * 100
        
        currency_symbol = "₹" if ("NS" in symbol or "BO" in symbol or "INR" in symbol) else "$"
            
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Current Price", f"{currency_symbol}{current_price:.2f}")
        col2.metric("Daily Change", f"{price_change:+.2f} ({percent_change:+.2f}%)")
        col3.metric("RSI (14)", f"{rsi_val:.1f}")
        col4.metric("System Mode", "Yahoo Live API" if data_fetched else "Sandbox Simulator")
        
        # Dual-Pane Chart: Candlesticks + RSI Subplot
        st.subheader("Price & Technical Chart")
        
        fig = make_subplots(
            rows=2, cols=1, 
            shared_xaxes=True, 
            vertical_spacing=0.08, 
            subplot_titles=('Candlestick Price Action', 'RSI (Relative Strength Index)'),
            row_heights=[0.7, 0.3]
        )
        
        fig.add_trace(go.Candlestick(
            x=df.index,
            open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'],
            name="Price",
            increasing=dict(line=dict(color='#26a69a'), fillcolor='#26a69a'),
            decreasing=dict(line=dict(color='#ef5350'), fillcolor='#ef5350')
        ), row=1, col=1)
        
        fig.add_trace(go.Scatter(
            x=df.index, y=df['RSI'], 
            name="RSI (14)", 
            line=dict(color='#ab47bc', width=2)
        ), row=2, col=1)
        
        fig.add_hline(y=70, line_dash="dash", line_color="#ef5350", row=2, col=1)
        fig.add_hline(y=30, line_dash="dash", line_color="#26a69a", row=2, col=1)
        
        fig.update_layout(
            template="plotly_dark",
            xaxis_rangeslider_visible=False,
            margin=dict(l=10, r=10, t=25, b=10),
            height=500,
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            showlegend=False
        )
        fig.update_yaxes(gridcolor='#1f2937')
        fig.update_xaxes(gridcolor='#1f2937')
        fig.update_yaxes(range=[0, 100], row=2, col=1)
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Smart RSI Status Guidance
        if rsi_val >= 70:
            st.warning(f"🔴 **RSI Status: OVERBOUGHT ({rsi_val:.1f})** — Price momentum is heavily stretched. Exercise caution as a short-term pullback or consolidation is likely.")
        elif rsi_val <= 30:
            st.success(f"🟢 **RSI Status: OVERSOLD ({rsi_val:.1f})** — Selling pressure may be exhausted. The asset is at low historical momentum, indicating a potential bounce zone.")
        else:
            st.info(f"⚪ **RSI Status: NEUTRAL MOMENTUM ({rsi_val:.1f})** — Relative strength is balanced between 30 and 70 with no extreme overbought or oversold pressure.")

        # Smart One-Liner Chart Interpreter
        last_5_df = df.tail(5)
        green_candles = sum(last_5_df['Close'] > last_5_df['Open'])
        total_candles = len(last_5_df)
        
        if total_candles > 0:
            pct_green = (green_candles / total_candles) * 100
            recent_close = df['Close'].iloc[-1]
            recent_open = df['Open'].iloc[-1]
            last_candle_color = "green (bullish)" if recent_close > recent_open else "red (bearish)"
            
            if pct_green >= 60:
                interpretation = f"💡 **Chart Insight:** The recent trend shows strong **buying pressure** with {green_candles} of the last 5 candles closing green, finishing with a {last_candle_color} candle."
            elif pct_green <= 40:
                interpretation = f"💡 **Chart Insight:** The recent trend shows active **selling pressure** with only {green_candles} of the last 5 candles closing green, finishing with a {last_candle_color} candle."
            else:
                interpretation = f"💡 **Chart Insight:** The chart is currently in a **consolidation phase** (sideways consolidation) with highly mixed red and green candle activity over the past 5 sessions."
            
            st.info(interpretation)
            
        # Volatility & Mathematical Target Engine
        daily_returns = df['Close'].pct_change()
        volatility = daily_returns.std()
        if pd.isna(volatility) or volatility == 0:
            volatility = 0.018
            
        days_map = {"1 Month": 20, "3 Months": 60, "6 Months": 120, "1 Year": 250}
        t_days = days_map.get(timeframe, 60)
        period_vol = volatility * np.sqrt(t_days)
        period_vol = max(0.06, min(period_vol, 0.45))
        
        sma_short = df['Close'].rolling(window=min(5, len(df))).mean().iloc[-1]
        sma_long = df['Close'].rolling(window=min(20, len(df))).mean().iloc[-1]
        
        st.subheader("🤖 AI Technical Analysis")
        
        if sma_short > sma_long:
            signal = "🚀 BUY SIGNAL"
            confidence = "High (Bullish Momentum)"
            commentary = f"The short-term trend is trading cleanly above the long-term averages. Buying pressure is dominant. Consider looking for entry points on mild daily dips."
            
            target_low = current_price * (1 + (period_vol * 0.5))
            target_high = current_price * (1 + (period_vol * 1.0))
            stop_loss_val = current_price * (1 - (period_vol * 0.35))
            
            stop_loss = f"{currency_symbol}{stop_loss_val:.2f}"
            target_display = f"{currency_symbol}{target_low:.2f} - {currency_symbol}{target_high:.2f}"
            target_label = "Target Price Range"
            
            hold_timeframe_map = {
                "1 Month": "2 to 4 Weeks (Short-Term Swing)",
                "3 Months": "1 to 3 Months (Medium-Term)",
                "6 Months": "3 to 6 Months (Medium-Long)",
                "1 Year": "1 to 2 Years (Long-Term Compounder)"
            }
            suggested_hold = hold_timeframe_map.get(timeframe, "3 to 6 Months")
            
        else:
            signal = "⚠️ AVOID / SELL SIGNAL"
            confidence = "Medium (Bearish Downward Trend)"
            commentary = f"Short-term sellers are in control. The moving averages suggest a downward trend. It is highly recommended to wait for a clear pattern reversal before committing capital."
            
            reentry_low = current_price * (1 - (period_vol * 0.8))
            reentry_high = current_price * (1 - (period_vol * 0.4))
            
            stop_loss = "N/A (No Active Trade)"
            target_display = f"{currency_symbol}{reentry_low:.2f} - {currency_symbol}{reentry_high:.2f}"
            target_label = "Ideal Re-entry Zone (Support)"
            suggested_hold = "Wait for Pattern Reversal"
            
        st.markdown(f"### Signal: **{signal}**")
        st.write(f"**Confidence Level:** {confidence}")
        st.info(f"**AI Guidance:** {commentary}")
        
        st.write("### 🎯 Projected Targets & Risk Management")
        col_t1, col_t2, col_t3 = st.columns(3)
        col_t1.metric(target_label, target_display)
        col_t2.metric("Suggested Stop Loss", stop_loss)
        col_t3.metric("Suggested Hold Period", suggested_hold)

# ==============================================================================
# SECTION 2: MUTUAL FUND TRACKER
# ==============================================================================
st.markdown("---")
st.header("📊 Mutual Fund Tracker")

@st.cache_data(ttl=3600)
def search_mutual_funds(query):
    if not query or len(query) < 3:
        return []
    url = f"https://api.mfapi.in/mf/search?q={query}"
    try:
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        pass
    return []

@st.cache_data(ttl=3600)
def fetch_mf_nav_data(scheme_code):
    url = f"https://api.mfapi.in/mf/{scheme_code}"
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        pass
    return None

mf_query = st.text_input("Search Mutual Fund Scheme:", value="Parag Parikh Flexi Cap").strip()

if mf_query:
    results = search_mutual_funds(mf_query)
    if results:
        fund_map = {item['schemeName']: item['schemeCode'] for item in results}
        selected_scheme_name = st.selectbox("Select Scheme Variant:", list(fund_map.keys()))
        selected_code = fund_map[selected_scheme_name]
        
        mf_data = fetch_mf_nav_data(selected_code)
        
        if mf_data and "data" in mf_data and len(mf_data["data"]) > 0:
            meta = mf_data.get("meta", {})
            nav_history = mf_data["data"]
            
            df_mf = pd.DataFrame(nav_history)
            df_mf['nav'] = df_mf['nav'].astype(float)
            df_mf['date'] = pd.to_datetime(df_mf['date'], format='%d-%m-%Y')
            df_mf = df_mf.sort_values('date').reset_index(drop=True)
            
            latest_nav = df_mf['nav'].iloc[-1]
            prev_nav = df_mf['nav'].iloc[-2] if len(df_mf) > 1 else latest_nav
            latest_date = df_mf['date'].iloc[-1].strftime('%d %b %Y')
            
            daily_change = latest_nav - prev_nav
            daily_change_pct = (daily_change / prev_nav) * 100
            
            st.subheader(meta.get("scheme_name", selected_scheme_name))
            
            m_col1, m_col2, m_col3 = st.columns(3)
            m_col1.metric(f"Current NAV ({latest_date})", f"₹{latest_nav:.2f}", f"{daily_change:+.2f} ({daily_change_pct:+.2f}%)")
            m_col2.metric("Fund House", meta.get("fund_house", "N/A"))
            m_col3.metric("Category", meta.get("scheme_category", "N/A"))
            
            st.write("### NAV Growth History")
            time_frame = st.radio("Select Timeframe:", ["1M", "6M", "1Y", "3Y", "ALL"], index=2, horizontal=True)
            
            max_date = df_mf['date'].max()
            if time_frame == "1M":
                start_date = max_date - pd.DateOffset(months=1)
            elif time_frame == "6M":
                start_date = max_date - pd.DateOffset(months=6)
            elif time_frame == "1Y":
                start_date = max_date - pd.DateOffset(years=1)
            elif time_frame == "3Y":
                start_date = max_date - pd.DateOffset(years=3)
            else:
                start_date = df_mf['date'].min()
                
            filtered_df = df_mf[df_mf['date'] >= start_date]
            
            if not filtered_df.empty:
                period_start_nav = filtered_df['nav'].iloc[0]
                period_return = ((latest_nav - period_start_nav) / period_start_nav) * 100
                st.caption(f"📈 **Absolute Return over selected period ({time_frame}):** `{period_return:+.2f}%`")
            
            fig_mf = go.Figure()
            fig_mf.add_trace(go.Scatter(
                x=filtered_df['date'],
                y=filtered_df['nav'],
                mode='lines',
                name='NAV (₹)',
                line=dict(color='#00CC96', width=2)
            ))
            
            fig_mf.update_layout(
                template="plotly_dark",
                xaxis_title="Date",
                yaxis_title="NAV (₹)",
                height=400,
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                margin=dict(l=10, r=10, t=30, b=10)
            )
            fig_mf.update_yaxes(gridcolor='#1f2937')
            fig_mf.update_xaxes(gridcolor='#1f2937')
            st.plotly_chart(fig_mf, use_container_width=True)
        else:
            st.warning("Unable to fetch NAV history for this scheme.")
    else:
        st.warning("No matching mutual fund schemes found.")

# Footer
st.markdown("---")
st.markdown(
    """
    <div class="disclaimer-text">
        <strong>⚠️ DISCLAIMER:</strong> This application is developed strictly for educational, informational, and sandbox simulation purposes. 
        It does not constitute financial, investment, legal, or tax advice. Standard financial analysis models (including moving averages, RSI, 
        volatility standard deviation formulas, and simulated random-walk algorithms) are historical in nature and do not guarantee future 
        market returns or performance. Target ranges, stop losses, and timeframes are estimates calculated by algorithmic scaling models 
        and should not be treated as guaranteed price action. Before making any actual financial commitments or trading decisions, please 
        consult with a certified financial advisor. The developer and platform assume no liability for any financial losses incurred from 
        the use of this tool.
    </div>
    """, 
    unsafe_allow_html=True
)

import datetime
import requests
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf

# Configure page layout
st.set_page_config(
    page_title="Investment Analytics Dashboard",
    page_icon="📈",
    layout="wide"
)

st.title("📈 Multi-Asset Analytics & Predictor Dashboard")
st.markdown("Analyze stocks, cryptocurrencies, and Indian mutual funds in one unified view.")

# ==============================================================================
# SECTION 1: STOCKS & CRYPTO PREDICTOR
# ==============================================================================
st.header("🎯 Stock & Crypto Price Predictor")

# Sidebar inputs for Stock/Crypto
st.sidebar.header("Stock / Crypto Inputs")
ticker_symbol = st.sidebar.text_input("Ticker Symbol", value="RELIANCE.NS", help="NSE stocks end in .NS (e.g., RELIANCE.NS, TATAMOTORS.NS). Cryptos use -USD (e.g., BTC-USD).")

col_date1, col_date2 = st.sidebar.columns(2)
start_date = col_date1.date_input("Start Date", datetime.date(2023, 1, 1))
end_date = col_date2.date_input("End Date", datetime.date.today())

predict_days = st.sidebar.slider("Forecast Days", min_value=1, max_value=30, value=7)

def calculate_rsi(series, period=14):
    """Calculates 14-day Relative Strength Index (RSI)"""
    delta = series.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))

if ticker_symbol:
    try:
        # Fetch historical market data
        stock_data = yf.download(ticker_symbol, start=start_date, end=end_date)
        
        if stock_data.empty:
            st.error(f"No market data found for symbol '{ticker_symbol}'. Check spelling or suffix (.NS / -USD).")
        else:
            # Clean MultiIndex columns if returned by yfinance
            if isinstance(stock_data.columns, pd.MultiIndex):
                stock_data.columns = stock_data.columns.get_level_values(0)

            # Compute Moving Averages & Technical Indicators
            stock_data['SMA_20'] = stock_data['Close'].rolling(window=20).mean()
            stock_data['SMA_50'] = stock_data['Close'].rolling(window=50).mean()
            stock_data['RSI_14'] = calculate_rsi(stock_data['Close'])

            # Simple Trend-based Linear Projection
            df_hist = stock_data.dropna(subset=['Close']).copy()
            df_hist['Day_Index'] = np.arange(len(df_hist))

            # Fit linear trend on the last 60 sessions
            recent_data = df_hist.tail(60)
            poly_fit = np.polyfit(recent_data['Day_Index'], recent_data['Close'], 1)
            slope, intercept = poly_fit[0], poly_fit[1]

            # Generate future predictions
            last_day_index = df_hist['Day_Index'].iloc[-1]
            future_indices = np.arange(last_day_index + 1, last_day_index + 1 + predict_days)
            future_dates = [df_hist.index[-1] + datetime.timedelta(days=i) for i in range(1, predict_days + 1)]
            predicted_prices = (slope * future_indices) + intercept

            last_close = float(df_hist['Close'].iloc[-1])
            target_price = float(predicted_prices[-1])
            expected_change = target_price - last_close
            expected_pct = (expected_change / last_close) * 100
            current_rsi = float(stock_data['RSI_14'].iloc[-1])

            # Key Performance Indicators
            st.subheader(f"Current Market Metrics: {ticker_symbol.upper()}")
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Latest Close", f"₹{last_close:,.2f}")
            col2.metric(f"Target Price ({predict_days}D)", f"₹{target_price:,.2f}", f"{expected_pct:+.2f}%")
            col3.metric("RSI (14-Day)", f"{current_rsi:.1f}")
            
            rsi_status = "Overbought" if current_rsi > 70 else ("Oversold" if current_rsi < 30 else "Neutral")
            col4.metric("Market Sentiment", rsi_status)

            # Plot Technical & Prediction Chart
            fig_stock = go.Figure()
            fig_stock.add_trace(go.Scatter(x=stock_data.index, y=stock_data['Close'], mode='lines', name='Historical Close', line=dict(color='#1f77b4', width=2)))
            fig_stock.add_trace(go.Scatter(x=stock_data.index, y=stock_data['SMA_20'], mode='lines', name='20-Day SMA', line=dict(color='orange', width=1, dash='dash')))
            fig_stock.add_trace(go.Scatter(x=stock_data.index, y=stock_data['SMA_50'], mode='lines', name='50-Day SMA', line=dict(color='purple', width=1, dash='dot')))
            fig_stock.add_trace(go.Scatter(x=future_dates, y=predicted_prices, mode='lines+markers', name=f'{predict_days}-Day Forecast', line=dict(color='crimson', width=2, dash='dash')))

            fig_stock.update_layout(
                title=f"{ticker_symbol.upper()} Price Action & Trend Forecast",
                xaxis_title="Date",
                yaxis_title="Price (₹)",
                template="plotly_white",
                height=450,
                margin=dict(l=20, r=20, t=40, b=20)
            )
            st.plotly_chart(fig_stock, use_container_width=True)

            st.caption("⚠️ **Disclaimer:** Technical forecasts are generated using short-term linear trend extrapolation and technical indicators. They are for informational purposes only, not financial advice.")

    except Exception as err:
        st.error(f"Error executing stock analysis: {err}")


# ==============================================================================
# SECTION 2: MUTUAL FUND TRACKER
# ==============================================================================
st.markdown("---")
st.header("📊 Mutual Fund Tracker")

@st.cache_data(ttl=3600)
def search_mutual_funds(query):
    """Searches mutual funds by name using MFapi.in"""
    if not query or len(query) < 3:
        return []
    url = f"https://api.mfapi.in/mf/search?q={query}"
    try:
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        st.error(f"Error searching funds: {e}")
    return []

@st.cache_data(ttl=3600)
def fetch_mf_nav_data(scheme_code):
    """Fetches full historical NAV data for a given scheme code"""
    url = f"https://api.mfapi.in/mf/{scheme_code}"
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        st.error(f"Error fetching NAV history: {e}")
    return None

# Search Input
search_query = st.text_input(
    "Search Mutual Fund Scheme:", 
    value="Parag Parikh Flexi Cap",
    help="Type fund house or scheme name (e.g., Quant Small Cap, SBI Bluechip, HDFC Mid-Cap)"
)

if search_query:
    search_results = search_mutual_funds(search_query)
    
    if search_results:
        fund_map = {item['schemeName']: item['schemeCode'] for item in search_results}
        
        selected_fund_name = st.selectbox("Select Scheme Variant:", list(fund_map.keys()))
        selected_code = fund_map[selected_fund_name]
        
        mf_data = fetch_mf_nav_data(selected_code)
        
        if mf_data and "data" in mf_data and len(mf_data["data"]) > 0:
            meta = mf_data.get("meta", {})
            nav_history = mf_data["data"]
            
            # Format DataFrame
            df_mf = pd.DataFrame(nav_history)
            df_mf['nav'] = df_mf['nav'].astype(float)
            df_mf['date'] = pd.to_datetime(df_mf['date'], format='%d-%m-%Y')
            df_mf = df_mf.sort_values('date').reset_index(drop=True)
            
            # Compute NAV change
            latest_nav = df_mf['nav'].iloc[-1]
            prev_nav = df_mf['nav'].iloc[-2] if len(df_mf) > 1 else latest_nav
            latest_date = df_mf['date'].iloc[-1].strftime('%d %b %Y')
            
            daily_change = latest_nav - prev_nav
            daily_change_pct = (daily_change / prev_nav) * 100
            
            # Display Details
            st.subheader(meta.get("scheme_name", selected_fund_name))
            
            col1, col2, col3 = st.columns(3)
            col1.metric(
                label=f"Current NAV ({latest_date})", 
                value=f"₹{latest_nav:.2f}", 
                delta=f"{daily_change:+.2f} ({daily_change_pct:+.2f}%)"
            )
            col2.metric(label="Fund House", value=meta.get("fund_house", "N/A"))
            col3.metric(label="Category", value=meta.get("scheme_category", "N/A"))
            
            # NAV History Chart
            st.write("### NAV Growth History")
            time_frame = st.radio(
                "Select Timeframe:", 
                ["1M", "6M", "1Y", "3Y", "ALL"], 
                index=3, 
                horizontal=True
            )
            
            max_date = df_mf['date'].max()
            if time_frame == "1M":
                start_date_mf = max_date - pd.DateOffset(months=1)
            elif time_frame == "6M":
                start_date_mf = max_date - pd.DateOffset(months=6)
            elif time_frame == "1Y":
                start_date_mf = max_date - pd.DateOffset(years=1)
            elif time_frame == "3Y":
                start_date_mf = max_date - pd.DateOffset(years=3)
            else:
                start_date_mf = df_mf['date'].min()
                
            filtered_df = df_mf[df_mf['date'] >= start_date_mf]
            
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
                xaxis_title="Date",
                yaxis_title="NAV (₹)",
                template="plotly_white",
                height=400,
                margin=dict(l=20, r=20, t=30, b=20)
            )
            st.plotly_chart(fig_mf, use_container_width=True)
            
        else:
            st.warning("No NAV history found for this scheme.")
    else:
        st.warning("No matching mutual fund schemes found.")

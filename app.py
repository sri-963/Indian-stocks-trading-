import streamlit as st
import yfinance as yf
import pandas as pd

# Page setup for mobile look
st.set_page_config(page_title="AI Trade Predictor", page_icon="📈", layout="centered")

# Initialize app navigation state
if 'page' not in st.session_state:
    st.session_state.page = 1
if 'asset_class' not in st.session_state:
    st.session_state.asset_class = None

# Custom styling to give it a sleek mobile feel
st.markdown("""
<style>
    div.stButton > button {
        width: 100%;
        background-color: #1E88E5;
        color: white;
        border-radius: 8px;
        padding: 12px;
        font-weight: bold;
    }
    .disclaimer-text {
        font-size: 11px;
        color: #757575;
        text-align: justify;
        line-height: 1.4;
        margin-top: 40px;
        border-top: 1px solid #E0E0E0;
        padding-top: 12px;
    }
</style>
""", unsafe_allow_html=True)

# SCREEN 1: The Welcome Page
if st.session_state.page == 1:
    st.title("AI Trend Predictor")
    st.write("Would you like to know how you can predict if a particular stock is going to go up or down based on pure technical charts then click here.")
    st.write("")
    if st.button("Click Here"):
        st.session_state.page = 2
        st.rerun()

# SCREEN 2: Market Choice Gateway
elif st.session_state.page == 2:
    st.subheader("What are we analyzing today?")
    st.write("Select your target financial market below:")
    st.write("")
    if st.button("📈 Indian Stocks (NSE/BSE)"):
        st.session_state.asset_class = "Stocks"
        st.session_state.page = 3
        st.rerun()
    if st.button("₿ Cryptocurrencies (INR)"):
        st.session_state.asset_class = "Crypto"
        st.session_state.page = 3
        st.rerun()

# SCREEN 3: Universal Search Bar
elif st.session_state.page == 3:
    st.title(f"{st.session_state.asset_class} Search Engine")
    
    if st.session_state.asset_class == "Stocks":
        st.write("Type any Indian Stock short code (e.g., TATAMOTORS, RELIANCE, INFOSYS).")
        ticker_input = st.text_input("Enter Stock Code", value="TATAMOTORS").upper().strip()
        full_ticker = f"{ticker_input}.NS" # Automatically appends the NSE marker
    else:
        st.write("Type any Cryptocurrency symbol (e.g., BTC, ETH, SOL).")
        crypto_input = st.text_input("Enter Crypto Symbol", value="BTC").upper().strip()
        full_ticker = f"{crypto_input}-INR" # Automatically matches to Indian Rupees

    st.write("")
    if st.button("Analyze Charts Now 🔍"):
        st.session_state.full_ticker = full_ticker
        st.session_state.page = 4
        st.rerun()
        
    if st.button("⬅️ Go Back"):
        st.session_state.page = 2
        st.rerun()

# SCREEN 4: AI Analysis Dashboard & Disclaimer
elif st.session_state.page == 4:
    ticker = st.session_state.full_ticker
    st.title(f"AI Technical Report")
    st.subheader(f"Asset: {ticker.replace('.NS', '').replace('-INR', '')}")
    
    with st.spinner("Downloading live chart candles and running algorithm..."):
        try:
            # Pull past 30 days of daily candlestick prices from Yahoo for free
            data = yf.download(ticker, period="30d", interval="1d")
            
            if data.empty:
                st.error("No trading data found. Please check the spelling of your ticker symbol and try again!")
            else:
                last_row = data.iloc[-1]
                prev_row = data.iloc[-2]
                
                close_p = float(last_row['Close'])
                open_p = float(last_row['Open'])
                high_p = float(last_row['High'])
                low_p = float(last_row['Low'])
                
                # Algorithmic pattern processing
                body = abs(close_p - open_p)
                lower_wick = min(open_p, close_p) - low_p
                upper_wick = high_p - max(open_p, close_p)
                
                # Output standard metrics
                st.metric(label="Current Live Price", value=f"₹ {close_p:,.2f}")
                
                # Check metrics to output Signal, Pattern and Time Frame
                if close_p > prev_row['Close'] and lower_wick > (2 * body):
                    signal, color, timeframe = "BUY", "green", "Short-Term (2-5 Days)"
                    pattern = "Bullish Hammer Candlestick detected. Strong floor support found."
                elif close_p > prev_row['Close']:
                    signal, color, timeframe = "BUY", "green", "Mid-Term (1-2 Weeks)"
                    pattern = "Ascending green candle continuation pattern."
                elif close_p < prev_row['Close'] and upper_wick > (2 * body):
                    signal, color, timeframe = "SELL", "red", "Intraday / Next Day"
                    pattern = "Bearish Shooting Star detected. Ceiling resistance hit."
                else:
                    signal, color, timeframe = "HOLD", "orange", "Neutral (No Timeframe)"
                    pattern = "Sideways consolidation market. Candlestick patterns are neutral."
                
                # Display Results
                st.markdown(f"### Signal: <span style='color:{color}; font-size:30px; font-weight:bold;'>{signal}</span>", unsafe_allow_html=True)
                st.write(f"**Pattern Found:** {pattern}")
                st.write(f"**Target Time Frame:** {timeframe}")
                
                # Render basic chart
                st.write("---")
                st.write("### Recent 30-Day Close Price Chart")
                st.line_chart(data['Close'])
                
        except Exception as e:
            st.error("Connection timed out. Please try refreshing.")
            
    if st.button("🔄 Analyze Another Asset"):
        st.session_state.page = 3
        st.rerun()
        
    # Your custom required disclaimer placed securely at the bottom
    st.markdown("""
    <div class='disclaimer-text'>
        <strong>Disclaimer:</strong> This recommendation is purely based on automated technical chart analysis. 
        User discretion is advised before taking the final decision. Please keep in mind that asset prices 
        are heavily influenced by other external variables, such as company financial records, corporate actions, 
        breaking news, and broader macroeconomic factors.
    </div>
    """, unsafe_allow_html=True)

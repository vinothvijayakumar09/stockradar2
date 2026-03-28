"""
Streamlit Web UI for Indian Stock Agent
Run with: streamlit run app.py
"""
import streamlit as st
from datetime import datetime
import sys
from html import escape as _he
from io import StringIO
import contextlib

from agent_core import IndianStockAgent
from tools import (
    fetch_news_articles,
    fetch_youtube_videos,
    get_stock_price,
    get_stock_name,
    get_stock_fundamentals,
    get_youtube_transcript,
    extract_stock_mentions_from_transcript,
)
from config import Config
from logger import log

# Configure page
st.set_page_config(
    page_title="Indian Stock Agent",
    page_icon="📈",
    layout="wide",
)

st.title("Indian Stock Alert Agent")
st.markdown("**AI-powered stock analysis from news and YouTube videos**")

# Quick start guide
with st.expander("ℹ️ How to Use", expanded=False):
    st.markdown("""
    **Quick Start:**
    1. Money Pechu YouTube channel is pre-loaded by default (change to any channel you want)
    2. (Optional) Set your ntfy.sh topic in the sidebar → Get push notifications on your phone
    3. Click "**Run Analysis**" → Get AI-powered stock recommendations
    
    **Features:**
    - Analyzes 10+ Indian financial news sources in real-time
    - Extracts stock mentions from YouTube videos (supports Tamil, Telugu, Malayalam, Kannada)
    - AI-powered impact analysis with confidence scoring
    - Live NSE prices and fundamental data (P/E, ROE, D/E ratios)
    - Top 5 ranked stock picks based on confidence and potential
    
    **Note:** Not financial advice. Always DYOR (Do Your Own Research).
    """)

st.markdown("---")

# Sidebar configuration
with st.sidebar:
    st.header("Configuration")
    
    # YouTube Channel URL
    st.markdown("**YouTube Channel** (optional)")
    st.caption("Enter any Indian stock market YouTube channel to analyze")
    
    # Default value: always show Money Pechu (default channel, overridable via env)
    default_yt_value = f"https://www.youtube.com/channel/{Config.YOUTUBE_CHANNEL_ID}"
    
    youtube_url = st.text_input(
        "Channel URL or Handle",
        value=default_yt_value,
        placeholder="e.g., https://www.youtube.com/@MoneyPechu or @MoneyPechu",
        help="Enter YouTube channel URL, handle (@channel), or channel ID. Leave empty to skip YouTube analysis.",
        label_visibility="collapsed"
    )
    
    # Extract channel ID from URL
    channel_id = None
    if youtube_url.strip():
        from tools import extract_youtube_channel_id
        
        with st.spinner("Extracting channel ID..."):
            channel_id = extract_youtube_channel_id(youtube_url.strip())
        
        if channel_id:
            st.success(f"✓ Channel ready: {channel_id[:20]}...")
            # Show RSS feed URL for reference
            with st.expander("Advanced: RSS Feed URL"):
                st.code(f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}", language="text")
        else:
            # Scraping failed (YouTube bot-protection) — fall back to config default
            channel_id = Config.YOUTUBE_CHANNEL_ID
            if channel_id:
                st.warning(f"⚠️ Could not scrape channel ID from URL. Using default channel ({channel_id[:20]}...)")
            else:
                st.error("Could not extract channel ID. Please enter a direct channel ID (starts with UC).")
    else:
        st.info("No YouTube channel set. Analysis will run on news only.")
    
    st.markdown("---")
    
    st.subheader("Notifications") 
    st.caption("Get alerts on your phone (optional)")
    ntfy_topic = st.text_input(
        "ntfy.sh Topic",
        value=Config.NTFY_TOPIC if Config.NTFY_TOPIC else "",
        placeholder="my-stock-alerts",
        help="Your ntfy.sh topic for push notifications. Install ntfy app and create a topic. Leave empty to disable notifications."
    )
    
    st.markdown("---")
    
    st.subheader("LLM Settings")
    llm_mode = st.selectbox(
        "LLM Provider",
        ["mistral", "ollama"],
        index=0 if Config.LLM_MODE == "mistral" else 1
    )
    
    st.info(f"Current: **{Config.MISTRAL_MODEL}**" if llm_mode == "mistral" else f"Current: **{Config.OLLAMA_MODEL}**")

# Main content
col1, col2 = st.columns([2, 1])

with col1:
    st.header("Actions")
    
    # Run Analysis Button
    if st.button("Run Analysis", type="primary", use_container_width=True):
        st.markdown("---")
        st.subheader("📊 Analysis Results")
        
        # Create progress indicators
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        # Create output area
        output_container = st.container()
        
        with output_container:
            # Step 1: Fetch News
            status_text.text("Fetching news articles...")
            progress_bar.progress(20)
            
            news_articles = fetch_news_articles()
            st.success(f"Fetched {len(news_articles)} news articles")
            
            # Step 2: Fetch YouTube
            status_text.text("Fetching YouTube videos...")
            progress_bar.progress(40)
            
            # Use user-selected channel ID or default
            youtube_videos = fetch_youtube_videos(channel_id=channel_id)
            if youtube_videos is None:
                st.warning("⚠️ Could not reach YouTube from this server (IP blocked). YouTube analysis skipped — news analysis will still run.")
                youtube_videos = []
            elif youtube_videos:
                st.success(f"Fetched {len(youtube_videos)} YouTube videos")
            else:
                st.info("No recent YouTube videos found (last 24 hours)")
            
            # Step 3: Analyze with AI
            status_text.text("Analyzing with AI...")
            progress_bar.progress(60)
            
            # Apply sidebar ntfy topic — overrides env var so notifications work
            # both locally (.env) and on Hugging Face (Secrets)
            if ntfy_topic and ntfy_topic.strip():
                Config.NTFY_TOPIC = ntfy_topic.strip()
            
            # Initialize agent
            agent = IndianStockAgent()
            
            # Process news
            news_results = []
            if news_articles:
                st.markdown("### News Analysis")
                with st.spinner("Analyzing news articles..."):
                    news_results = agent.process_news_aggregated(news_articles)
                st.success("News analysis complete")
            
            progress_bar.progress(80)
            
            # Process YouTube
            youtube_results = None
            if youtube_videos:
                st.markdown("### YouTube Analysis")
                with st.spinner("Analyzing YouTube videos..."):
                    youtube_results = agent.process_youtube_videos(youtube_videos)
                st.success("YouTube analysis complete")
            
            progress_bar.progress(100)
            status_text.text("Analysis Complete!")
            
            st.balloons()
            st.markdown("---")
            
            # Display News Results
            if news_results:
                st.markdown("### 📰 Top Stock Picks from News")
                st.markdown(f"**{len(news_results)} recommendations ranked by confidence and potential**")
                st.markdown("")
                
                for i, item in enumerate(news_results, 1):
                    ticker = item["ticker"]
                    data = item["data"]
                    analysis = data["analysis"]
                    price = data["price"]
                    fundamentals = data.get("fundamentals")
                    company = get_stock_name(ticker)
                    symbol = ticker if ticker in ["GOLD", "SILVER"] else ticker.replace(".NS", "")
                    
                    direction = analysis.get("direction", "UP")
                    move_pct = analysis.get("expected_move_percent", 0)
                    reason = analysis.get("reason", "")
                    confidence = analysis.get("confidence", "Medium")
                    timeframe = analysis.get("timeframe", "48hrs")
                    
                    # Color based on direction
                    border_color = "#10b981" if direction == "UP" else "#6366f1"
                    bg_color = "#f0fdf4" if direction == "UP" else "#eef2ff"
                    icon = "↑" if direction == "UP" else "↓"
                    
                    # Calculate target
                    if price:
                        if direction == "UP":
                            target = round(price * (1 + move_pct / 100), 2)
                            price_info = f"₹{price:,.2f} → ₹{target:,.2f}"
                            move_text = f"+{move_pct}%"
                        else:
                            target = round(price * (1 - move_pct / 100), 2)
                            price_info = f"₹{price:,.2f} → ₹{target:,.2f}"
                            move_text = f"−{move_pct}%"
                    else:
                        price_info = "Price unavailable"
                        move_text = f"{'+' if direction == 'UP' else '−'}{move_pct}%"
                    
                    # Confidence badge
                    conf_colors = {
                        "High": "#10b981",
                        "Medium": "#f59e0b",
                        "Low": "#ef4444"
                    }
                    conf_color = conf_colors.get(confidence, "#9ca3af")
                    
                    # Build fundamentals display
                    fund_html = ""
                    if fundamentals and ticker not in ["GOLD", "SILVER"]:
                        fund_items = []
                        if fundamentals.get("pe_ratio"):
                            fund_items.append(f"P/E: {fundamentals['pe_ratio']:.1f}")
                        if fundamentals.get("roe"):
                            fund_items.append(f"ROE: {fundamentals['roe']:.1f}%")
                        if fundamentals.get("debt_to_equity") is not None:
                            fund_items.append(f"D/E: {fundamentals['debt_to_equity']:.2f}")
                        if fund_items:
                            fund_html = f"<div style='font-size: 0.85em; color: #6b7280; margin-top: 8px;'>{' | '.join(fund_items)}</div>"
                    
                    # Create card — built as a single concatenated string to avoid blank lines
                    # (Streamlit's markdown parser ends raw-HTML-block mode at the first blank line,
                    #  causing inner <div> tags to render as literal text instead of HTML)
                    safe_reason = _he(str(reason))
                    safe_tf = _he(str(timeframe))
                    safe_company = _he(str(company))
                    card_html = (
                        f'<div style="border-left:4px solid {border_color};background:{bg_color};'
                        f'padding:16px;border-radius:8px;margin-bottom:12px;box-shadow:0 1px 3px rgba(0,0,0,0.1);">'
                        f'<div style="display:flex;justify-content:space-between;align-items:start;margin-bottom:8px;">'
                        f'<div><span style="font-size:1.3em;font-weight:600;">{icon} {symbol}</span>'
                        f'<span style="color:#6b7280;margin-left:8px;font-size:0.9em;">{safe_company}</span></div>'
                        f'<div style="background:{conf_color};color:white;padding:4px 12px;border-radius:12px;'
                        f'font-size:0.85em;font-weight:600;">{confidence}</div></div>'
                        f'<div style="font-size:1.1em;font-weight:600;color:#111827;margin-bottom:4px;">'
                        f'{price_info} <span style="color:{border_color};font-weight:700;">{move_text}</span></div>'
                        f'{fund_html}'
                        f'<div style="margin-top:12px;color:#374151;line-height:1.5;">{safe_reason}</div>'
                        f'<div style="margin-top:8px;font-size:0.85em;color:#9ca3af;">Timeframe: {safe_tf}</div>'
                        f'</div>'
                    )
                    st.markdown(card_html, unsafe_allow_html=True)
            else:
                st.info("No news-based stock recommendations found. Try again later or check your Mistral API key.")
            
            # Display YouTube Results
            if youtube_results and (youtube_results.get("mentioned") or youtube_results.get("recommended")):
                st.markdown("### 📺 YouTube Video Analysis")
                
                if youtube_results.get("video_title"):
                    clean_yt_title = youtube_results['video_title'].replace('📺 ', '').strip()
                    st.markdown(f"▶️ **{clean_yt_title[:120]}**")
                    if youtube_results.get("video_url"):
                        st.markdown(f"[Watch on YouTube]({youtube_results['video_url']})")                    
                    st.markdown("")
                
                # Mentioned stocks
                if youtube_results.get("mentioned"):
                    st.markdown("#### Stocks Mentioned in Video")
                    cols = st.columns(min(len(youtube_results["mentioned"]), 3))
                    
                    for idx, item in enumerate(youtube_results["mentioned"]):
                        ticker = item["ticker"]
                        price = item["price"]
                        company = item["company"]
                        symbol = ticker if ticker in ["GOLD", "SILVER"] else ticker.replace(".NS", "")
                        
                        with cols[idx % 3]:
                            st.markdown(f"""
                            <div style="
                                background: #f9fafb;
                                border: 1px solid #e5e7eb;
                                padding: 12px;
                                border-radius: 8px;
                                text-align: center;
                                margin-bottom: 8px;
                            ">
                                <div style="font-weight: 600; font-size: 1.1em; color: #111827;">{symbol}</div>
                                <div style="font-size: 0.85em; color: #6b7280; margin: 4px 0;">{company}</div>
                                <div style="font-size: 1em; color: #10b981; font-weight: 600;">{"₹{:,.2f}".format(price) if price else "N/A"}</div>
                            </div>
                            """, unsafe_allow_html=True)
                
                # Recommended stocks
                if youtube_results.get("recommended"):
                    st.markdown("#### AI Recommendations")
                    
                    for item in youtube_results["recommended"]:
                        ticker = item["ticker"]
                        data = item["data"]
                        analysis = data["analysis"]
                        price = data["price"]
                        fundamentals = data.get("fundamentals")
                        company = get_stock_name(ticker)
                        symbol = ticker if ticker in ["GOLD", "SILVER"] else ticker.replace(".NS", "")
                        
                        direction = analysis.get("direction", "UP")
                        move_pct = analysis.get("expected_move_percent", 0)
                        reason = analysis.get("reason", "")
                        confidence = analysis.get("confidence", "Medium")
                        
                        border_color = "#10b981" if direction == "UP" else "#6366f1"
                        bg_color = "#f0fdf4" if direction == "UP" else "#eef2ff"
                        icon = "↑" if direction == "UP" else "↓"
                        
                        if price:
                            if direction == "UP":
                                target = round(price * (1 + move_pct / 100), 2)
                                price_info = f"₹{price:,.2f} → ₹{target:,.2f}"
                                move_text = f"+{move_pct}%"
                            else:
                                target = round(price * (1 - move_pct / 100), 2)
                                price_info = f"₹{price:,.2f} → ₹{target:,.2f}"
                                move_text = f"−{move_pct}%"
                        else:
                            price_info = "Price unavailable"
                            move_text = f"{'+' if direction == 'UP' else '−'}{move_pct}%"
                        
                        conf_colors = {"High": "#10b981", "Medium": "#f59e0b", "Low": "#ef4444"}
                        conf_color = conf_colors.get(confidence, "#9ca3af")
                        
                        st.markdown(f"""
                        <div style="
                            border-left: 4px solid {border_color};
                            background: {bg_color};
                            padding: 16px;
                            border-radius: 8px;
                            margin-bottom: 12px;
                            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
                        ">
                            <div style="display: flex; justify-content: space-between; align-items: start; margin-bottom: 8px;">
                                <div>
                                    <span style="font-size: 1.3em; font-weight: 600;">{icon} {symbol}</span>
                                    <span style="color: #6b7280; margin-left: 8px; font-size: 0.9em;">{company}</span>
                                </div>
                                <div style="
                                    background: {conf_color};
                                    color: white;
                                    padding: 4px 12px;
                                    border-radius: 12px;
                                    font-size: 0.85em;
                                    font-weight: 600;
                                ">{confidence}</div>
                            </div>
                            <div style="font-size: 1.1em; font-weight: 600; color: #111827; margin-bottom: 8px;">
                                {price_info} <span style="color: {border_color}; font-weight: 700;">{move_text}</span>
                            </div>
                            <div style="margin-top: 12px; color: #374151; line-height: 1.5;">
                                {reason}
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
            elif youtube_videos and not youtube_results:
                st.info("YouTube videos found but no stock recommendations extracted. The transcript may be unavailable.")
            elif not youtube_videos:
                st.info("No YouTube videos in the last 24 hours for this channel.")
            
            st.markdown("---")
            
            # Show notification status
            if Config.NTFY_TOPIC or ntfy_topic:
                st.success("✓ Results displayed above. Push notification also sent to your phone.")
            else:
                st.success("✓ Analysis complete! Results displayed above.")
                st.warning("📵 No ntfy topic set — notifications disabled. Enter your ntfy.sh topic in the sidebar to get phone alerts.")

with col2:
    st.header("Quick Stats")
    
    # Show current config
    st.metric("LLM Provider", Config.LLM_MODE.upper())
    st.metric("Notification Topic", ntfy_topic if ntfy_topic else "Not Set")
    
    st.markdown("---")
    
    st.subheader("Test Tools")
    
    # Test stock lookup
    test_ticker = st.text_input("Test Stock Price", value="HAL.NS", placeholder="Enter ticker (e.g., HAL.NS)")
    
    if st.button("Get Price", use_container_width=True):
        if test_ticker:
            with st.spinner("Fetching..."):
                price = get_stock_price(test_ticker)
                company = get_stock_name(test_ticker)
                fundamentals = get_stock_fundamentals(test_ticker)
                
                if price:
                    st.success(f"**{company}**")
                    st.metric("Current Price", f"₹{price:,.2f}")
                    
                    if fundamentals:
                        st.markdown("**Fundamentals:**")
                        cols = st.columns(2)
                        with cols[0]:
                            if fundamentals.get("pe_ratio"):
                                st.metric("P/E Ratio", f"{fundamentals['pe_ratio']:.1f}")
                            if fundamentals.get("roe"):
                                st.metric("ROE", f"{fundamentals['roe']:.1f}%")
                        with cols[1]:
                            if fundamentals.get("debt_to_equity") is not None:
                                st.metric("D/E", f"{fundamentals['debt_to_equity']:.2f}")
                            if fundamentals.get("market_cap"):
                                st.metric("Market Cap", fundamentals['market_cap'])
                else:
                    st.error("Could not fetch price")

# Footer
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: gray; padding: 20px;'>
        <p>Indian Stock Alert Agent v2.0-ADK</p>
        <p>Not financial advice. DYOR (Do Your Own Research)</p>
    </div>
    """,
    unsafe_allow_html=True
)

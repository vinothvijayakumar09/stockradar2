"""
ADK Agent Core - Indian Stock Alert Agent using Google ADK Framework
Orchestrates tools, LLM analysis, and notifications
"""
from __future__ import annotations

import hashlib
from typing import Dict, List, Any, Optional, Set
from datetime import datetime

from config import Config
from logger import log
from llm import analyze_news_with_llm
from tools import (
    fetch_news_articles,
    fetch_youtube_videos,
    get_stock_price,
    get_stock_name,
    get_stock_fundamentals,
    send_notification,
    get_youtube_transcript,
    extract_stock_mentions_from_transcript,
)


class IndianStockAgent:
    """
    AI-powered stock market alert agent for Indian markets.
    
    This agent monitors news feeds and YouTube channels, uses AI to analyze
    market impact, fetches real-time NSE prices, and sends intelligent stock
    recommendations to your phone.
    
    Architecture:
        - Google ADK Framework for agent orchestration
        - Mistral AI for news/video analysis
        - NSE API for live stock prices
        - Screener.in for fundamental data
        - ntfy.sh for push notifications
    
    Features:
        - Monitors 10+ RSS news feeds
        - Auto-translates Tamil/Telugu/Malayalam/Kannada YouTube videos
        - Extracts stock mentions from video transcripts
        - AI-powered impact analysis with confidence scoring
        - Fundamental analysis (P/E, ROE, D/E ratios)
        - Aggregated notifications with ranked recommendations
    
    Attributes:
        seen_headlines (Set[str]): Deduplication cache for processed articles
        name (str): Agent identifier
        version (str): Agent version number
    
    Example:
        >>> agent = IndianStockAgent()
        >>> agent.run_cycle()  # Runs one complete analysis cycle
    """
    
    def __init__(self):
        """Initialize agent with deduplication tracking and metadata."""
        self.seen_headlines: Set[str] = set()
        self.name = "Indian Stock Alert Agent"
        self.version = "2.0-ADK"
        
    def get_headline_id(self, headline: str) -> str:
        """
        Generate unique identifier for headline deduplication.
        
        Args:
            headline (str): News article or video title
        
        Returns:
            str: MD5 hash of headline (32 hex characters)
        """
        return hashlib.md5(headline.encode()).hexdigest()
    
    def format_alert(
        self, 
        ticker: str, 
        headline: str, 
        analysis: dict, 
        current_price: Optional[float],
        article_type: str = "news",
        sources_list: Optional[List[str]] = None
    ) -> tuple[str, str]:
        """
        Format stock alert notification.
        
        Args:
            ticker: Stock ticker (e.g., "HAL.NS")
            headline: News headline
            analysis: LLM analysis result
            current_price: Current stock price
            article_type: "news" or "youtube"
            sources_list: List of news sources
        
        Returns:
            Tuple of (title, body) for notification
        """
        direction = analysis.get("direction", "UP")
        move_pct = analysis.get("expected_move_percent", 0)
        reason = analysis.get("reason", "")
        confidence = analysis.get("confidence", "Medium")
        timeframe = analysis.get("timeframe", "48hrs")
        
        company = get_stock_name(ticker)
        symbol = ticker.replace(".NS", "") if ticker not in ["GOLD", "SILVER"] else ticker
        conf_icon = {"High": "🟢", "Medium": "🟡", "Low": "🔴"}.get(confidence, "🟡")
        
        # Different intro based on source
        if article_type == "youtube":
            expert_intro = "📺 YouTube Expert Recommends"
            why_prefix = f"Expert says: {reason}"
        else:
            expert_intro = "📰 Market News Alert"
            why_prefix = reason
            if sources_list and len(sources_list) > 1:
                expert_intro = f"📰 {len(sources_list)} News Sources"
        
        # Check if commodity
        is_commodity = ticker in ["GOLD", "SILVER"]
        
        if direction == "UP":
            arrow = "📈"
            if current_price is not None:
                expected = round(current_price * (1 + move_pct / 100), 2)
                price_text = f"💰 Now:    ₹{current_price:,.2f}\n🎯 Target: ₹{expected:,.2f} ({direction} {move_pct}%)"
            else:
                if is_commodity:
                    price_text = f"🪙 Commodity | 🎯 Expected move: +{move_pct}%"
                else:
                    price_text = f"💰 Price unavailable | 🎯 Expected +{move_pct}%"
            
            title = f"{arrow} {symbol} | {direction} {move_pct}% | {confidence} confidence"
            
            # Build sources text
            if sources_list and len(sources_list) > 1:
                sources_text = "\n\n📰 Multiple Sources Report:\n" + "\n".join([f"   • {s}" for s in sources_list[:5]])
            else:
                sources_text = f"\n\n📰 {headline}"
            
            body = (
                f"{expert_intro}\n"
                f"🏢 {company}\n"
                f"{price_text}\n"
                f"⏱ When:   {timeframe}\n"
                f"🧠 Why:    {why_prefix}"
                f"{sources_text}\n"
                f"{conf_icon} Confidence: {confidence}\n"
                f"\n"
                f"🕐 {datetime.now().strftime('%d %b %Y, %I:%M %p IST')}\n"
                f"⚠️ Not financial advice. DYOR."
            )
        else:  # DOWN - buying opportunity
            arrow = "💎"
            if current_price is not None:
                expected = round(current_price * (1 - move_pct / 100), 2)
                rebound = round(current_price * 1.05, 2)
                price_text = f"💰 Now:      ₹{current_price:,.2f}\n📉 May drop: ₹{expected:,.2f} (−{move_pct}%)\n🎯 Potential: ₹{rebound:,.2f}+ (recovery)"
            else:
                if is_commodity:
                    price_text = f"🪙 Commodity | 📉 Expected move: −{move_pct}%"
                else:
                    price_text = f"💰 Price unavailable | 📉 Expected −{move_pct}%"
            
            title = f"{arrow} {symbol} | BUY DIP? {move_pct}% down | {confidence}"
            
            # Build sources text
            if sources_list and len(sources_list) > 1:
                sources_text = "\n\n📰 Multiple Sources Report:\n" + "\n".join([f"   • {s}" for s in sources_list[:5]])
            else:
                sources_text = f"\n\n📰 {headline}"
            
            body = (
                f"{expert_intro}\n"
                f"🏢 {company}\n"
                f"{price_text}\n"
                f"⏱ Timeframe: {timeframe}\n"
                f"🧠 Why:      {why_prefix}"
                f"{sources_text}\n"
                f"{conf_icon} Confidence: {confidence}\n"
                f"\n"
                f"🕐 {datetime.now().strftime('%d %b %Y, %I:%M %p IST')}\n"
                f"⚠️ Not financial advice. DYOR."
            )
        
        return title, body
    
    def process_article(self, article: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Process single article through LLM analysis pipeline.
        
        Analyzes article with Mistral AI to identify affected stocks,
        predicted price movements, and confidence levels. Includes
        deduplication to avoid reprocessing same articles.
        
        Args:
            article (Dict[str, Any]): Article data containing:
                - headline (str): Article title
                - summary (str): Article text
                - type (str): "news" or "youtube"
                - transcript (str, optional): Video transcript if available
                - fundamentals (dict, optional): Stock fundamental data
        
        Returns:
            List[Dict[str, Any]]: List of stock recommendations with:
                - ticker (str): Stock symbol
                - analysis (dict): LLM analysis results
                - headline (str): Original article title
                - article_type (str): Source type
                - source (str): Publication name
        
        Example:
            >>> result = agent.process_article({
            ...     "headline": "HAL wins $500M defense contract",
            ...     "summary": "Major order boost...",
            ...     "type": "news"
            ... })
            >>> print(result[0]["ticker"])  # "HAL.NS"
        """
        headline = article["headline"]
        hid = self.get_headline_id(headline)
        
        if hid in self.seen_headlines:
            return []
        self.seen_headlines.add(hid)
        
        log(f"Analyzing: {headline[:80]}...")
        
        # Call LLM for analysis (use transcript if available for YouTube videos)
        transcript = article.get("transcript", None)
        fundamentals = article.get("fundamentals", None)
        
        if transcript:
            log(f"Using transcript for LLM analysis ({len(transcript)} chars)")
        if fundamentals:
            log(f"Using fundamentals: P/E={fundamentals.get('pe_ratio')}, ROE={fundamentals.get('roe')}%")
        
        analysis = analyze_news_with_llm(headline, article["summary"], transcript, fundamentals)
        if not analysis:
            return []
        
        affected = analysis.get("affected_stocks", [])
        if not affected:
            log("No stocks affected, skipping.")
            return []
        
        article_type = article.get("type", "news")
        source = article.get("source", "")
        
        # YouTube videos often cover many stocks; news articles cap at 3 to stay focused
        max_tickers = 10 if article_type == "youtube" else 3
        
        # Return list of recommendations
        results = []
        for ticker in affected[:max_tickers]:
            results.append({
                "ticker": ticker,
                "headline": headline,
                "analysis": analysis,
                "article_type": article_type,
                "source": source,
            })
        
        return results
    
    def process_news_aggregated(self, news_articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Analyze multiple news articles and send ranked stock recommendations.
        
        Processes all articles through AI analysis, aggregates
        recommendations by stock, fetches live prices and fundamentals,
        ranks by confidence and expected move, and sends top 5 picks.
        
        Args:
            news_articles (List[Dict[str, Any]]): List of news article dicts
        
        Returns:
            List[Dict[str, Any]]: Top 5 stock recommendations with analysis data
        
        Processing flow:
            1. Analyze each article with LLM
            2. Aggregate recommendations by stock ticker
            3. Fetch NSE prices and fundamentals
            4. Rank stocks by: confidence_score * 10 + move_percentage
            5. Send top 5 recommendations via notification
        """
        from collections import defaultdict
        
        # Collect all stock recommendations
        stock_data = {}  # ticker -> {analysis, sources, headlines, price}
        
        for article in news_articles:
            results = self.process_article(article)
            for result in results:
                ticker = result["ticker"]
                
                if ticker not in stock_data:
                    stock_data[ticker] = {
                        "analysis": result["analysis"],
                        "sources": [],
                        "headlines": [],
                        "price": None,
                    }
                
                # Collect unique sources and headlines
                if result["source"] not in stock_data[ticker]["sources"]:
                    stock_data[ticker]["sources"].append(result["source"])
                if result["headline"] not in stock_data[ticker]["headlines"]:
                    stock_data[ticker]["headlines"].append(result["headline"])
        
        if not stock_data:
            log("No stock recommendations from news")
            return []
        
        # Fetch prices and rank stocks
        ranked_stocks = []
        for ticker, data in stock_data.items():
            price = get_stock_price(ticker)
            if price is None:
                log(f"Could not get price for {ticker}, using placeholder", "WARN")
            
            # Fetch fundamentals
            fundamentals = get_stock_fundamentals(ticker)
            
            data["price"] = price
            data["fundamentals"] = fundamentals
            analysis = data["analysis"]
            
            # Ranking score
            confidence_score = {"High": 3, "Medium": 2, "Low": 1}.get(
                analysis.get("confidence", "Medium"), 2
            )
            move_pct = analysis.get("expected_move_percent", 0)
            score = confidence_score * 10 + move_pct
            
            ranked_stocks.append({
                "ticker": ticker,
                "data": data,
                "score": score,
            })
        
        # Sort and take top 5
        ranked_stocks.sort(key=lambda x: x["score"], reverse=True)
        top_stocks = ranked_stocks[:5]
        
        if not top_stocks:
            log("No valid stock recommendations after filtering")
            return []
        
        # Build consolidated notification
        title = f"📰 {len(top_stocks)} Stock Picks from News"
        
        body_parts = []
        
        for i, item in enumerate(top_stocks, 1):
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
            
            conf_icon = {"High": "🟢", "Medium": "🟡", "Low": "🔴"}.get(confidence, "🟡")
            is_commodity = ticker in ["GOLD", "SILVER"]
            
            # Build fundamental data string
            fundamental_str = ""
            if fundamentals and not is_commodity:
                fund_parts = []
                if fundamentals.get("pe_ratio"):
                    fund_parts.append(f"P/E: {fundamentals['pe_ratio']:.1f}")
                if fundamentals.get("roe"):
                    fund_parts.append(f"ROE: {fundamentals['roe']:.1f}%")
                if fundamentals.get("debt_to_equity") is not None:
                    fund_parts.append(f"D/E: {fundamentals['debt_to_equity']:.2f}")
                if fund_parts:
                    fundamental_str = f"   📊 {' | '.join(fund_parts)}\n"
            
            if direction == "UP":
                arrow = "📈"
                if price is not None:
                    target = round(price * (1 + move_pct / 100), 2)
                    price_text = f"₹{price:,.0f} → ₹{target:,.0f} (+{move_pct}%)"
                else:
                    price_text = f"Target: +{move_pct}%"
                
                body_parts.append(
                    f"{i}. {arrow} {symbol} - {company}\n"
                    f"   {price_text}\n"
                    f"{fundamental_str}"
                    f"   {reason[:80]}\n"
                    f"   {conf_icon} {confidence}\n"
                )
            else:
                arrow = "�"
                if price is not None:
                    dip = round(price * (1 - move_pct / 100), 2)
                    price_text = f"₹{price:,.0f} → ₹{dip:,.0f} (−{move_pct}%)"
                else:
                    price_text = f"Dip: −{move_pct}%"
                
                body_parts.append(
                    f"{i}. {arrow} {symbol} - {company}\n"
                    f"   {price_text} (Opportunity)\n"
                    f"{fundamental_str}"
                    f"   {reason[:80]}\n"
                    f"   {conf_icon} {confidence}\n"
                )
        
        body_parts.append(f"\n{datetime.now().strftime('%d %b, %I:%M %p')}")
        body_parts.append("Not financial advice.")
        
        body = "\n".join(body_parts)
        
        send_notification(title, body, "UP")
        log(f"Sent: {len(top_stocks)} stock recommendations")
        
        # Return structured data for UI display
        return top_stocks
    
    def process_youtube_videos(self, youtube_videos: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze YouTube videos and send comprehensive stock recommendations.
        
        Two-stage analysis:
        1. Extract stocks mentioned in video transcript (keyword matching)
        2. AI analysis of full transcript for recommendations
        
        Fetches live prices, fundamentals, and sends consolidated notification
        showing both mentioned stocks and AI-recommended picks.
        
        Args:
            youtube_videos (List[Dict[str, Any]]): List of video data dicts
        
        Returns:
            Dict[str, Any]: Video analysis with mentioned and recommended stocks
        """
        # Extract stocks mentioned in video transcript
        mentioned_stocks = set()
        video_url = None
        video_title = None
        
        for video in youtube_videos:
            video_url = video.get("url", "")
            video_title = video.get("headline", "")
            
            # Get YouTube transcript
            if video_url:
                log(f"Fetching transcript for: {video_title[:50]}...")
                transcript = get_youtube_transcript(video_url)
                
                if transcript:
                    # Attach transcript to video for LLM analysis
                    video["transcript"] = transcript
                    
                    # Scan transcript body for English stock names
                    stocks_in_transcript = set(extract_stock_mentions_from_transcript(transcript))
                    mentioned_stocks.update(stocks_in_transcript)
                    log(f"Found {len(stocks_in_transcript)} stocks in transcript body")
                else:
                    # Fallback: extract from title + description when no transcript is available
                    log(f"No transcript available, extracting from title/description...")
                
                # ALWAYS scan title + description — video titles often list all stocks
                # in English even when the video is in Tamil (e.g. "Gold | HDFC | TCS | MANAPPURAM")
                title_desc_text = f"{video_title} {video.get('summary', '')}"
                stocks_from_title = set(extract_stock_mentions_from_transcript(title_desc_text))
                new_from_title = stocks_from_title - mentioned_stocks
                if new_from_title:
                    log(f"Found {len(new_from_title)} additional stocks from title/description: {new_from_title}")
                mentioned_stocks.update(stocks_from_title)
        
        # Get LLM recommendations (now with transcript attached)
        all_llm_stocks = {}  # ticker -> {analysis, video_title, price}
        
        for video in youtube_videos:
            results = self.process_article(video)
            
            for result in results:
                ticker = result["ticker"]
                
                # Avoid duplicates
                if ticker not in all_llm_stocks:
                    all_llm_stocks[ticker] = {
                        "analysis": result["analysis"],
                        "video_title": result["headline"],
                        "price": None,
                    }
        
        # If no stocks found anywhere, exit
        if not mentioned_stocks and not all_llm_stocks:
            log("No stock recommendations from YouTube")
            return {"video_title": video_title, "mentioned": [], "recommended": []}
        
        # Fetch prices for mentioned stocks
        mentioned_with_prices = []
        for ticker in mentioned_stocks:
            price = get_stock_price(ticker)
            fundamentals = get_stock_fundamentals(ticker)
            company = get_stock_name(ticker)
            mentioned_with_prices.append({
                "ticker": ticker,
                "price": price,
                "fundamentals": fundamentals,
                "company": company,
            })
        
        # Fetch prices for LLM stocks
        llm_stocks_with_prices = []
        for ticker, data in all_llm_stocks.items():
            price = get_stock_price(ticker)
            if price is None:
                log(f"Could not get price for {ticker}, using placeholder", "WARN")
            
            fundamentals = get_stock_fundamentals(ticker)
            
            data["price"] = price
            data["fundamentals"] = fundamentals
            llm_stocks_with_prices.append({"ticker": ticker, "data": data})
        
        # Build consolidated notification with enhanced video info
        total_count = len(mentioned_stocks) + len(all_llm_stocks)
        
        # Extract video summary from first analysis if available
        video_summary = ""
        if llm_stocks_with_prices and len(llm_stocks_with_prices) > 0:
            first_analysis = llm_stocks_with_prices[0]["data"]["analysis"]
            video_summary = first_analysis.get("reason", "")[:150]
        
        title = f"📺 {len(mentioned_stocks) + len(all_llm_stocks)} Stocks from Video"
        
        body_parts = []
        
        if video_title:
            clean_title = video_title.replace("📺 ", "").strip()
            body_parts.append(f"{clean_title[:80]}\n")
        
        # Section 1: Stocks mentioned in video
        if mentioned_stocks:
            body_parts.append("Mentioned:")
            
            for i, item in enumerate(mentioned_with_prices, 1):
                ticker = item["ticker"]
                price = item["price"]
                fundamentals = item.get("fundamentals")
                company = item["company"]
                symbol = ticker if ticker in ["GOLD", "SILVER"] else ticker.replace(".NS", "")
                
                if price is not None:
                    price_text = f"💰 Current: ₹{price:,.2f}"
                else:
                    price_text = "💰 Price unavailable"
                
                # Build fundamental string
                fund_str = ""
                if fundamentals and ticker not in ["GOLD", "SILVER"]:
                    fund_parts = []
                    if fundamentals.get("pe_ratio"):
                        fund_parts.append(f"P/E: {fundamentals['pe_ratio']:.1f}")
                    if fundamentals.get("roe"):
                        fund_parts.append(f"ROE: {fundamentals['roe']:.1f}%")
                    if fundamentals.get("debt_to_equity") is not None:
                        fund_parts.append(f"D/E: {fundamentals['debt_to_equity']:.2f}")
                    if fund_parts:
                        fund_str = f"   📊 {' | '.join(fund_parts)}\n"
                
                body_parts.append(
                    f" • {symbol} - {price_text}"
                )
        
        # Section 2: LLM Recommended Stocks
        if llm_stocks_with_prices:
            body_parts.append("\nRecommended:")
            
            for i, item in enumerate(llm_stocks_with_prices, 1):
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
                
                conf_icon = {"High": "🟢", "Medium": "🟡", "Low": "🔴"}.get(confidence, "🟡")
                is_commodity = ticker in ["GOLD", "SILVER"]
                
                # Build fundamental string
                fund_str = ""
                if fundamentals and not is_commodity:
                    fund_parts = []
                    if fundamentals.get("pe_ratio"):
                        fund_parts.append(f"P/E: {fundamentals['pe_ratio']:.1f}")
                    if fundamentals.get("roe"):
                        fund_parts.append(f"ROE: {fundamentals['roe']:.1f}%")
                    if fundamentals.get("debt_to_equity") is not None:
                        fund_parts.append(f"D/E: {fundamentals['debt_to_equity']:.2f}")
                    if fund_parts:
                        fund_str = f"   📊 {' | '.join(fund_parts)}\n"
                
                if direction == "UP":
                    arrow = "📈"
                    if price is not None:
                        target = round(price * (1 + move_pct / 100), 2)
                        price_text = f"₹{price:,.0f} → ₹{target:,.0f} (+{move_pct}%)"
                    else:
                        price_text = f"+{move_pct}%"
                    
                    body_parts.append(
                        f" {arrow} {symbol} - {price_text}\n"
                        f"   {reason[:70]}\n"
                        f"   {conf_icon} {confidence}"
                    )
                else:
                    arrow = "�"
                    if price is not None:
                        dip = round(price * (1 - move_pct / 100), 2)
                        price_text = f"₹{price:,.0f} → ₹{dip:,.0f} (−{move_pct}%)"
                    else:
                        price_text = f"−{move_pct}%"
                    
                    body_parts.append(
                        f" {arrow} {symbol} - {price_text} (Dip)\n"
                        f"   {reason[:70]}\n"
                        f"   {conf_icon} {confidence}"
                    )
        
        body_parts.append(f"\n{datetime.now().strftime('%d %b, %I:%M %p')}")
        body_parts.append("Not financial advice.")
        
        body = "\n".join(body_parts)
        
        send_notification(title, body, "UP")
        log(f"Sent: {len(mentioned_stocks) + len(all_llm_stocks)} stocks from video")
        
        # Return structured data for UI display
        return {
            "video_title": video_title,
            "video_url": video_url,
            "mentioned": mentioned_with_prices,
            "recommended": llm_stocks_with_prices,
        }
    
    def run_cycle(self) -> None:
        """
        Execute one complete agent analysis cycle.
        
        Full workflow:
        1. Fetch news articles from RSS feeds
        2. Fetch recent YouTube videos (last 48 hours)
        3. Process news with aggregation and ranking
        4. Process YouTube videos with transcript analysis
        5. Send notifications for both news and video picks
        
        This method is called periodically (every 12 hours by default)
        by the background agent runner.
        
        Returns:
            None (sends notifications directly)
        """
        log("─" * 40)
        log(f"Fetching news at {datetime.now().strftime('%I:%M %p')}...")
        
        # Fetch news articles using ADK tools
        news_articles = fetch_news_articles()
        log(f"Found {len(news_articles)} news articles")
        
        # Fetch YouTube videos using ADK tools
        youtube_videos = fetch_youtube_videos()
        if youtube_videos:
            log(f"Found {len(youtube_videos)} YouTube videos")
        
        # Process news with aggregation
        if news_articles:
            log("Processing news articles (with aggregation)...")
            self.process_news_aggregated(news_articles)
        
        # Process YouTube videos
        if youtube_videos:
            log("Processing YouTube videos...")
            self.process_youtube_videos(youtube_videos)

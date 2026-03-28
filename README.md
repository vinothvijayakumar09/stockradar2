# 🇮🇳 Indian Stock Alert Agent

Get **instant phone notifications** when Indian market news and YouTube videos signal stock movements.  
**100% free**. No WhatsApp. No Telegram. No paid APIs.

## 📱 What You Get

```
📈 3 Stocks from News

1. 📈 HAL - ₹4,231 → ₹4,442 (+5%)
   Defense order expected to boost revenue
   🟢 High

2. 📈 RELIANCE - ₹2,891 → ₹3,035 (+5%)
   Oil prices rising on global demand
   🟡 Medium

20 Mar, 10:30 AM
Not financial advice.
```

Clean notifications on your phone with sound and priority.

---

## 🚀 Quick Setup (5 minutes)

### 1. Install ntfy App on Your Phone

- **Android:** [Play Store → ntfy](https://play.google.com/store/apps/details?id=io.heckel.ntfy)
- **iPhone:** [App Store → ntfy](https://apps.apple.com/app/ntfy/id1625396347)

Open app → tap **"+"** → create topic `my-stocks-xyz123` → Subscribe

### 2. Get Mistral API Key (Free)

- Visit [console.mistral.ai](https://console.mistral.ai)
- Sign up → Create API Key → Copy it

### 3. Configure

```bash
cp .env.example .env
```

Edit `.env`:

```env
MISTRAL_API_KEY=your_mistral_api_key_here
NTFY_TOPIC=my-stocks-xyz123
YOUTUBE_CHANNEL_ID=UCD7odGX9wrZ4d24amIASwAA  # Optional: MoneyPechu (Tamil)
```

### 4. Install & Run

```bash
pip install -r requirements.txt

# Option A: Background agent (runs every 12 hours)
python agent.py

# Option B: Web UI (on-demand analysis)
streamlit run app.py
```

---

## 🎨 Two Ways to Use

### Background Agent (Automatic)

```bash
python agent.py
```

- Monitors news every 12 hours (configurable)
- Automatic notifications
- Runs in background
- Perfect for passive monitoring

### Web UI (Manual)

```bash
streamlit run app.py
```

- Visual dashboard at `http://localhost:8501`
- Enter any YouTube channel URL
- One-click analysis
- See results immediately
- Test stock prices & fundamentals

---

## 📺 YouTube Support (Bonus)

### Supports Indian Languages!

- **Tamil**, Telugu, Malayalam, Kannada videos
- Auto-translates to English
- Extracts stock mentions from transcript
- AI analyzes recommendations

### Add Your Channel

**Option 1: Via Web UI**

- Paste URL: `https://www.youtube.com/@MoneyPechu`
- Auto-extracts channel ID
- Run analysis

**Option 2: Via Command Line**

```bash
python3 get_youtube_channel_id.py @MoneyPechu
# Copy the channel ID to .env
```

---

## ⚙️ Configuration (.env)

```env
# Required
MISTRAL_API_KEY=your_key_here        # Get from console.mistral.ai
NTFY_TOPIC=your_topic_here           # Your ntfy.sh topic name

# Optional
MISTRAL_MODEL=mistral-small-latest   # Or mistral-large-latest
CHECK_INTERVAL_MINUTES=720           # How often to check (720 = 12 hours)
YOUTUBE_CHANNEL_ID=UCxxxxxxx         # YouTube channel to monitor

# Alternative: Local AI (100% offline)
LLM_MODE=ollama                      # Use ollama instead of Mistral
OLLAMA_MODEL=llama3.2                # Run: ollama pull llama3.2
```

---

## 🎯 Features

✅ **Multi-source monitoring**

- 10+ RSS feeds (Economic Times, Moneycontrol, Livemint, etc.)
- YouTube channels with Tamil/regional language support

✅ **AI-powered analysis**

- Mistral AI identifies affected stocks
- Confidence scoring (High/Medium/Low)
- Price targets and timeframes

✅ **Live data**

- Real-time NSE stock prices
- Fundamental analysis (P/E, ROE, D/E ratios)
- Auto-ranked recommendations

✅ **Smart notifications**

- Aggregated alerts (top 5 picks)
- Clean, professional formatting
- Phone notifications via ntfy.sh

---

## 🛠️ Tech Stack

| Component     | Tool                   | Cost      |
| ------------- | ---------------------- | --------- |
| AI Analysis   | Mistral AI             | Free tier |
| Stock Prices  | NSE API                | Free      |
| News Feeds    | RSS (feedparser)       | Free      |
| Notifications | ntfy.sh                | Free      |
| YouTube       | youtube-transcript-api | Free      |
| Framework     | Python 3.9+            | Free      |

---

## 📖 Usage Examples

### Check Stock Price

```python
from tools import get_stock_price
price = get_stock_price("HAL.NS")
print(f"HAL: ₹{price:,.2f}")
```

### Get Fundamentals

```python
from tools import get_stock_fundamentals
data = get_stock_fundamentals("TCS.NS")
print(f"P/E: {data['pe_ratio']}, ROE: {data['roe']}%")
```

### Extract YouTube Channel ID

```bash
python3 get_youtube_channel_id.py @MoneyPechu
```

---

## 🔒 Privacy & Security

- All processing runs **on your machine**
- API keys stored **locally** in `.env`
- ntfy topic is **your private channel**
- No data collection or tracking
- 100% open source

---

## ⚠️ Disclaimer

**Not financial advice.** This tool is for informational purposes only.  
Always do your own research (DYOR) before making investment decisions.

---

## 📝 License

MIT License - Free to use, modify, and distribute.

---

## 🤝 Contributing

Issues and pull requests welcome!

---

**Built with ❤️ for Indian stock market enthusiasts**

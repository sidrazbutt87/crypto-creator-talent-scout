# 🔭 AI Talent Scout — Crypto Creators

Finds emerging crypto creators on X before they blow up.
Scores them by engagement rate, follower sweet spot, content relevance, and activity.

---

## Setup (one time, 5 minutes)

### 1. Install Python
Download from https://python.org (version 3.10 or newer)

### 2. Get a Twitter/X Developer token (free)
1. Go to https://developer.twitter.com
2. Sign in with your X account
3. Click **Sign up for Free Account**
4. Create a **Project** then an **App** inside it
5. Go to your App → **Keys and Tokens** → copy the **Bearer Token**

### 3. Add your token
In the `crypto-talent-scout` folder:
- Copy `.env.example` → rename copy to `.env`
- Open `.env` with a text editor and paste your Bearer Token

### 4. Install dependencies
Open Terminal, navigate to this folder, and run:
```
pip install -r requirements.txt
```

### 5. Run the app
```
streamlit run app.py
```

A browser window will open automatically at http://localhost:8501

---

## How it works

1. **Scan** — Click "Scan Now" in the sidebar. The app searches X for recent posts with crypto hashtags and keywords.
2. **Score** — Each creator gets a 0–100 score based on:
   - **Engagement rate** (40 pts) — likes + replies + retweets relative to followers
   - **Follower sweet spot** (25 pts) — highest score for 1k–15k followers (emerging, not yet famous)
   - **Follower/following ratio** (15 pts) — high ratio = organic following
   - **Bio relevance** (10 pts) — crypto keywords in their bio
   - **Activity** (10 pts) — posting frequency
3. **Filter & Export** — Filter by tier, follower range, or minimum score. Export to CSV.

## Tiers

| Tier | Score | Meaning |
|------|-------|---------|
| 🔥 Hot | 75–100 | High engagement + strong growth signals |
| 📈 Rising | 55–74 | Solid engagement, growing fast |
| 👀 Watch | 35–54 | Early signals worth monitoring |
| 🌱 Early | 0–34 | Very new or low engagement |

---

## Twitter API limits (free tier)
- 500,000 tweet reads/month
- ~1 scan of 50 creators uses ~500–1000 reads
- You can run ~500 scans/month on the free tier

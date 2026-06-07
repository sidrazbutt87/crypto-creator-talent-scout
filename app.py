"""
AI Talent Scout for Crypto Creators — Streamlit Dashboard
Run with: streamlit run app.py
"""

import streamlit as st
import pandas as pd
import plotly.express as px
from scanner import scan, load_creators

st.set_page_config(
    page_title="Crypto Talent Scout",
    page_icon="🔭",
    layout="wide",
)

# ── Sidebar ───────────────────────────────────────────────────────────────────

st.sidebar.title("🔭 Crypto Talent Scout")
st.sidebar.markdown("Finds emerging X creators **before** they blow up.")

st.sidebar.divider()
st.sidebar.subheader("Run a Scan")
max_users = st.sidebar.slider("Max creators to scan", 10, 100, 50, step=10)

if st.sidebar.button("🚀 Scan Now", use_container_width=True):
    log_area = st.sidebar.empty()
    progress = st.sidebar.progress(0)
    log_lines = []

    def on_progress(msg: str):
        log_lines.append(msg)
        log_area.text("\n".join(log_lines[-6:]))
        progress.progress(min(len(log_lines) / max_users, 1.0))

    with st.spinner("Scanning X for emerging crypto creators…"):
        try:
            saved = scan(max_users=max_users, progress_callback=on_progress)
            st.sidebar.success(f"Done! Saved {saved} creators.")
        except ValueError as e:
            st.sidebar.error(str(e))
        except Exception as e:
            st.sidebar.error(f"Error: {e}")

st.sidebar.divider()
st.sidebar.caption(
    "Needs a free Twitter Developer account. "
    "Add your Bearer Token to a `.env` file."
)

# ── Main dashboard ────────────────────────────────────────────────────────────

st.title("🔭 AI Talent Scout — Emerging Crypto Creators")

creators = load_creators()

if not creators:
    st.info(
        "No creators yet. Click **Scan Now** in the sidebar to start discovering talent.\n\n"
        "**First time?** Make sure you:\n"
        "1. Have a free [Twitter Developer account](https://developer.twitter.com)\n"
        "2. Created a Project + App to get a Bearer Token\n"
        "3. Copied `.env.example` → `.env` and pasted your token"
    )
    st.stop()

df = pd.DataFrame(creators)

# ── Filters ───────────────────────────────────────────────────────────────────

col1, col2, col3 = st.columns(3)

with col1:
    tier_options = ["All"] + sorted(df["tier"].unique().tolist())
    tier_filter = st.selectbox("Tier", tier_options)

with col2:
    min_followers, max_followers = st.slider(
        "Followers range",
        0, int(df["followers"].max()) if len(df) else 500_000,
        (0, int(df["followers"].max()) if len(df) else 500_000),
        step=500,
    )

with col3:
    min_score = st.slider("Min score", 0, 100, 0)

filtered = df.copy()
if tier_filter != "All":
    filtered = filtered[filtered["tier"] == tier_filter]
filtered = filtered[
    (filtered["followers"] >= min_followers) &
    (filtered["followers"] <= max_followers) &
    (filtered["total_score"] >= min_score)
]

# ── KPI cards ─────────────────────────────────────────────────────────────────

st.divider()
k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Creators Found", len(df))
k2.metric("Showing", len(filtered))
k3.metric("Avg Score", f"{df['total_score'].mean():.1f}" if len(df) else "—")
k4.metric("🔥 Hot Picks", len(df[df["tier"] == "🔥 Hot"]))

st.divider()

# ── Charts ────────────────────────────────────────────────────────────────────

chart_col, dist_col = st.columns(2)

with chart_col:
    st.subheader("Score vs Followers")
    if len(filtered):
        fig = px.scatter(
            filtered,
            x="followers",
            y="total_score",
            color="tier",
            hover_data=["username", "name", "engagement_rate"],
            labels={"followers": "Followers", "total_score": "Score"},
            color_discrete_map={
                "🔥 Hot": "#FF4B4B",
                "📈 Rising": "#FF8C00",
                "👀 Watch": "#1E90FF",
                "🌱 Early": "#32CD32",
            },
        )
        fig.update_layout(height=350, margin=dict(t=10))
        st.plotly_chart(fig, use_container_width=True)

with dist_col:
    st.subheader("Tier Breakdown")
    if len(filtered):
        tier_counts = filtered["tier"].value_counts().reset_index()
        tier_counts.columns = ["tier", "count"]
        fig2 = px.pie(tier_counts, names="tier", values="count", hole=0.4)
        fig2.update_layout(height=350, margin=dict(t=10))
        st.plotly_chart(fig2, use_container_width=True)

# ── Creator table ─────────────────────────────────────────────────────────────

st.subheader(f"Creator List ({len(filtered)})")

if len(filtered):
    display = filtered[[
        "tier", "username", "name", "followers", "avg_impressions",
        "engagement_rate", "total_score", "bio", "last_scanned"
    ]].copy()

    display["username"] = display["username"].apply(
        lambda u: f"[@{u}](https://x.com/{u})"
    )
    display["avg_impressions"] = display["avg_impressions"].apply(
        lambda v: f"{int(v):,}" if pd.notna(v) else "—"
    )
    display["engagement_rate"] = display["engagement_rate"].apply(lambda r: f"{r:.2f}%")
    display["total_score"] = display["total_score"].apply(lambda s: f"{s:.1f}")
    display["last_scanned"] = pd.to_datetime(display["last_scanned"]).dt.strftime("%Y-%m-%d %H:%M")

    display.columns = ["Tier", "X Handle", "Name", "Followers", "Avg Impressions", "Engagement", "Score", "Bio", "Scanned"]

    st.dataframe(
        display,
        use_container_width=True,
        hide_index=True,
        column_config={
            "X Handle": st.column_config.LinkColumn("X Handle"),
            "Score": st.column_config.ProgressColumn("Score", max_value=100, format="%s"),
            "Bio": st.column_config.TextColumn("Bio", max_chars=80),
        },
    )

    csv = filtered.to_csv(index=False)
    st.download_button("⬇ Export CSV", csv, "crypto_creators.csv", "text/csv")
else:
    st.info("No creators match the current filters.")

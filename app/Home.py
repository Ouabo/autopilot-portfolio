"""
Autopilot Portfolio -- public, read-only showcase of a rules-based trading bot run with practice money.

Reads only the percentage-only snapshot in ../data (written by a private export script on the
owner's PC). No broker connection, no keys, no controls.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

DATA = Path(__file__).resolve().parent.parent / "data"

st.set_page_config(page_title="Autopilot Portfolio", page_icon="📈", layout="wide",
                   initial_sidebar_state="collapsed")

UP, DOWN, AMBER, ACCENT, MUTED = "#22C55E", "#EF4444", "#FBBF24", "#60A5FA", "#94A3B8"
GRID = "rgba(148,163,184,0.12)"
BG = "#0B1220"
MOOD_COL = {"Calm": "#60A5FA", "Choppy": "#FBBF24", "Stressed": "#F87171"}
NAMES = {"BASKET": "Whole basket", "SPY": "S&P 500 (SPY)", "QQQ": "Nasdaq-100 (QQQ)",
         "DBC": "Commodities (DBC)", "NVDA": "NVIDIA (NVDA)"}
CFG = {"displayModeBar": False}

st.markdown("""
<style>
.block-container{padding-top:3.2rem;padding-bottom:3rem;max-width:1400px}
[data-testid="stMetric"]{background:rgba(148,163,184,0.06);border:1px solid rgba(148,163,184,0.16);
  border-radius:14px;padding:14px 18px}
[data-testid="stMetricLabel"] p{font-size:0.82rem;color:#94A3B8}
[data-testid="stMetricValue"]{font-size:1.55rem;font-weight:650}
.top{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px;margin-bottom:10px}
.brand{font-size:1.6rem;font-weight:750;line-height:1.3}
.sub{color:#94A3B8;font-size:0.9rem}
.pill{display:inline-flex;align-items:center;gap:7px;padding:4px 12px;border-radius:999px;font-size:0.8rem;
  font-weight:600;border:1px solid rgba(148,163,184,0.25);margin:2px 0 2px 6px;color:#E2E8F0}
.dot{width:8px;height:8px;border-radius:50%;display:inline-block}
.card{background:rgba(148,163,184,0.06);border:1px solid rgba(148,163,184,0.16);border-radius:14px;
  padding:14px 18px;margin-bottom:12px}
.card .lbl{font-size:0.72rem;color:#94A3B8;text-transform:uppercase;letter-spacing:0.07em;margin-bottom:6px}
.card .val{font-size:1.2rem;font-weight:700;margin-bottom:4px}
.card .txt{font-size:0.9rem;color:#CBD5E1;line-height:1.5}
.probbar{display:flex;height:8px;border-radius:6px;overflow:hidden;margin:10px 0 4px}
.problbl{display:flex;justify-content:space-between;font-size:0.74rem;color:#94A3B8}
.note{font-size:0.8rem;color:#94A3B8}
.stTabs [data-baseweb="tab-list"]{gap:6px;flex-wrap:wrap;border-bottom:1px solid rgba(148,163,184,0.16)}
.stTabs [data-baseweb="tab"]{padding:8px 14px;font-weight:600;border-bottom:2px solid transparent}
.stTabs [data-baseweb="tab-highlight"]{display:none}
.stTabs [data-baseweb="tab"][aria-selected="true"]{border-bottom:2px solid #60A5FA}
.feed{border-left:2px solid rgba(148,163,184,0.22);margin-left:6px;padding-left:18px}
.feed-row{position:relative;padding:5px 0 9px}
.feed-row:before{content:"";position:absolute;left:-24px;top:11px;width:10px;height:10px;border-radius:50%;
  background:var(--c,#64748B)}
.feed-time{font-size:0.76rem;color:#94A3B8}
.feed-txt{font-size:0.92rem;color:#E2E8F0}
</style>
""", unsafe_allow_html=True)


# ── data ──────────────────────────────────────────────────────────────────────

@st.cache_data(ttl=600)
def load_csv(name: str, dates: tuple = ()) -> pd.DataFrame:
    p = DATA / name
    if not p.exists():
        return pd.DataFrame()
    df = pd.read_csv(p)
    for c in dates:
        if c in df.columns:
            df[c] = pd.to_datetime(df[c])
    return df


@st.cache_data(ttl=600)
def load_meta() -> dict:
    p = DATA / "meta.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def rgba(hex_color: str, a: float) -> str:
    h = hex_color.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{a})"


def style(fig: go.Figure, height: int = 360, legend: bool = True) -> go.Figure:
    fig.update_layout(template="plotly_dark", height=height, margin=dict(l=6, r=6, t=10, b=6),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Inter, Segoe UI, sans-serif", size=13, color="#CBD5E1"),
                      showlegend=legend, dragmode=False,
                      legend=dict(orientation="h", y=1.02, x=0, yanchor="bottom", bgcolor="rgba(0,0,0,0)"),
                      hoverlabel=dict(bgcolor="#1E293B", bordercolor="#334155", font_color="#F1F5F9"))
    fig.update_xaxes(showgrid=False, linecolor=GRID, zeroline=False)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, side="right")
    return fig


def card(label: str, value: str, text: str = "", extra: str = "") -> str:
    return (f"<div class='card'><div class='lbl'>{label}</div><div class='val'>{value}</div>"
            f"<div class='txt'>{text}</div>{extra}</div>")


def fix_marker(fig: go.Figure, fix: str, row=None, col=None) -> None:
    kw = {} if row is None else {"row": row, "col": col}
    fig.add_vline(x=fix, line=dict(color=AMBER, width=1.2, dash="dash"), **kw)
    fig.add_annotation(x=fix, y=1, yref="paper", text="Filter fixed 20 Nov", showarrow=False, xanchor="right",
                       xshift=-4, yanchor="top", font=dict(color=AMBER, size=11))


def since(series: pd.Series, start) -> float:
    s = series[series.index >= start]
    return (s.iloc[-1] / s.iloc[0] - 1) * 100 if len(s) > 1 else np.nan


meta = load_meta()
FIX = pd.Timestamp(meta.get("filter_fix_date", "2026-11-20"))


# ── header ────────────────────────────────────────────────────────────────────

status = meta.get("status", "unknown")
scol = UP if status == "running" else AMBER
try:
    age_days = (pd.Timestamp.now(tz="Europe/Berlin").tz_localize(None) - pd.Timestamp(meta["updated_at"])).days
except Exception:
    age_days = 0
stale = age_days > 4
if stale:
    status, scol = "status unknown", AMBER
st.markdown(
    f"<div class='top'><div><div class='brand'>Autopilot Portfolio</div>"
    f"<div class='sub'>A rules-based trading bot, run with practice money: an ETF basket that follows the "
    f"market mood, monthly options income, crypto and a stock-ideas portfolio.</div></div>"
    f"<div><span class='pill'><span class='dot' style='background:{scol}'></span>Bot {status}</span>"
    f"<span class='pill'>Practice money</span>"
    f"<span class='pill'>Updated {meta.get('updated_at', 'n/a')} (Berlin)</span></div></div>",
    unsafe_allow_html=True)
if stale:
    st.warning(f"These figures have not been updated for {age_days} days (last update {meta.get('updated_at')} "
               "Berlin time). The bot or its computer may be paused; the numbers below may be out of date.")
st.caption("Paper trading with practice money and real market prices. Figures are percentages only, updated "
           "every weekday evening. This is a research showcase, not investment advice.")

tabs = st.tabs(["Overview", "Markets", "Stocks & ETFs", "Crypto", "Options income", "Stock ideas", "Activity", "About"])


# ── overview ──────────────────────────────────────────────────────────────────

with tabs[0]:
    acc = load_csv("account_index.csv", ("date",)).set_index("date") if (DATA / "account_index.csv").exists() \
        else pd.DataFrame()
    mood = meta.get("market_mood", {})
    c = st.columns(4)
    if not acc.empty:
        a_all, s_all = acc["account"].iloc[-1] - 100, acc["sp500"].iloc[-1] - 100
        c[0].metric("Stock account since start", f"{a_all:+.1f}%", f"S&P 500 {s_all:+.1f}%", delta_color="off", delta_arrow="off",
                    help=f"Since the practice account started on {acc.index[0]:%d %b %Y}.")
        a_fx, s_fx = since(acc["account"], FIX), since(acc["sp500"], FIX)
        c[1].metric("Since the filter fix (20 Nov)", f"{a_fx:+.1f}%", f"{a_fx - s_fx:+.1f} pts vs S&P 500",
                    help="Results before 20 Nov came from a faulty version of the market-mood filter. "
                         "This is the period that counts.")
    inv = meta.get("invested_share_pct")
    c[2].metric("Invested in the ETF basket", f"{inv:.0f}%" if inv is not None else "n/a", "rest in cash",
                delta_color="off", delta_arrow="off", help="Share of the normal stock allocation the bot holds right now.")
    c[3].metric("Market mood", mood.get("label", "n/a"), f"as of {pd.Timestamp(mood['as_of']):%d %b}" if mood.get("as_of") else "", delta_color="off", delta_arrow="off",
                help="The bot's reading of the S&P 500: calm, choppy or stressed, from recent price swings.")

    left, right = st.columns([2.1, 1], gap="large")
    with left:
        st.markdown("##### Stock account vs the S&P 500 and today's basket held without the bot (100 = start)")
        if not acc.empty:
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=acc.index, y=acc["account"], name="My stock account",
                                     line=dict(color=ACCENT, width=2.6)))
            fig.add_trace(go.Scatter(x=acc.index, y=acc["basket_no_bot"], name="Today's basket, no bot",
                                     line=dict(color="#E2E8F0", width=1.6, dash="dash")))
            fig.add_trace(go.Scatter(x=acc.index, y=acc["sp500"], name="S&P 500",
                                     line=dict(color=MUTED, width=1.4, dash="dot")))
            if acc.index[0] < FIX <= acc.index[-1]:
                fix_marker(fig, FIX.strftime("%Y-%m-%d"))
            fig.add_hline(y=100, line=dict(color=GRID, width=1))
            style(fig, 380)
            fig.update_layout(hovermode="x unified")
            fig.update_xaxes(range=[acc.index[0], acc.index[-1]])
            st.plotly_chart(fig, use_container_width=True, config=CFG)
            pre = acc[acc.index <= FIX]
            if len(pre) > 1:
                gap = pre["account"].iloc[-1] - pre["basket_no_bot"].iloc[-1]
                a_fx, b_fx = since(acc["account"], FIX), since(acc["basket_no_bot"], FIX)
                st.caption(
                    f"**Why the blue line is lower:** by 20 Nov the account was {abs(gap):.1f} points behind today's "
                    f"basket. Breakdown in points, rebuilt from every trade: **different holdings −6.6**: the account "
                    f"held only the S&P 500 in August, added the Nasdaq-100 and a short-lived gold position in "
                    f"September and moved to today's four-fund basket in October, while this line shows today's "
                    f"basket for the whole period · **options −2.3**: a temporary paper loss on the open November "
                    f"condor during the 20 Nov sell-off; the trade later expired with its full premium kept · "
                    f"**cash held −1.5**, incl. −0.8 before the first purchase on 3 Aug · **trade prices +0.7** · "
                    f"**dividends −0.1** (practice accounts receive none) · compounding +1.1. Since the fix on 20 Nov: "
                    f"account {a_fx:+.1f}%, today's basket without the bot {b_fx:+.1f}%.")
    with right:
        probs = mood.get("probabilities_pct", {})
        if probs:
            bar = "".join(f"<div style='width:{probs[k]:.1f}%;background:{MOOD_COL[n]}'></div>"
                          for k, n in (("calm", "Calm"), ("choppy", "Choppy"), ("stressed", "Stressed")))
            lbl = "".join(f"<span>{n} {probs[k]:.0f}%</span>"
                          for k, n in (("calm", "Calm"), ("choppy", "Choppy"), ("stressed", "Stressed")))
            m = mood.get("label", "")
            st.markdown(card("Market mood · S&P 500", f"<span style='color:{MOOD_COL.get(m, MUTED)}'>●</span> {m}",
                             f"The bot holds <b>{inv:.0f}%</b> of its normal stock allocation; the rest waits in cash."
                             if inv is not None else "",
                             f"<div class='probbar'>{bar}</div><div class='problbl'>{lbl}</div>"),
                        unsafe_allow_html=True)
        st.markdown(card(f"Options income · this month", meta.get("options_this_month", "n/a")),
                    unsafe_allow_html=True)
        cr = meta.get("crypto", {})
        if cr:
            st.markdown(card("Crypto", "Trading" if cr.get("trading") else "Simulation",
                             f"Target <b>{cr['target_btc_pct'] + cr['target_eth_pct']:.0f}%</b> in crypto "
                             f"(BTC {cr['target_btc_pct']:.0f}%, ETH {cr['target_eth_pct']:.0f}%). "
                             f"Risk brake {cr['risk_brake_pct']:.0f}% of normal size."), unsafe_allow_html=True)

    hold = load_csv("holdings.csv")
    if not hold.empty:
        st.markdown("##### What the stock account holds")
        h1, h2 = st.columns([1.6, 1], gap="large")
        with h1:
            st.dataframe(hold.rename(columns={"asset": "Asset", "name": "Name", "weight_pct": "Share of account",
                                              "today_pct": "Today", "profit_pct": "Profit/loss"}),
                         hide_index=True, use_container_width=True, column_config={
                             "Share of account": st.column_config.ProgressColumn(format="%.0f%%", min_value=0,
                                                                                 max_value=100),
                             "Today": st.column_config.NumberColumn(format="%+.2f%%"),
                             "Profit/loss": st.column_config.NumberColumn(format="%+.2f%%")})
        with h2:
            cols = {"SPY": "#60A5FA", "QQQ": "#A78BFA", "DBC": "#FBBF24", "NVDA": "#34D399", "Cash": "#64748B"}
            fig = go.Figure(go.Pie(labels=[f"{a}  {w:.0f}%" for a, w in zip(hold["asset"], hold["weight_pct"])],
                                   values=hold["weight_pct"], hole=0.66, sort=False, textinfo="none",
                                   marker=dict(colors=[cols.get(a, "#F472B6") for a in hold["asset"]],
                                               line=dict(color=BG, width=2)),
                                   hovertemplate="%{label}<extra></extra>"))
            style(fig, 260)
            fig.update_layout(legend=dict(orientation="v", x=1.02, y=0.5, yanchor="middle"))
            st.plotly_chart(fig, use_container_width=True, config=CFG)


# ── markets: price charts with the bot's buys and sells ───────────────────────

MKT_NAMES = {"SPY": "S&P 500 (SPY)", "QQQ": "Nasdaq-100 (QQQ)", "DBC": "Commodities (DBC)", "NVDA": "NVIDIA",
             "BTC": "Bitcoin", "ETH": "Ethereum"}

with tabs[1]:
    bars = load_csv("market_bars.csv", ("date",))
    moods = load_csv("market_moods.csv", ("date",))
    fills = load_csv("bot_fills.csv", ("date",))
    if bars.empty:
        st.info("No market data in this snapshot.")
    else:
        c1, c2 = st.columns([3, 2])
        with c1:
            sym = st.segmented_control("Asset", [s for s in MKT_NAMES if s in set(bars["symbol"])], default="SPY",
                                       format_func=lambda s: s, key="mk_sym", label_visibility="collapsed") or "SPY"
        with c2:
            rng = st.segmented_control("Range", ["1M", "3M", "6M", "1Y"], default="6M", key="mk_rng",
                                       label_visibility="collapsed") or "6M"
        days = {"1M": 31, "3M": 92, "6M": 183, "1Y": 365}[rng]
        crypto = sym in ("BTC", "ETH")
        b = bars[bars["symbol"] == sym].set_index("date").sort_index()
        b["ma20"] = b["close"].rolling(20).mean()
        b["ma50"] = b["close"].rolling(50).mean()
        start = b.index.max() - pd.Timedelta(days=days)
        d = b[b.index >= start]
        last, prev = float(d["close"].iloc[-1]), float(d["close"].iloc[-2])
        chg, rchg = last / prev - 1, last / float(d["close"].iloc[0]) - 1
        st.markdown(
            f"<div style='display:flex;align-items:baseline;gap:14px;flex-wrap:wrap'>"
            f"<span style='font-size:1.35rem;font-weight:700'>{MKT_NAMES[sym]}</span>"
            f"<span style='font-size:1.25rem;font-weight:650'>{last:,.2f}</span>"
            f"<span style='color:{UP if chg >= 0 else DOWN};font-weight:650'>{chg:+.2%} last day</span>"
            f"<span style='color:{UP if rchg >= 0 else DOWN};font-weight:650'>{rchg:+.1%} over {rng}</span></div>",
            unsafe_allow_html=True)

        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.8, 0.2], vertical_spacing=0.03)
        fig.add_trace(go.Candlestick(x=d.index, open=d["open"], high=d["high"], low=d["low"], close=d["close"],
                                     name="Price", whiskerwidth=0,
                                     increasing=dict(line=dict(color=UP, width=1), fillcolor=UP),
                                     decreasing=dict(line=dict(color=DOWN, width=1), fillcolor=DOWN)), 1, 1)
        fig.add_trace(go.Scatter(x=d.index, y=d["ma20"], name="20-day average", line=dict(color=AMBER, width=1.3)),
                      1, 1)
        fig.add_trace(go.Scatter(x=d.index, y=d["ma50"], name="50-day average", line=dict(color="#A78BFA", width=1.3)),
                      1, 1)
        # mood bands: choppy / stressed days (stocks follow the S&P 500 filter, coins their own)
        m = moods[(moods["market"] == (sym if crypto else "SPY")) & (moods["date"] >= start)].sort_values("date")
        shown = set()
        if len(m):
            seg_start, cur = m["date"].iloc[0], m["mood"].iloc[0]
            pts = list(zip(m["date"], m["mood"]))[1:] + [(m["date"].iloc[-1] + pd.Timedelta(days=1), None)]
            for t, v in pts:
                if v != cur:
                    if cur in ("Choppy", "Stressed"):
                        fig.add_vrect(x0=(seg_start - pd.Timedelta(hours=12)).strftime("%Y-%m-%d %H:%M"),
                                      x1=(t - pd.Timedelta(hours=12)).strftime("%Y-%m-%d %H:%M"),
                                      fillcolor=rgba(MOOD_COL[cur], 0.18), line_width=0, layer="below",
                                      row=1, col=1, exclude_empty_subplots=False)
                        shown.add(cur)
                    seg_start, cur = t, v
        f = fills[(fills["symbol"] == sym) & (fills["date"] >= start)] if not fills.empty else fills
        for side, marker, col, name in (("buy", "triangle-up", UP, "Bot bought"), ("sell", "triangle-down", DOWN,
                                                                                     "Bot sold")):
            g = f[f["side"] == side] if len(f) else f
            if len(g):
                fig.add_trace(go.Scatter(
                    x=g["date"], y=g["avg_price"], mode="markers", name=name,
                    marker=dict(symbol=marker, size=12, color=col, line=dict(color=BG, width=1.5)),
                    hovertemplate=f"{name} on %{{x|%d %b}} at about %{{y:,.2f}}<extra></extra>"), 1, 1)
        for mname in ("Choppy", "Stressed"):
            if mname in shown:
                fig.add_trace(go.Scatter(x=[d.index[0].strftime("%Y-%m-%d")], y=[None], mode="markers",
                                         name=f"{mname} market", hoverinfo="skip",
                                         marker=dict(symbol="square", size=12, color=rgba(MOOD_COL[mname], 0.4))),
                              1, 1)
        vol_col = [rgba(UP, 0.45) if c >= o else rgba(DOWN, 0.45) for c, o in zip(d["close"], d["open"])]
        fig.add_trace(go.Bar(x=d.index, y=d["volume"], marker_color=vol_col, showlegend=False,
                             hovertemplate="Volume %{y:,.0f}<extra></extra>"), 2, 1)
        style(fig, 560)
        fig.update_layout(hovermode="x unified", xaxis_rangeslider_visible=False, bargap=0.15)
        fig.update_xaxes(type="date")
        lo, hi = float(d["low"].min()), float(d["high"].max())
        fig.update_yaxes(range=[lo - (hi - lo) * 0.06, hi + (hi - lo) * 0.06], tickformat=",.0f" if hi > 100 else
                         ",.2f", row=1, col=1)
        fig.update_yaxes(showticklabels=False, showgrid=False, row=2, col=1)
        if not crypto:
            missing = pd.date_range(d.index.min(), d.index.max(), freq="D").difference(d.index)
            fig.update_xaxes(rangebreaks=[dict(values=missing.strftime("%Y-%m-%d").tolist())])
        st.plotly_chart(fig, use_container_width=True, config=CFG)
        st.caption("Daily candles: green if the price closed higher than it opened, red if lower. Triangles mark "
                   "the days the bot bought or sold (practice money). Shaded bands mark days when the bot judged "
                   "the market choppy or stressed and invested less.")

# ── stocks & ETFs ─────────────────────────────────────────────────────────────

with tabs[2]:
    st.markdown("##### Does the bot's market-mood timing beat simply holding?")
    st.markdown("The bot holds a fixed basket of four funds and changes **how much** it keeps invested: "
                "fully invested when markets are calm, less when they turn choppy or stressed. "
                "Each chart compares that timing with simply holding.")
    et = load_csv("etf_timing.csv", ("date",))
    if not et.empty:
        rows = []
        for a in ("BASKET", "SPY", "QQQ", "DBC", "NVDA"):
            d = et[et["asset"] == a].set_index("date")
            if d.empty:
                continue
            h, b = since(d["hold"], d.index[0]), since(d["bot"], d.index[0])
            h2, b2 = since(d["hold"], FIX), since(d["bot"], FIX)
            rows.append({"": NAMES[a], "Simply holding": h, "With the bot": b, "Difference": b - h,
                         "Since 20 Nov: holding": h2, "Since 20 Nov: bot": b2, "Since 20 Nov: difference": b2 - h2})
        pick = st.segmented_control("Asset", list(NAMES), default="BASKET", format_func=lambda k: NAMES[k],
                                    key="etf_pick", label_visibility="collapsed") or "BASKET"
        d = et[et["asset"] == pick].set_index("date")
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.75, 0.25], vertical_spacing=0.06)
        fig.add_trace(go.Scatter(x=d.index, y=d["bot"], name="With the bot's timing",
                                 line=dict(color=ACCENT, width=3.2)), 1, 1)
        fig.add_trace(go.Scatter(x=d.index, y=d["hold"], name="Simply holding",
                                 line=dict(color=AMBER, width=1.6, dash="dash")), 1, 1)
        fig.add_trace(go.Scatter(x=d.index, y=d["invested_pct"], name="Invested", fill="tozeroy", showlegend=False,
                                 line=dict(color=rgba(ACCENT, 0.8), width=1, shape="hv"),
                                 fillcolor=rgba(ACCENT, 0.18)), 2, 1)
        fig.add_hline(y=100, line=dict(color=GRID, width=1), row=1, col=1)
        if d.index[0] < FIX <= d.index[-1]:
            fix_marker(fig, FIX.strftime("%Y-%m-%d"), 1, 1)
        style(fig, 420)
        fig.update_layout(hovermode="x unified")
        fig.update_yaxes(title_text="100 = start", row=1, col=1)
        fig.update_yaxes(title_text="Invested", ticksuffix="%", range=[0, 105], row=2, col=1)
        st.plotly_chart(fig, use_container_width=True, config=CFG)
        st.caption("While the bot stays 100% invested the two lines lie on top of each other; they only separate "
                   "when it holds cash (lower panel: how much it kept invested each day). Simulated from the bot's "
                   "logged daily decisions applied to today's basket for the whole period, without trading costs, "
                   "so it isolates the timing decision.")
        pct = st.column_config.NumberColumn(format="%+.1f%%")
        pts = st.column_config.NumberColumn(format="%+.1f pts")
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True, column_config={
            "Simply holding": pct, "With the bot": pct, "Difference": pts, "Since 20 Nov: holding": pct,
            "Since 20 Nov: bot": pct, "Since 20 Nov: difference": pts})
        st.caption("Above 0 means the bot's timing did better than holding. The method is built as crash "
                   "insurance: in a 2019-2026 backtest it returned about the same as holding (+15.3% vs +14.9% "
                   "a year) with a smaller worst fall (-24% vs -34%). It costs a little in quick rebounds.")


# ── crypto ────────────────────────────────────────────────────────────────────

with tabs[3]:
    ci = load_csv("crypto_index.csv", ("date",))
    ch = load_csv("crypto_holdings.csv")
    cr = meta.get("crypto", {})
    c = st.columns(3)
    if not ci.empty:
        acc_c = ci[ci["series"] == "My crypto account"]
        nb = ci[ci["series"] == "Same mix, no bot"]
        c[0].metric("Crypto account since start", f"{acc_c['value'].iloc[-1] - 100:+.1f}%",
                    f"started {acc_c['date'].iloc[0]:%d %b %Y}", delta_color="off", delta_arrow="off")
        if len(nb):
            c[1].metric("Same mix without the bot", f"{nb['value'].iloc[-1] - 100:+.1f}%",
                        f"{(acc_c['value'].iloc[-1] - nb['value'].iloc[-1]):+.1f} pts for the bot", delta_color="off", delta_arrow="off",
                        help="The coins and cash held on the start day, never traded: the fair yardstick.")
    if cr:
        c[2].metric("Risk brake", f"{cr['risk_brake_pct']:.0f}% of normal size", "smaller trades after losses",
                    delta_color="off", delta_arrow="off")
    if not ci.empty:
        st.markdown("##### Crypto account vs simply holding (100 = start)")
        fig = go.Figure()
        styles = {"My crypto account": (ACCENT, 2.6, "solid"), "Same mix, no bot": ("#E2E8F0", 1.8, "dash"),
                  "Hold Bitcoin": ("#F7931A", 1.4, "dot"), "Hold Ethereum": ("#8B9CF6", 1.4, "dot")}
        for name, (col, w, dash) in styles.items():
            s = ci[ci["series"] == name]
            if len(s):
                fig.add_trace(go.Scatter(x=s["date"], y=s["value"], name=name, line=dict(color=col, width=w, dash=dash)))
        fig.add_hline(y=100, line=dict(color=GRID, width=1))
        style(fig, 380)
        fig.update_layout(hovermode="x unified")
        st.plotly_chart(fig, use_container_width=True, config=CFG)
        st.caption("If the account line stays above 'Same mix, no bot', the bot's timing and risk brake add value. "
                   "The account keeps part of its money in a dollar-pegged coin (USDT), so it falls less than "
                   "Bitcoin or Ethereum in a sell-off and rises less in a rally.")
    cr_real = load_csv("crypto_real_timing.csv", ("date",))
    if not cr_real.empty:
        rr = cr_real[cr_real["period"] == "since_fix"]
        rs = cr_real[cr_real["period"] == "since_start"]
        if len(rr) > 1:
            st.markdown("##### The bot's crypto decisions on real market prices (100 = 20 Nov)")
            fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.75, 0.25], vertical_spacing=0.06)
            fig.add_trace(go.Scatter(x=rr["date"], y=rr["no_timing"], name="Same average crypto share, no timing",
                                     line=dict(color="#E2E8F0", width=1.8, dash="dash")), 1, 1)
            fig.add_trace(go.Scatter(x=rr["date"], y=rr["bot"], name="Bot's choices",
                                     line=dict(color=ACCENT, width=2.6)), 1, 1)
            fig.add_trace(go.Scatter(x=rr["date"], y=rr["in_crypto_pct"], name="In crypto", fill="tozeroy",
                                     showlegend=False, line=dict(color=rgba(ACCENT, 0.8), width=1, shape="hv"),
                                     fillcolor=rgba(ACCENT, 0.18)), 2, 1)
            fig.add_hline(y=100, line=dict(color=GRID, width=1), row=1, col=1)
            style(fig, 380)
            fig.update_layout(hovermode="x unified")
            fig.update_yaxes(ticksuffix="%", range=[0, 105], row=2, col=1)
            st.plotly_chart(fig, use_container_width=True, config=CFG)
            a_, f_ = rr["bot"].iloc[-1] - 100, rr["no_timing"].iloc[-1] - 100
            txt = (f"Since 20 Nov: bot's choices **{a_:+.1f}%**, the same average crypto share "
                   f"({rr['avg_in_crypto_pct'].iloc[0]:.0f}%) held every day without timing **{f_:+.1f}%** "
                   f"({a_ - f_:+.1f} pts).")
            if len(rs) > 1:
                a2, f2 = rs["bot"].iloc[-1] - 100, rs["no_timing"].iloc[-1] - 100
                txt += (f" Since {rs['date'].iloc[0]:%d %b} (faulty filter before 20 Nov): **{a2:+.1f}%** vs "
                        f"**{f2:+.1f}%**.")
            st.caption(txt + " The account line above uses the test exchange's own prices and balances, which "
                       "had glitches (a reset on 2 Dec, Bitcoin shown about 44% too low on 23 Dec). This chart "
                       "instead applies the bot's chosen shares to real daily prices, so it shows the value of "
                       "the timing alone. Above 'no timing' = the timing helps.")
    if not ch.empty:
        moods = meta.get("crypto_moods", {})
        ch = ch.assign(mood=[moods.get(a, "") for a in ch["asset"]])
        st.dataframe(ch.rename(columns={"asset": "Asset", "name": "Name", "weight_pct": "Share of account",
                                        "today_pct": "Today", "profit_pct": "Profit/loss", "mood": "Mood"}),
                     hide_index=True, use_container_width=True, column_config={
                         "Share of account": st.column_config.ProgressColumn(format="%.0f%%", min_value=0, max_value=100),
                         "Today": st.column_config.NumberColumn(format="%+.2f%%"),
                         "Profit/loss": st.column_config.NumberColumn(format="%+.2f%%")})


# ── options ───────────────────────────────────────────────────────────────────

with tabs[4]:
    st.markdown("Once a month, on a calm day, the bot may sell an **iron condor** on the S&P 500 (SPY): it "
                "receives a small payment up front and keeps it if SPY stays inside a price range until expiry. "
                "The loss is capped if it doesn't. Every trade needs the owner's confirmation.")
    os_ = meta.get("options_stats", {})
    c = st.columns(4)
    if os_:
        c[0].metric("Win rate", f"{os_['win_rate_pct']:.0f}%", f"{os_['won']} of {os_['trades']} trades",
                    delta_color="off", delta_arrow="off")
        c[1].metric("Average gain per win", f"{os_['avg_premium_pct_of_risk']:.1f}%", "of the money at risk",
                    delta_color="off", delta_arrow="off")
        be = os_.get("break_even_win_rate_pct")
        c[2].metric("Break-even win rate", f"{be:.0f}%" if be else "n/a", "needed to come out ahead",
                    delta_color="off", delta_arrow="off", help="Each win earns a few percent of the money at risk; a full loss "
                    "loses all of it. So the strategy has to win almost every month.")
    c[3].markdown(card("This month", meta.get("options_this_month", "n/a")), unsafe_allow_html=True)
    om = load_csv("options_months.csv")
    if not om.empty:
        st.markdown("##### Month by month")
        fig = go.Figure()
        tr = om[om["outcome"] != "no trade"]
        nt = om[om["outcome"] == "no trade"]
        if len(tr):
            fig.add_trace(go.Bar(x=tr["month"], y=tr["return_on_risk_pct"], width=0.5,
                                 marker=dict(color=[UP if o == "won" else (ACCENT if o == "open" else DOWN)
                                                    for o in tr["outcome"]]),
                                 text=[f"<b>{v:+.1f}%</b><br>{o}" for v, o in zip(tr["return_on_risk_pct"], tr["outcome"])],
                                 textposition="outside", cliponaxis=False, showlegend=False,
                                 hovertemplate="%{x}: %{y:+.1f}% of the money at risk<extra></extra>"))
        if len(nt):
            fig.add_trace(go.Scatter(x=nt["month"], y=[0] * len(nt), mode="markers+text",
                                     text=["No trade:<br>" + w for w in nt["why"]], textposition="top center",
                                     marker=dict(symbol="circle-open", size=14, color=MUTED, line=dict(width=2)),
                                     textfont=dict(color=MUTED, size=11), showlegend=False, cliponaxis=False))
        style(fig, 300, legend=False)
        fig.update_xaxes(type="category", categoryorder="array", categoryarray=list(om["month"]))
        top = float(np.nanmax(om["return_on_risk_pct"])) if om["return_on_risk_pct"].notna().any() else 5
        fig.update_yaxes(ticksuffix="%", range=[-top * 0.15, top * 1.6], title_text="Gain on money at risk")
        st.plotly_chart(fig, use_container_width=True, config=CFG)
    ot, op = load_csv("options_trades.csv"), load_csv("options_paths.csv", ("date",))
    if not ot.empty and not op.empty:
        st.markdown("##### How each trade played out")
        st.caption("White line: SPY's price while the trade was open. Green band: the range where the full "
                   "payment is kept. Ending inside the band means the trade won.")
        cols = st.columns(min(len(ot), 2), gap="large")
        for i, (_, r) in enumerate(ot.iterrows()):
            p = op[op["trade"] == r["trade"]]
            if p.empty:
                continue
            with cols[i % len(cols)]:
                won = r["result"] == "Won"
                st.markdown(f"**{pd.Timestamp(r['opened']):%B %Y}** · <span class='note'>expiry "
                            f"{pd.Timestamp(r['expiry']):%d %b}</span> · <span style='color:{UP if won else AMBER}'>"
                            f"{r['result']}</span>", unsafe_allow_html=True)
                fig = go.Figure()
                fig.add_hrect(y0=r["lower_edge"], y1=r["upper_edge"], fillcolor=rgba(UP, 0.14), line_width=0)
                for y in (r["lower_edge"], r["upper_edge"]):
                    fig.add_hline(y=y, line=dict(color=rgba(UP, 0.7), width=1, dash="dash"))
                fig.add_trace(go.Scatter(x=p["date"], y=p["spy_close"], line=dict(color="#E2E8F0", width=2),
                                         hovertemplate="%{x|%d %b}: SPY %{y:,.2f}<extra></extra>"))
                span = r["upper_edge"] - r["lower_edge"]
                style(fig, 230, legend=False)
                fig.update_yaxes(range=[min(p["spy_close"].min(), r["lower_edge"]) - span * 0.12,
                                        max(p["spy_close"].max(), r["upper_edge"]) + span * 0.12])
                fig.update_xaxes(tickformat="%d %b")
                st.plotly_chart(fig, use_container_width=True, config=CFG)


# ── stock ideas ───────────────────────────────────────────────────────────────

with tabs[5]:
    st.markdown("Every weekday evening a scanner ranks about 100 large US companies by **price trend (60%)** and "
                "**news tone (40%)** and keeps the top 10. A separate practice portfolio buys each new idea, "
                "protects it with an **8% trailing stop** (sell if it falls 8% below its best price) and sells "
                "before quarterly results to avoid overnight surprises.")
    ps, pp, pc = load_csv("paper_summary.csv"), load_csv("paper_positions.csv"), load_csv("paper_closed.csv")
    if not ps.empty:
        r = ps.iloc[0]
        c = st.columns(3)
        c[0].metric("Paper portfolio since start", f"{r['since_start_pct']:+.2f}%")
        c[1].metric("Ideas held", f"{int(r['positions'])} of 10", delta_color="off", delta_arrow="off")
        c[2].metric("Cash", f"{r['cash_pct']:.0f}%", "of the paper portfolio", delta_color="off", delta_arrow="off")
    if not pp.empty:
        st.markdown("##### Paper portfolio")
        waiting = pp[pp["weight_pct"].isna()]
        pp = pp[pp["weight_pct"].notna()]
        if len(waiting):
            st.markdown(card("Waiting for the next US market open (15:30 Berlin)", ", ".join(waiting["stock"]),
                             "Buy orders placed after the evening scan; they fill when the market opens."),
                        unsafe_allow_html=True)
    if not pp.empty:
        st.dataframe(pp.rename(columns={"stock": "Stock", "weight_pct": "Share", "profit_pct": "Profit/loss",
                                        "room_to_stop_pct": "Room before the stop", "stop": "8% stop",
                                        "next_results": "Next results"}),
                     hide_index=True, use_container_width=True, column_config={
                         "Share": st.column_config.NumberColumn(format="%.1f%%"),
                         "Profit/loss": st.column_config.NumberColumn(format="%+.2f%%"),
                         "Room before the stop": st.column_config.NumberColumn(format="%.1f%%")})
    if not pc.empty:
        with st.expander(f"Sold ideas ({len(pc)})"):
            st.dataframe(pc.rename(columns={"stock": "Stock", "bought": "Bought", "sold": "Sold",
                                            "return_pct": "Return", "reason": "Why sold"}),
                         hide_index=True, use_container_width=True,
                         column_config={"Return": st.column_config.NumberColumn(format="%+.1f%%")})
    sc = load_csv("paper_stop_check.csv")
    if not sc.empty:
        sold_sc = sc[sc["status"] != "held"]
        with st.expander(f"Did the 8% stop help? ({len(sc)} paper trades)"):
            c = st.columns(3)
            c[0].metric("Average trade", f"{sc['actual_pct'].mean():+.1f}%",
                        f"S&P 500 same days {sc['sp500_pct'].mean():+.1f}%", delta_color="off", delta_arrow="off")
            c[1].metric("Beat the S&P 500", f"{int((sc['actual_pct'] > sc['sp500_pct']).sum())} of {len(sc)}",
                        delta_color="off", delta_arrow="off")
            if len(sold_sc):
                c[2].metric("Ideas sold by the stop", f"{sold_sc['actual_pct'].mean():+.1f}%",
                            f"{sold_sc['kept_pct'].mean():+.1f}% if kept to today", delta_color="off", delta_arrow="off")
            st.dataframe(sc.rename(columns={"stock": "Stock", "status": "Status", "days": "Days",
                                            "actual_pct": "Actual", "kept_pct": "If kept, no stop",
                                            "sp500_pct": "S&P same days"}),
                         hide_index=True, use_container_width=True, column_config={
                             c_: st.column_config.NumberColumn(format="%+.1f%%")
                             for c_ in ("Actual", "If kept, no stop", "S&P same days")})
            st.caption("In December's dip and rebound the stop sold ideas near their lows. In October it "
                       "avoided bigger losses. A test on all 50 ideas since 7 Oct cannot tell yet whether the stop "
                       "helps, so it stays at 8%.")
    t10 = load_csv("ideas_top10.csv")
    if not t10.empty:
        st.markdown(f"##### Today's top 10 · scan of {t10['scan_time'].iloc[0]}")
        st.dataframe(t10.drop(columns="scan_time").rename(columns={
            "rank": "Rank", "stock": "Stock", "trend": "Price trend", "news": "News tone", "score": "Score",
            "next_results": "Next results"}), hide_index=True, use_container_width=True)
    past = load_csv("ideas_past.csv")
    old = past[past["days"] >= 5] if not past.empty else past
    if not old.empty:
        st.markdown("##### How past ideas did against the S&P 500")
        c = st.columns(3)
        c[0].metric("Average return", f"{old['return_pct'].mean():+.1f}%",
                    f"{old['held_to_today_pct'].mean():+.1f}% if held to today", delta_color="off", delta_arrow="off")
        c[1].metric("Vs S&P 500", f"{old['vs_sp500_pts'].mean():+.1f} pts")
        c[2].metric("Beat the S&P 500", f"{int((old['vs_sp500_pts'] > 0).sum())} of {len(old)}", delta_color="off", delta_arrow="off")
        o = old.sort_values("vs_sp500_pts")
        fig = go.Figure(go.Bar(x=o["vs_sp500_pts"], y=[f"{s} · {pd.Timestamp(d):%d %b}" for s, d in
                                                       zip(o["stock"], o["suggested"])], orientation="h",
                               marker=dict(color=[UP if v >= 0 else DOWN for v in o["vs_sp500_pts"]]),
                               text=[f"{v:+.1f}" for v in o["vs_sp500_pts"]], textposition="outside",
                               cliponaxis=False))
        fig.add_vline(x=0, line=dict(color=MUTED, width=1))
        style(fig, 70 + 30 * len(o), legend=False)
        fig.update_layout(margin=dict(l=6, r=40, t=8, b=6))
        fig.update_xaxes(ticksuffix=" pts", showgrid=True, gridcolor=GRID)
        fig.update_yaxes(side="left")
        st.plotly_chart(fig, use_container_width=True, config=CFG)
        st.caption("Return minus the S&P 500 over the same days, following the 8% stop rule. Green: better than "
                   "simply buying the index.")


# ── activity ──────────────────────────────────────────────────────────────────

with tabs[6]:
    act, trd = load_csv("activity.csv"), load_csv("trades.csv")
    l, r = st.columns([1.4, 1], gap="large")
    with l:
        st.markdown("##### What the bot did")
        only = st.toggle("Only trades and problems", key="only")
        rows = act.to_dict("records") if not act.empty else []
        if only:
            rows = [x for x in rows if any(w in x["what_happened"].lower()
                                           for w in ("rebalanced", "opened", "order sent", "halted", "issue",
                                                     "failed", "could not"))]
        html = ["<div class='feed'>"]
        for x in rows[:30]:
            col = DOWN if any(w in x["what_happened"].lower() for w in ("issue", "failed", "could not", "halted")) \
                else (UP if "rebalanced" in x["what_happened"].lower() else MUTED)
            html.append(f"<div class='feed-row' style='--c:{col}'><div class='feed-time'>{x['time']} · "
                        f"{x['check']}</div><div class='feed-txt'>{x['what_happened']}</div></div>")
        html.append("</div>")
        st.markdown("".join(html), unsafe_allow_html=True)
    with r:
        st.markdown("##### Recent trades")
        if not trd.empty:
            st.dataframe(trd.rename(columns={"time": "When", "account": "Account", "asset": "Asset",
                                             "action": "Action"}), hide_index=True, use_container_width=True,
                         height=520)
        st.markdown("##### When the bot checks (Berlin time)")
        st.markdown("- **Stocks & ETFs:** weekdays 16:15 (daily check), 17:45, 19:30, 21:15\n"
                    "- **Crypto:** every day 01:00, 05:00, 09:00, 13:00, plus the weekday stock checks and "
                    "17:00 / 21:00 at weekends\n"
                    "- **Stock ideas:** weekdays 22:30 scan; this site updates at about 22:50")


# ── about ─────────────────────────────────────────────────────────────────────

with tabs[7]:
    a, b = st.columns(2, gap="large")
    with a:
        st.markdown(
            "**What this is**\n\n"
            "A personal research project: an automated trading bot run on practice accounts (real market prices, "
            "no real money). It shows, in plain language, what the bot decided and whether those decisions beat "
            "simply buying and holding.\n\n"
            "**The four parts**\n\n"
            "- **ETF basket** (S&P 500, Nasdaq-100, commodities, NVIDIA). A statistical filter reads the market "
            "mood every weekday; the bot invests less when it turns choppy or stressed.\n"
            "- **Options income**: a monthly SPY iron condor, only on calm days and only with the owner's OK.\n"
            "- **Crypto**: Bitcoin and Ethereum with a cash buffer and a risk brake after losses.\n"
            "- **Stock ideas**: a daily top 10 and a practice portfolio that follows it with an 8% trailing stop.\n\n"
            "**Honest notes**\n\n"
            "- Results before 20 Nov 2026 came from a faulty version of the market-mood filter.\n"
            "- A few weeks of results prove nothing; judge after several months.\n"
            "- Not investment advice.")
    with b:
        st.markdown(
            "**Words you'll see**\n\n"
            "- **ETF**: a fund you buy like a share; SPY holds the 500 largest US companies.\n"
            "- **Market mood**: calm, choppy or stressed, read from recent price swings.\n"
            "- **Simply holding**: buy once and never trade; the yardstick for every strategy here.\n"
            "- **Iron condor**: keeps an up-front payment if the price stays in a range.\n"
            "- **Trailing stop**: sells if the price falls a set percentage below its best level.\n"
            "- **Risk brake**: smaller trades after losses.\n"
            "- **pts**: percentage points; 5% vs 3% is 2 points apart.\n"
            "- **100 = start**: every line begins at 100, so 110 means +10%.")
    notes = meta.get("notes") or []
    if notes:
        st.markdown("**What changed**\n\n" + "\n".join(
            f"- **{pd.Timestamp(n['date']):%d %b %Y}**: {n['text']}" for n in notes))
    st.caption(f"Data snapshot: {meta.get('updated_at', 'n/a')} (Berlin time). Updated automatically after the "
               f"bot's evening checks.")

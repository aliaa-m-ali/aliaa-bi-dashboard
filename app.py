"""
Executive BI Dashboard - Online Retail II
=========================================
Interactive Streamlit + Plotly dashboard for the UCI "Online Retail II" dataset
(a real UK online gift retailer, Dec 2009 - Dec 2011).

Run locally:
    streamlit run app.py

Data model (see README):
    data/sales_fact.csv  daily grain  : date x market x country x category x segment
    data/orders.csv      order grain  : one row per invoice

Every number on this page is computed from the two files above - nothing is
hardcoded, so the dashboard follows the filters the user picks.
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

# ---------------------------------------------------------------------------
# 0. Page setup and constants
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

ACCENT = "#22D3EE"
GOOD = "#34D399"
BAD = "#F87171"
TEXT = "#E2E8F0"
MUTED = "#94A3B8"
GRID = "rgba(148,163,184,0.15)"

st.set_page_config(
    page_title="Executive BI Dashboard | Online Retail II",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      [data-testid="stAppDeployButton"] {display: none;}
      #MainMenu {visibility: hidden;}
      .block-container {padding-top: 2.2rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

# One shared Plotly look so every chart feels like the same product.
PLOTLY_TEMPLATE = "plotly_dark"
BASE_LAYOUT = dict(
    template=PLOTLY_TEMPLATE,
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Inter, Segoe UI, sans-serif", color=TEXT, size=13),
    margin=dict(l=10, r=10, t=60, b=10),
    title_x=0.01,
    title_xanchor="left",
    title_font_size=16,
    hoverlabel=dict(bgcolor="#0F172A", font_size=12, font_family="Inter"),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, x=1, xanchor="right"),
)

# ---------------------------------------------------------------------------
# 1. Data loading (cached: the CSVs are read once per session, not per click)
# ---------------------------------------------------------------------------


@st.cache_data(show_spinner=False)
def load_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Read both tables from the relative data/ folder.

    Path(__file__) keeps the paths valid on Linux cloud servers - a hardcoded
    'C:/Users/...' path would break the deployed app.
    """
    fact = pd.read_csv(DATA_DIR / "sales_fact.csv", parse_dates=["date"])
    orders = pd.read_csv(DATA_DIR / "orders.csv", parse_dates=["date"])
    return fact, orders


# ---------------------------------------------------------------------------
# 2. Small formatting helpers
# ---------------------------------------------------------------------------


def money(value: float, decimals: int = 2) -> str:
    """£1,234,567 -> '£1.23M' (keeps KPI cards readable)."""
    value = 0.0 if pd.isna(value) else value
    if abs(value) >= 1_000_000:
        return f"£{value / 1_000_000:,.{decimals}f}M"
    if abs(value) >= 1_000:
        return f"£{value / 1_000:,.1f}K"
    return f"£{value:,.0f}"


def count(value: float) -> str:
    value = 0.0 if pd.isna(value) else value
    if abs(value) >= 1_000_000:
        return f"{value / 1_000_000:,.2f}M"
    if abs(value) >= 1_000:
        return f"{value / 1_000:,.1f}K"
    return f"{value:,.0f}"


def pct_delta(current: float, previous: float) -> str | None:
    """Period-over-period change. None when there is no base to compare with."""
    if not previous or pd.isna(previous) or previous == 0:
        return None
    return f"{(current - previous) / abs(previous) * 100:+.1f}% vs previous period"


def growth(current: float, previous: float) -> float | None:
    if not previous:
        return None
    return (current - previous) / abs(previous) * 100


# ---------------------------------------------------------------------------
# 3. Filtering
# ---------------------------------------------------------------------------


def slice_data(
    fact: pd.DataFrame,
    orders: pd.DataFrame,
    start: pd.Timestamp,
    end: pd.Timestamp,
    markets: list[str],
    categories: list[str],
    segments: list[str],
    countries: list[str],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Apply the same dimension filters to both tables for one date window."""
    f = fact[
        (fact["date"] >= start)
        & (fact["date"] <= end)
        & (fact["market"].isin(markets))
        & (fact["category"].isin(categories))
        & (fact["segment"].isin(segments))
        & (fact["country"].isin(countries))
    ]
    o = orders[
        (orders["date"] >= start)
        & (orders["date"] <= end)
        & (orders["market"].isin(markets))
        & (orders["segment"].isin(segments))
        & (orders["country"].isin(countries))
    ]
    # An invoice can contain several categories, so a category filter keeps
    # every order that contains at least one of the selected categories.
    if set(categories) != set(fact["category"].unique()):
        pattern = "|".join(re.escape(c) for c in categories) or "__none__"
        o = o[o["categories"].str.contains(pattern, regex=True, na=False)]
    return f, o


def kpis(f: pd.DataFrame, o: pd.DataFrame) -> dict[str, float]:
    revenue = f["revenue"].sum()
    orders_count = len(o)
    units = f["units"].sum()
    customers = o.loc[o["customer_key"] > 0, "customer_key"].nunique()
    return {
        "revenue": revenue,
        "orders": orders_count,
        "units": units,
        "aov": revenue / orders_count if orders_count else 0.0,
        "customers": customers,
        "units_per_order": units / orders_count if orders_count else 0.0,
        "countries": f["country"].nunique(),
    }


# ---------------------------------------------------------------------------
# 4. Automated insight engine (plain if/else rules, no black box)
# ---------------------------------------------------------------------------


def build_insights(
    f: pd.DataFrame, o: pd.DataFrame, prev_f: pd.DataFrame, prev_o: pd.DataFrame
) -> list[tuple[str, str]]:
    insights: list[tuple[str, str]] = []
    total = f["revenue"].sum()
    if total <= 0:
        return insights

    # a) Best market by revenue share
    by_market = f.groupby("market")["revenue"].sum().sort_values(ascending=False)
    best_market, best_rev = by_market.index[0], by_market.iloc[0]
    insights.append(
        (
            "success",
            f"**{best_market}** is the engine of the business: {money(best_rev)} "
            f"({best_rev / total:.1%} of revenue in the selected period).",
        )
    )

    # b) Fastest growing / falling category vs the previous period
    cur = f.groupby("category")["revenue"].sum()
    prev = prev_f.groupby("category")["revenue"].sum().reindex(cur.index).fillna(0)
    change = pd.DataFrame({"current": cur, "previous": prev})
    change = change[change["previous"] > 0.01 * max(prev.sum(), 1)]
    if not change.empty:
        change["growth"] = (change["current"] - change["previous"]) / change["previous"] * 100
        up = change["growth"].idxmax()
        down = change["growth"].idxmin()
        if change.loc[up, "growth"] > 5:
            insights.append(
                (
                    "info",
                    f"**{up}** grew {change.loc[up, 'growth']:+.0f}% vs the previous period "
                    f"({money(change.loc[up, 'previous'])} → {money(change.loc[up, 'current'])}).",
                )
            )
        if change.loc[down, "growth"] < -5:
            insights.append(
                (
                    "warning",
                    f"**{down}** is slipping: {change.loc[down, 'growth']:+.0f}% vs the previous "
                    f"period ({money(change.loc[down, 'previous'])} → {money(change.loc[down, 'current'])}). "
                    "Worth a promo or a stock check.",
                )
            )

    # c) Concentration risk
    by_cat = f.groupby("category")["revenue"].sum().sort_values(ascending=False)
    top_share = by_cat.iloc[0] / total
    if top_share > 0.35:
        insights.append(
            (
                "warning",
                f"Revenue is concentrated: **{by_cat.index[0]}** alone is {top_share:.0%} of sales. "
                "One demand shock in that category hits the whole business.",
            )
        )

    # d) Peak month (seasonality)
    monthly = f.groupby(f["date"].dt.to_period("M"))["revenue"].sum()
    if len(monthly) >= 2:
        peak = monthly.idxmax()
        insights.append(
            (
                "info",
                f"Peak month is **{peak.strftime('%b %Y')}** with {money(monthly.max())} "
                f"({monthly.max() / monthly.sum():.0%} of the period's revenue) - plan stock and "
                "staffing around it.",
            )
        )

    # e) Guest (unregistered) buyers
    guest = f.loc[f["segment"] == "Guest", "revenue"].sum()
    if guest / total > 0.15:
        insights.append(
            (
                "warning",
                f"**{guest / total:.0%} of revenue comes from guest checkouts** with no customer ID. "
                "That revenue cannot be retargeted - an account incentive would make it measurable.",
            )
        )

    # f) Basket value comparison
    if len(by_market) >= 2 and len(o) > 0:
        aov = (f.groupby("market")["revenue"].sum() / o.groupby("market").size()).dropna()
        if not aov.empty:
            insights.append(
                (
                    "info",
                    f"Highest basket value: **{aov.idxmax()}** at {money(aov.max())} per order "
                    f"(vs {money(aov.min())} in {aov.idxmin()}).",
                )
            )

    return insights


# ---------------------------------------------------------------------------
# 5. Charts
# ---------------------------------------------------------------------------


def fig_trend(f: pd.DataFrame) -> go.Figure:
    """Monthly revenue bars + month-over-month growth line (dual axis)."""
    monthly = (
        f.groupby(f["date"].dt.to_period("M"))
        .agg(revenue=("revenue", "sum"))
        .reset_index()
    )
    monthly["month"] = monthly["date"].dt.to_timestamp()
    monthly["growth"] = monthly["revenue"].pct_change() * 100

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=monthly["month"],
            y=monthly["revenue"],
            name="Revenue (GBP)",
            marker_color=ACCENT,
            marker_line_width=0,
            hovertemplate="%{x|%b %Y}<br>Revenue: £%{y:,.0f}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=monthly["month"],
            y=monthly["growth"],
            name="MoM growth %",
            mode="lines+markers",
            line=dict(color=GOOD, width=3),
            marker=dict(size=6),
            hovertemplate="%{x|%b %Y}<br>Growth: %{y:+.1f}%<extra></extra>",
        ),
        secondary_y=True,
    )
    fig.update_yaxes(title_text="Revenue (GBP)", secondary_y=False, gridcolor=GRID)
    fig.update_yaxes(title_text="MoM growth (%)", secondary_y=True, showgrid=False)
    fig.update_layout(
        title="Revenue trend and month-over-month growth",
        hovermode="x unified",
        height=420,
        **BASE_LAYOUT,
    )
    return fig


def fig_category_bar(f: pd.DataFrame) -> go.Figure:
    """Ranked horizontal bar: revenue per category, coloured by share of total."""
    cat = f.groupby("category", as_index=False)["revenue"].sum()
    total = cat["revenue"].sum()
    cat["share"] = cat["revenue"] / total * 100
    cat = cat.sort_values("revenue")

    fig = px.bar(
        cat,
        x="revenue",
        y="category",
        orientation="h",
        color="share",
        color_continuous_scale="Tealgrn",
        text=cat["revenue"].map(money),
        labels={"revenue": "Revenue (GBP)", "category": "", "share": "Share %"},
        template=PLOTLY_TEMPLATE,
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(
        title="Revenue by product category",
        coloraxis_showscale=False,
        height=420,
        **BASE_LAYOUT,
    )
    fig.update_xaxes(
        gridcolor=GRID,
        title="Revenue (GBP)",
        range=[0, float(cat["revenue"].max()) * 1.22],
    )
    return fig


def fig_country_bar(f: pd.DataFrame) -> go.Figure:
    """Top 10 countries by revenue, coloured by market."""
    country = (
        f.groupby(["country", "market"], as_index=False)["revenue"].sum()
        .sort_values("revenue", ascending=False)
        .head(10)
        .sort_values("revenue")
    )
    fig = px.bar(
        country,
        x="revenue",
        y="country",
        orientation="h",
        color="market",
        text=country["revenue"].map(money),
        labels={"revenue": "Revenue (GBP)", "country": "", "market": "Market"},
        template=PLOTLY_TEMPLATE,
        color_discrete_sequence=[ACCENT, GOOD, "#A78BFA"],
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(title="Top 10 countries by revenue", height=420, **BASE_LAYOUT)
    fig.update_xaxes(
        gridcolor=GRID,
        range=[0, float(country["revenue"].max()) * 1.28],
    )
    return fig


def fig_scatter(f: pd.DataFrame, o: pd.DataFrame) -> go.Figure:
    """Relationship view: order volume vs basket value, bubble = revenue."""
    agg = f.groupby(["country", "market"], as_index=False)["revenue"].sum()
    order_counts = o.groupby("country").size().rename("orders")
    agg = agg.merge(order_counts, on="country", how="left").fillna({"orders": 0})
    agg = agg[agg["orders"] > 0]
    agg["aov"] = agg["revenue"] / agg["orders"]

    fig = px.scatter(
        agg,
        x="orders",
        y="aov",
        size="revenue",
        color="market",
        hover_name="country",
        size_max=55,
        labels={
            "orders": "Orders (log scale)",
            "aov": "Average order value (GBP)",
            "market": "Market",
        },
        template=PLOTLY_TEMPLATE,
        color_discrete_sequence=[ACCENT, GOOD, "#A78BFA"],
    )
    fig.update_layout(
        title="Order volume vs basket value (bubble size = revenue)",
        height=440,
        **BASE_LAYOUT,
    )
    fig.update_xaxes(gridcolor=GRID, type="log", title="Orders (log scale)")
    fig.update_yaxes(gridcolor=GRID, tickprefix="£")
    return fig


def fig_sunburst(f: pd.DataFrame) -> go.Figure:
    """Drill-down: market -> category -> customer segment."""
    data = (
        f.groupby(["market", "category", "segment"], as_index=False)["revenue"].sum()
    )
    fig = px.sunburst(
        data,
        path=["market", "category", "segment"],
        values="revenue",
        color="market",
        color_discrete_sequence=[ACCENT, GOOD, "#A78BFA"],
        template=PLOTLY_TEMPLATE,
    )
    fig.update_traces(
        hovertemplate="%{label}<br>£%{value:,.0f} (%{percentParent:.1%} of parent)<extra></extra>"
    )
    fig.update_layout(title="Drill-down: market → category → segment", height=520, **BASE_LAYOUT)
    return fig


def fig_heatmap(f: pd.DataFrame) -> go.Figure:
    """Month x category heatmap: where seasonality actually sits."""
    pivot = (
        f.assign(month=f["date"].dt.strftime("%Y-%m"))
        .pivot_table(index="category", columns="month", values="revenue", aggfunc="sum")
        .fillna(0)
    )
    share = pivot.div(pivot.sum(axis=1), axis=0) * 100  # each category vs its own total
    fig = px.imshow(
        share,
        aspect="auto",
        color_continuous_scale="Tealgrn",
        labels=dict(x="", y="", color="% of category"),
        template=PLOTLY_TEMPLATE,
    )
    fig.update_layout(
        title="Seasonality: how each category's revenue is spread over the months",
        height=470,
        coloraxis_colorbar=dict(title="% of category", ticksuffix="%"),
        **BASE_LAYOUT,
    )
    fig.update_layout(margin=dict(l=150, r=10, t=60, b=10))
    fig.update_yaxes(tickfont=dict(size=11))
    return fig


def fig_category_mix(f: pd.DataFrame) -> go.Figure:
    """100% stacked bar: how the product mix differs between markets."""
    mix = f.pivot_table(
        index="market", columns="category", values="revenue", aggfunc="sum"
    ).fillna(0)
    mix = mix[mix.sum().sort_values(ascending=False).index]  # biggest category first
    share = mix.div(mix.sum(axis=1), axis=0).mul(100)
    palette = px.colors.qualitative.Dark24
    cats = share.columns.tolist()
    fig = go.Figure()
    for i, cat in enumerate(cats):
        colour = palette[i % len(palette)]
        fig.add_bar(
            y=share.index,
            x=share[cat],
            name=cat,
            orientation="h",
            marker_color=colour,
            hovertemplate=f"{cat}<br>%{{y}}: %{{x:.1f}}%<extra></extra>",
        )
    fig.update_layout(
        barmode="stack",
        title="Category mix by market (% of that market's revenue)",
        height=420,
        legend=dict(orientation="h", yanchor="top", y=-0.18, x=0, xanchor="left", font=dict(size=10)),
        **{k: v for k, v in BASE_LAYOUT.items() if k != "legend"},
    )
    fig.update_xaxes(range=[0, 100], ticksuffix="%", gridcolor=GRID)
    fig.update_layout(margin=dict(l=10, r=10, t=60, b=90))
    return fig


def fig_segment_donut(f: pd.DataFrame) -> go.Figure:
    """Part-to-whole: revenue split by customer segment."""
    seg = f.groupby("segment", as_index=False)["revenue"].sum()
    fig = px.pie(
        seg,
        names="segment",
        values="revenue",
        hole=0.55,
        color="segment",
        color_discrete_sequence=[ACCENT, GOOD, "#A78BFA"],
        template=PLOTLY_TEMPLATE,
    )
    fig.update_traces(
        textinfo="label+percent",
        hovertemplate="%{label}<br>£%{value:,.0f}<extra></extra>",
    )
    fig.update_layout(title="Revenue by customer segment", height=380, **BASE_LAYOUT)
    return fig


# ---------------------------------------------------------------------------
# 6. Sidebar filters
# ---------------------------------------------------------------------------

fact_all, orders_all = load_data()

st.sidebar.markdown("### Filters")
st.sidebar.caption("Every KPI and chart below reacts to these five filters.")

min_date = fact_all["date"].min().date()
max_date = fact_all["date"].max().date()

default_start = max(min_date, (pd.Timestamp(max_date) - pd.Timedelta(days=364)).date())
date_range = st.sidebar.date_input(
    "Date range",
    value=(default_start, max_date),
    min_value=min_date,
    max_value=max_date,
    help="Pick the window you want to analyse. The KPI deltas compare it with the same length before it.",
)
if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
    start_date, end_date = date_range
else:  # user is still picking the second date
    start_date, end_date = min_date, max_date
start = pd.Timestamp(start_date)
end = pd.Timestamp(end_date)

all_markets = sorted(fact_all["market"].unique())
sel_markets = st.sidebar.multiselect("Market", all_markets, default=all_markets)

country_options = sorted(fact_all.loc[fact_all["market"].isin(sel_markets), "country"].unique())
st.session_state["country_filter"] = [
    c for c in st.session_state.get("country_filter", []) if c in country_options
]
sel_countries = st.sidebar.multiselect(
    "Country",
    country_options,
    key="country_filter",
    help="Leave empty to include every country in the selected markets.",
)
if not sel_countries:
    sel_countries = country_options

all_categories = sorted(fact_all["category"].unique())
sel_categories = st.sidebar.multiselect("Category", all_categories, default=all_categories)

all_segments = sorted(fact_all["segment"].unique())
sel_segments = st.sidebar.multiselect("Customer segment", all_segments, default=all_segments)

st.sidebar.divider()
st.sidebar.caption(
    f"{len(fact_all):,} daily fact rows · {len(orders_all):,} orders · "
    f"{min_date:%b %Y} to {max_date:%b %Y}"
)
st.sidebar.caption("Source: UCI Online Retail II (CC BY 4.0)")

# ---------------------------------------------------------------------------
# 7. Apply filters + empty-state guard
# ---------------------------------------------------------------------------

fact, orders = slice_data(
    fact_all, orders_all, start, end,
    sel_markets, sel_categories, sel_segments, sel_countries,
)

if fact.empty or orders.empty:
    st.title("Executive BI Dashboard")
    st.warning(
        "**No data matches the current filters.**\n\n"
        "Try widening the date range, adding a market or a category back, "
        "or clearing the country selection."
    )
    st.stop()

# previous period of the same length, with the same dimension filters
period_days = max((end - start).days + 1, 1)
prev_end = start - pd.Timedelta(days=1)
prev_start = prev_end - pd.Timedelta(days=period_days - 1)
prev_fact, prev_orders = slice_data(
    fact_all, orders_all, prev_start, prev_end,
    sel_markets, sel_categories, sel_segments, sel_countries,
)

now = kpis(fact, orders)
before = kpis(prev_fact, prev_orders)

# ---------------------------------------------------------------------------
# 8. Header + KPI cards
# ---------------------------------------------------------------------------

st.title("Executive BI Dashboard")
st.caption(
    f"Online Retail II · {start:%d %b %Y} → {end:%d %b %Y} · "
    f"{len(sel_markets)} market(s) · {len(sel_categories)} category(ies) · "
    f"vs previous {period_days} days"
)

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Revenue", money(now["revenue"]), pct_delta(now["revenue"], before["revenue"]))
k2.metric("Orders", count(now["orders"]), pct_delta(now["orders"], before["orders"]))
k3.metric("Units sold", count(now["units"]), pct_delta(now["units"], before["units"]))
k4.metric("Avg order value", money(now["aov"]), pct_delta(now["aov"], before["aov"]))
k5.metric(
    "Active customers", count(now["customers"]),
    pct_delta(now["customers"], before["customers"]),
)

st.divider()

# ---------------------------------------------------------------------------
# 9. Automated insights
# ---------------------------------------------------------------------------

st.subheader("Automated insights")
insights = build_insights(fact, orders, prev_fact, prev_orders)
if insights:
    cols = st.columns(min(len(insights), 2))
    for i, (level, text) in enumerate(insights):
        with cols[i % len(cols)]:
            getattr(st, level)(text)
else:
    st.info("Not enough history in this window to generate insights yet.")

# ---------------------------------------------------------------------------
# 10. Tabs
# ---------------------------------------------------------------------------

tab_overview, tab_trends, tab_compare, tab_drill, tab_score, tab_data = st.tabs(
    ["Overview", "Trends", "Compare & relate", "Drill-down", "Scorecard", "Data & export"]
)

with tab_overview:
    left, right = st.columns([1.15, 1])
    with left:
        st.plotly_chart(fig_trend(fact), width="stretch", theme=None, key="trend_main")
    with right:
        st.plotly_chart(fig_category_bar(fact), width="stretch", theme=None, key="cat_main")

    c1, c2, c3 = st.columns(3)
    c1.metric("Countries selling", f"{now['countries']:,}")
    c2.metric("Units per order", f"{now['units_per_order']:.1f}")
    c3.metric(
        "Revenue per line item",
        money(now["revenue"] / max(fact["line_items"].sum(), 1)),
    )

with tab_trends:
    st.plotly_chart(fig_heatmap(fact), width="stretch", theme=None, key="heat")
    a, b = st.columns([1.4, 1])
    with a:
        st.plotly_chart(fig_trend(fact), width="stretch", theme=None, key="trend_tab")
    with b:
        st.plotly_chart(fig_segment_donut(fact), width="stretch", theme=None, key="donut")

with tab_compare:
    a, b = st.columns(2)
    with a:
        st.plotly_chart(fig_country_bar(fact), width="stretch", theme=None, key="country_bar")
    with b:
        st.plotly_chart(fig_scatter(fact, orders), width="stretch", theme=None, key="scatter")
    st.plotly_chart(fig_category_bar(fact), width="stretch", theme=None, key="cat_compare")

with tab_drill:
    a, b = st.columns([1, 1.15])
    with a:
        st.plotly_chart(fig_sunburst(fact), width="stretch", theme=None, key="sunburst")
    with b:
        st.plotly_chart(fig_category_mix(fact), width="stretch", theme=None, key="mix")
    st.markdown("**Market × category revenue** (GBP)")
    pivot = fact.pivot_table(
        index="market", columns="category", values="revenue", aggfunc="sum"
    ).fillna(0)
    st.dataframe(
        pivot.style.format("£{:,.0f}"),
        width="stretch",
    )

with tab_score:
    st.markdown("**Branch-style scorecard** - one row per market, with share and trend")
    monthly = (
        fact.assign(month=fact["date"].dt.strftime("%Y-%m"))
        .groupby(["market", "month"])["revenue"].sum()
        .unstack(fill_value=0)
    )
    prev_by_market = prev_fact.groupby("market")["revenue"].sum()
    cur_by_market = fact.groupby("market")["revenue"].sum()
    orders_by_market = orders.groupby("market").size()

    scorecard = pd.DataFrame(
        {
            "Market": cur_by_market.index,
            "Revenue": cur_by_market.values / 1_000_000,
            "Share %": cur_by_market.values / cur_by_market.sum() * 100,
            "Orders": [orders_by_market.get(m, 0) for m in cur_by_market.index],
            "Avg order value": [
                cur_by_market[m] / orders_by_market.get(m, 1) for m in cur_by_market.index
            ],
            "Growth %": [
                (growth(cur_by_market[m], prev_by_market.get(m, 0)) or float("nan"))
                for m in cur_by_market.index
            ],
            "Monthly trend": [
                monthly.loc[m].tolist() if m in monthly.index else [] for m in cur_by_market.index
            ],
        }
    ).sort_values("Revenue", ascending=False)

    st.dataframe(
        scorecard,
        hide_index=True,
        width="stretch",
        column_config={
            "Revenue": st.column_config.ProgressColumn(
                "Revenue",
                format="£%.2fM",
                min_value=0.0,
                max_value=float(scorecard["Revenue"].max()),
            ),
            "Share %": st.column_config.NumberColumn("Share", format="%.1f%%"),
            "Orders": st.column_config.NumberColumn("Orders", format="%d"),
            "Avg order value": st.column_config.NumberColumn("AOV", format="£%.0f"),
            "Growth %": st.column_config.NumberColumn("Growth vs prev.", format="%+.1f%%"),
            "Monthly trend": st.column_config.LineChartColumn("Monthly trend"),
        },
    )

with tab_data:
    st.markdown("**Filtered dataset** - exactly the rows behind every number above")
    st.dataframe(
        fact,
        hide_index=True,
        width="stretch",
        height=380,
        column_config={
            "date": st.column_config.DateColumn("Date", format="YYYY-MM-DD"),
            "revenue": st.column_config.NumberColumn("Revenue", format="£%.2f"),
            "units": st.column_config.NumberColumn("Units", format="%d"),
            "line_items": st.column_config.NumberColumn("Line items", format="%d"),
        },
    )
    st.download_button(
        "Download filtered data as CSV",
        data=fact.to_csv(index=False).encode("utf-8"),
        file_name=f"retail_filtered_{start:%Y%m%d}_{end:%Y%m%d}.csv",
        mime="text/csv",
    )

st.divider()
st.caption(
    "Data: Chen, D. (2012). Online Retail II [Dataset]. UCI Machine Learning Repository. "
    "https://doi.org/10.24432/C5CG6D — licensed CC BY 4.0. "
    "Categories and customer segments are derived in scripts/prepare_data.py."
)

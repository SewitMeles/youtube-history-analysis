"""
Visualisierungen – YouTube Watch History
=========================================
Dieses Skript liest die klassifizierten Videodaten und erstellt interaktive
Charts mit Plotly.

Charts:
  1. Donut-Chart: Top 5 YouTube-Kategorien
  2. Facetten-Balkendiagramm: Top 5 Kanäle je Top-3-Kategorie

Input:  video_categories.csv   (Output aus classification.py)
        watch_history_clean.csv (Output aus data-analysis.py)
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ── Daten laden & aggregieren ─────────────────────────────────────────────────
categories_df = pd.read_csv("video_categories.csv")

counts     = categories_df["yt_category"].value_counts()
top5       = counts.head(5)
sonstiges  = counts.iloc[5:].sum()
total      = counts.sum()

labels = list(top5.index) + ["Sonstiges"]
values = list(top5.values) + [sonstiges]

# ── Farben ────────────────────────────────────────────────────────────────────
# Slots 1–5 aus der validierten Palette; Sonstiges → neutrales Grau (kein echter Wert)
COLORS = ["#2a78d6", "#1baf7a", "#eda100", "#008300", "#4a3aa7", "#898781"]

# ── Chart ─────────────────────────────────────────────────────────────────────
fig = go.Figure(
    go.Pie(
        labels=labels,
        values=values,
        marker=dict(
            colors=COLORS,
            line=dict(color="#fcfcfb", width=2),  # 2px Lücke zwischen Segmenten
        ),
        hole=0.62,
        textinfo="percent",                        # nur Prozentzahl, kein Label auf jedem Segment
        textposition="outside",
        textfont=dict(
            size=13,
            color="#52514e",
            family="system-ui, -apple-system, sans-serif",
        ),
        hovertemplate=(
            "<b>%{label}</b><br>"
            "Videos: %{value:,}<br>"
            "Anteil: %{percent}<extra></extra>"
        ),
        sort=False,
        automargin=True,
        pull=[0.04] + [0] * 5,                    # erstes Segment (größtes) leicht herausgezogen
    )
)

# Mitte: Gesamtzahl als Hero-Zahl
fig.add_annotation(
    text=f"<b>{total:,}</b><br><span style='font-size:12px;color:#898781'>Videos</span>",
    x=0.5, y=0.5,
    xanchor="center", yanchor="middle",
    showarrow=False,
    font=dict(size=22, color="#0b0b0b", family="system-ui, -apple-system, sans-serif"),
)

fig.update_layout(
    title=dict(
        text="YouTube-Kategorien auf einen Blick",
        subtitle=dict(
            text="Top 5 Kategorien · Rest als Sonstiges zusammengefasst",
            font=dict(size=13, color="#52514e"),
        ),
        font=dict(size=18, family="system-ui, -apple-system, sans-serif", color="#0b0b0b"),
        x=0.5,
        xanchor="center",
        y=0.97,
    ),
    paper_bgcolor="#fcfcfb",
    plot_bgcolor="#fcfcfb",
    font=dict(
        color="#0b0b0b",
        family="system-ui, -apple-system, sans-serif",
    ),
    legend=dict(
        orientation="v",
        x=1.02,
        y=0.5,
        yanchor="middle",
        font=dict(size=13, color="#52514e"),
        bgcolor="rgba(0,0,0,0)",
        itemsizing="constant",
        traceorder="normal",
    ),
    margin=dict(t=80, b=40, l=40, r=160),
    width=700,
    height=480,
)

fig.update_traces(
    outsidetextfont=dict(color="#52514e", size=12)
)

fig.show(config={"displayModeBar": False})  # Plotly-Toolbar ausblenden


# ══════════════════════════════════════════════════════════════════════════════
# Chart 2 – Top 5 Kanäle je Top-3-Kategorie
# ══════════════════════════════════════════════════════════════════════════════

# ── Daten laden & mergen (Boilerplate) ───────────────────────────────────────
history_df    = pd.read_csv("watch_history_clean.csv")
categories_df = pd.read_csv("video_categories.csv")
merged        = pd.merge(history_df, categories_df, on="video_id", how="left")

# ── TODO · Aggregation (Kapitel 2: groupby) ──────────────────────────────────
# Ziel: Ein DataFrame mit den Top-5-Kanälen für jede der Top-3-Kategorien.
#
# Schritte:
#   1. Nach "yt_category" + "channel" gruppieren und Videos zählen
#      → .groupby([...])["video_id"].count().reset_index()
#   2. Ergebnisspalte "video_id" in "count" umbenennen
#   3. Top-3-Kategorien ermitteln (kennst du schon: value_counts + head)
#   4. Auf diese 3 Kategorien filtern (Kapitel 1: isin)
#   5. Pro Kategorie die 5 Kanäle mit den meisten Videos behalten
#      → .groupby("yt_category").apply(lambda x: x.nlargest(5, "count"))
#      → danach .reset_index(drop=True)
#
# Ergebnis: DataFrame `top5_per_cat` mit Spalten [yt_category, channel, count]

# top5_per_cat = ???   ← dein Code hier

# ── Chart (wird ausgeführt sobald top5_per_cat definiert ist) ────────────────
def build_channel_chart(top5_per_cat: pd.DataFrame) -> go.Figure:
    top3_cats  = top5_per_cat["yt_category"].unique()[:3]
    cat_colors = ["#2a78d6", "#1baf7a", "#eda100"]  # Slots 1–3

    fig2 = make_subplots(
        rows=1, cols=3,
        subplot_titles=list(top3_cats),
        horizontal_spacing=0.12,
    )

    for col_idx, (cat, color) in enumerate(zip(top3_cats, cat_colors), start=1):
        subset = (
            top5_per_cat[top5_per_cat["yt_category"] == cat]
            .sort_values("count", ascending=True)   # aufsteigend → größter Balken oben
        )

        fig2.add_trace(
            go.Bar(
                x=subset["count"],
                y=subset["channel"],
                orientation="h",
                marker=dict(color=color, line=dict(width=0)),
                text=subset["count"].apply(lambda v: f"{v:,}"),
                textposition="outside",
                textfont=dict(size=11, color="#52514e"),
                hovertemplate=(
                    "<b>%{y}</b><br>"
                    "Videos: %{x:,}<extra></extra>"
                ),
                showlegend=False,
            ),
            row=1, col=col_idx,
        )

        # Achsen pro Subplot
        fig2.update_xaxes(
            showgrid=True,
            gridcolor="#e1e0d9",
            gridwidth=1,
            zeroline=False,
            showline=False,
            tickfont=dict(size=10, color="#898781"),
            row=1, col=col_idx,
        )
        fig2.update_yaxes(
            showgrid=False,
            showline=False,
            tickfont=dict(size=11, color="#52514e"),
            row=1, col=col_idx,
        )

    fig2.update_layout(
        title=dict(
            text="Führende Kanäle je Kategorie",
            subtitle=dict(
                text="Top 5 Kanäle in den 3 meistgeschauten Kategorien",
                font=dict(size=13, color="#52514e"),
            ),
            font=dict(size=18, family="system-ui, -apple-system, sans-serif", color="#0b0b0b"),
            x=0.5,
            xanchor="center",
        ),
        paper_bgcolor="#fcfcfb",
        plot_bgcolor="#fcfcfb",
        font=dict(family="system-ui, -apple-system, sans-serif", color="#0b0b0b"),
        margin=dict(t=100, b=40, l=20, r=60),
        width=1000,
        height=420,
    )

    # Subplot-Titel einheitlich stylen
    for ann in fig2.layout.annotations:
        ann.font = dict(size=14, color="#0b0b0b",
                        family="system-ui, -apple-system, sans-serif")

    return fig2


# Einkommentieren sobald top5_per_cat fertig ist:
# fig2 = build_channel_chart(top5_per_cat)
# fig2.show(config={"displayModeBar": False})

#!/usr/bin/env python3
"""Interactive election dashboard — run with: streamlit run dashboard_app.py"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from election_data import (
    OTHER_LABEL,
    OPPOSITION_KEYS,
    PARTIES,
    area_label_for_marz,
    area_summary_table,
    filter_marz,
    list_marz,
    load_precincts,
    marz_summary_table,
    marz_total_summary,
    YEREVAN_MARZ,
)

CIVIL_SHORT = "ՔՊ"
CIVIL_FULL = PARTIES["civil"]["name"]
WINNER_LABEL = "Առավելություն"
VOTES_LABEL = "քվե"
ALL_AREAS_LABEL = "Բոլորը"

st.set_page_config(
    page_title="ՀՀ ԱԺ ընտրությունների վերլուծություն",
    page_icon="🗳️",
    layout="wide",
)

PARTY_KEYS = list(PARTIES.keys())
PARTY_COLORS = {
    PARTIES["civil"]["name"]: "#599CE7",
    PARTIES["strong"]["name"]: "#E85D5D",
    PARTIES["hayastan"]["name"]: "#E8A838",
    PARTIES["prosperous"]["name"]: "#8888A8",
    OTHER_LABEL: "#E85D5D",
}


@st.cache_data
def load_all_precincts():
    return load_precincts()


def current_row(areas_df, total_row, selected_area: str, all_label: str) -> dict:
    if selected_area == all_label:
        row = total_row.copy()
        row["district"] = all_label
        return row
    return areas_df[areas_df["district"] == selected_area].iloc[0].to_dict()


def apply_chart_formatting(fig: go.Figure, show_shares: bool) -> go.Figure:
    if not show_shares:
        fig.update_layout(yaxis=dict(tickformat=",d"))
    for trace in fig.data:
        party_name = trace.name or ""
        if show_shares:
            trace.hovertemplate = (
                f"<b>{party_name}</b><br>%{{x}}<br>%{{y:.1f}}%<extra></extra>"
            )
        else:
            trace.hovertemplate = (
                f"<b>{party_name}</b><br>%{{x}}<br>%{{y:,.0f}} {VOTES_LABEL}<extra></extra>"
            )
    return fig


def civic_vs_opposition_chart(areas_df: pd.DataFrame, show_shares: bool) -> go.Figure:
    y_civil = "civil_share" if show_shares else "civil"
    y_other = "other_share" if show_shares else "other_all"
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name=CIVIL_FULL,
            x=areas_df["district"],
            y=areas_df[y_civil],
            marker_color=PARTY_COLORS[PARTIES["civil"]["name"]],
        )
    )
    fig.add_trace(
        go.Bar(
            name=OTHER_LABEL,
            x=areas_df["district"],
            y=areas_df[y_other],
            marker_color=PARTY_COLORS[OTHER_LABEL],
        )
    )
    layout_kwargs = dict(
        barmode="stack" if show_shares else "group",
        height=460,
        legend=dict(orientation="h", y=-0.18),
        yaxis_title="Տոկոս (%)" if show_shares else VOTES_LABEL,
        margin=dict(b=80),
    )
    if show_shares:
        layout_kwargs["yaxis"] = dict(range=[0, 100])
    fig.update_layout(**layout_kwargs)
    return apply_chart_formatting(fig, show_shares)


def top4_chart(areas_df: pd.DataFrame, show_shares: bool, area_label: str) -> go.Figure:
    long_rows = []
    for _, row in areas_df.iterrows():
        for key in PARTY_KEYS:
            long_rows.append(
                {
                    area_label: row["district"],
                    "Կուսակցություն": PARTIES[key]["name"],
                    "Արժեք": row[f"{key}_share"] if show_shares else row[f"{key}_votes"],
                }
            )
    long_df = pd.DataFrame(long_rows)
    fig = px.bar(
        long_df,
        x=area_label,
        y="Արժեք",
        color="Կուսակցություն",
        barmode="group",
        color_discrete_map=PARTY_COLORS,
        labels={"Արժեք": "Տոկոս (%)" if show_shares else VOTES_LABEL},
    )
    fig.update_layout(height=420, legend=dict(orientation="h", y=-0.25), margin=dict(b=80))
    return apply_chart_formatting(fig, show_shares)


def civic_display_table(areas_df: pd.DataFrame, area_label: str, show_shares: bool) -> pd.DataFrame:
    table = areas_df[["district", "voters", "civil", "other_all", "civil_share", "other_share"]].copy()
    table["winner_col"] = table.apply(
        lambda r: CIVIL_SHORT if r["civil"] > r["other_all"] else OTHER_LABEL,
        axis=1,
    )
    if show_shares:
        display = table[["district", "voters", "civil_share", "other_share", "winner_col"]].copy()
        display.columns = [area_label, "Ընտրող", f"{CIVIL_SHORT} %", f"{OTHER_LABEL} %", WINNER_LABEL]
    else:
        display = table[["district", "voters", "civil", "other_all", "winner_col"]].copy()
        display.columns = [area_label, "Ընտրող", CIVIL_SHORT, OTHER_LABEL, WINNER_LABEL]
    return display


def marz_display_table(marz_df: pd.DataFrame, show_shares: bool) -> pd.DataFrame:
    table = marz_df[["district", "voters", "civil", "other_all", "civil_share", "other_share"]].copy()
    table["winner_col"] = table.apply(
        lambda r: CIVIL_SHORT if r["civil"] > r["other_all"] else OTHER_LABEL,
        axis=1,
    )
    if show_shares:
        display = table[["district", "voters", "civil_share", "other_share", "winner_col"]].copy()
        display.columns = ["Մարզ", "Ընտրող", f"{CIVIL_SHORT} %", f"{OTHER_LABEL} %", WINNER_LABEL]
    else:
        display = table[["district", "voters", "civil", "other_all", "winner_col"]].copy()
        display.columns = ["Մարզ", "Ընտրող", CIVIL_SHORT, OTHER_LABEL, WINNER_LABEL]
    return display


def top4_display_table(areas_df: pd.DataFrame, area_label: str, show_shares: bool) -> pd.DataFrame:
    summary = areas_df[
        ["district", "voters"] + [f"{k}_votes" for k in PARTY_KEYS] + [f"{k}_share" for k in PARTY_KEYS]
    ].copy()
    if show_shares:
        display = summary[["district", "voters"] + [f"{k}_share" for k in PARTY_KEYS]]
        display.columns = [area_label, "Ընտրող"] + [f"{PARTIES[k]['name']} %" for k in PARTY_KEYS]
    else:
        display = summary[["district", "voters"] + [f"{k}_votes" for k in PARTY_KEYS]]
        display.columns = [area_label, "Ընտրող"] + [PARTIES[k]["name"] for k in PARTY_KEYS]
    return display


precincts_all = load_all_precincts()
marz_options = list_marz(precincts_all)
marz_df = marz_summary_table(precincts_all)

st.title("ՀՀ ԱԺ ընտրությունների վերլուծություն")
st.caption("2026 թ. հունիսի 7-ի խորհրդարանական ընտրություններ · նախնական արդյունքներ")

ctrl1, ctrl2, ctrl3 = st.columns([2, 2, 1])
with ctrl1:
    selected_marz = st.selectbox(
        "Մարզ",
        marz_options,
        index=marz_options.index(YEREVAN_MARZ),
    )
with ctrl2:
    precincts_marz = filter_marz(precincts_all, selected_marz)
    areas_df = area_summary_table(precincts_marz)
    total_row = marz_total_summary(precincts_marz)
    all_label = ALL_AREAS_LABEL
    area_label = area_label_for_marz(selected_marz)
    area_options = [ALL_AREAS_LABEL] + areas_df["district"].tolist()
    selected_area = st.selectbox(area_label, area_options, index=0)
with ctrl3:
    show_shares = st.toggle("Ցույց տալ տոկոսներով", value=False)

current = current_row(areas_df, total_row, selected_area, all_label)
winner = CIVIL_SHORT if current["civil"] > current["other_all"] else OTHER_LABEL
areas_heading = "Բոլոր շրջաններ" if area_label == "Շրջան" else "Բոլոր համայնքներ"
selected_heading = "Ընտրված շրջան" if area_label == "Շրջան" else "Ընտրված համայնք"

civil_val = current["civil_share"] if show_shares else current["civil"]
other_val = current["other_share"] if show_shares else current["other_all"]

tab_civil, tab_parties = st.tabs(
    [f"{CIVIL_SHORT} vs {OTHER_LABEL}", "4 կուսակցություն (≥4%)"]
)

with tab_civil:
    st.caption(f"{current['district']} · {current['voters']:,} ընտրող")

    h1, h2, h3 = st.columns(3)
    h1.metric(CIVIL_SHORT, f"{civil_val}%" if show_shares else f"{civil_val:,}", help=CIVIL_FULL)
    h2.metric(OTHER_LABEL, f"{other_val}%" if show_shares else f"{other_val:,}")
    h3.metric(WINNER_LABEL, winner)

    st.plotly_chart(civic_vs_opposition_chart(areas_df, show_shares), width="stretch")

    with st.expander("Ընդդիմության բաժանում"):
        opp_cols = st.columns(len(OPPOSITION_KEYS))
        for col, key in zip(opp_cols, OPPOSITION_KEYS):
            name = PARTIES[key]["name"]
            value = current[f"{key}_share"] if show_shares else current[f"{key}_votes"]
            display = f"{value}%" if show_shares else f"{value:,}"
            col.metric(name, display)

    with st.expander(f"Ցույց տալ աղյուսակ · {areas_heading}"):
        st.dataframe(
            civic_display_table(areas_df, area_label, show_shares),
            width="stretch",
            hide_index=True,
        )

    with st.expander("Բոլոր մարզերի ամբողջական համեմատություն"):
        st.plotly_chart(civic_vs_opposition_chart(marz_df, show_shares), width="stretch")
        st.dataframe(marz_display_table(marz_df, show_shares), width="stretch", hide_index=True)

with tab_parties:
    st.caption(f"**{selected_heading}** · {current['district']}")

    party_cols = st.columns(4)
    for col, key in zip(party_cols, PARTY_KEYS):
        name = PARTIES[key]["name"]
        value = current[f"{key}_share"] if show_shares else current[f"{key}_votes"]
        display = f"{value}%" if show_shares else f"{value:,}"
        col.metric(name, display)

    st.plotly_chart(top4_chart(areas_df, show_shares, area_label), width="stretch")

    with st.expander(f"Ցույց տալ աղյուսակ · {areas_heading}"):
        st.dataframe(
            top4_display_table(areas_df, area_label, show_shares),
            width="stretch",
            hide_index=True,
        )

with st.expander("ℹ️ Ինչպես է հաշվարկվում"):
    st.markdown(
        """«Միասնական ընդդիմություն» ցուցանիշը պայմանական հաշվարկ է․ այն ներկայացնում է «Ուժեղ Հայաստան» դաշինքի, «Հայաստան» դաշինքի և «Բարգավաճ Հայաստան» կուսակցության արդյունքների հանրագումարը։

Համեմատության մեջ ներառված են միայն այն քաղաքական ուժերը, որոնք հաղթահարել են իրենց համար սահմանված ընտրական շեմը։ Շեմը չհաղթահարած ուժերը հաշվարկում ներառված չեն։"""
    )

import datetime
import networkx as nx
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="Oenologists & Winery Trajectories",
    page_icon="🍷",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- CUSTOM STYLING ---
st.markdown(
    """
    <style>
    .main {
        background-color: #FAF8F5;
    }
    h1, h2, h3 {
        color: #4A0E17;
        font-family: 'Georgia', serif;
    }
    div[data-testid="metric-container"] {
        background-color: #FFFFFF;
        border: 1px solid #E6DFD5;
        padding: 15px;
        border-radius: 8px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.03);
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# --- DATA LOADING ---
@st.cache_data
def load_data():
    careers = pd.read_csv("careers.csv")
    prizes = pd.read_csv("prizes.csv")

    current_year = datetime.datetime.now().year
    careers["Start_Year"] = pd.to_numeric(
        careers["Start_Year"], errors="coerce"
    ).fillna(current_year)
    careers["End_Year"] = pd.to_numeric(
        careers["End_Year"], errors="coerce"
    ).fillna(current_year)

    careers["Start_Date"] = pd.to_datetime(
        careers["Start_Year"].astype(int).astype(str) + "-01-01"
    )
    careers["End_Date"] = pd.to_datetime(
        careers["End_Year"].astype(int).astype(str) + "-12-31"
    )

    # Ensure optional columns exist so filters never crash
    if "Region" not in careers.columns:
        careers["Region"] = "Unknown"
    if "Role" not in careers.columns:
        careers["Role"] = "Winemaker"

    prizes["Year"] = pd.to_numeric(prizes["Year"], errors="coerce")
    prizes["Prize_Date"] = pd.to_datetime(
        prizes["Year"].dropna().astype(int).astype(str) + "-06-15"
    )
    return careers, prizes


# --- VISUALIZATION BUILDERS ---
def build_timeline_chart(fc, fp, selected_count):
    wine_palette = [
        "#6B1D2F",
        "#A63A50",
        "#D4A373",
        "#588157",
        "#3A5A40",
        "#BC6C25",
        "#283618",
        "#8C2F39",
    ]

    fig = px.timeline(
        fc,
        x_start="Start_Date",
        x_end="End_Date",
        y="Oenologist",
        color="Winery",
        color_discrete_sequence=wine_palette,
        hover_name="Winery",
        custom_data=["Role", "Region", "Start_Year", "End_Year"],
        title="Career Timelines & Major Awards",
    )

    fig.update_traces(
        marker_line_color="white",
        marker_line_width=1.5,
        opacity=0.9,
        hovertemplate=(
            "<b>%{hovertext}</b><br>"
            "Role: %{customdata[0]}<br>"
            "Region: %{customdata[1]}<br>"
            "Tenure: %{customdata[2]:.0f} – %{customdata[3]:.0f}<extra></extra>"
        ),
    )

    if not fp.empty:
        fig.add_trace(
            go.Scatter(
                x=fp["Prize_Date"],
                y=fp["Oenologist"],
                mode="markers",
                name="🏆 Award / Prize",
                marker=dict(
                    symbol="diamond",
                    size=13,
                    color="#FFD700",
                    line=dict(color="#4A0E17", width=1.5),
                ),
                customdata=fp[["Prize_Name", "Wine_Name", "Winery", "Year"]],
                hovertemplate=(
                    "<b>🏆 %{customdata[0]}</b><br>"
                    "Wine: %{customdata[1]}<br>"
                    "Winery: %{customdata[2]}<br>"
                    "Year: %{customdata[3]:.0f}<extra></extra>"
                ),
            )
        )

    fig.update_layout(
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FAF8F5",
        height=max(450, selected_count * 65),
        xaxis_title="",
        yaxis_title="",
        yaxis=dict(autorange="reversed", showgrid=True, gridcolor="#F0EBE1"),
        xaxis=dict(showgrid=True, gridcolor="#F0EBE1"),
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1
        ),
        margin=dict(l=20, r=20, t=80, b=20),
    )
    return fig


def build_network_chart(fc, fp):
    G = nx.Graph()

    prize_counts = (
        fp["Oenologist"].value_counts().to_dict() if not fp.empty else {}
    )

    for _, row in fc.iterrows():
        oeno = row["Oenologist"]
        winery = row["Winery"]
        region = row.get("Region", "Unknown")
        role = row.get("Role", "Winemaker")
        years = f"{int(row['Start_Year'])}–{int(row['End_Year'])}"

        if not G.has_node(oeno):
            G.add_node(
                oeno, node_type="Oenologist", prizes=prize_counts.get(oeno, 0)
            )

        if not G.has_node(winery):
            G.add_node(winery, node_type="Winery", region=region)

        G.add_edge(oeno, winery, label=f"{role} ({years})")

    if len(G.nodes) == 0:
        return None

    pos = nx.spring_layout(G, k=0.65, iterations=50, seed=42)

    edge_x, edge_y = [], []
    for edge in G.edges():
        x0, y0 = pos[edge[0]]
        x1, y1 = pos[edge[1]]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])

    edge_trace = go.Scatter(
        x=edge_x,
        y=edge_y,
        line=dict(width=1.5, color="#D6CCC2"),
        hoverinfo="none",
        mode="lines",
        showlegend=False,
    )

    oeno_x, oeno_y, oeno_text, oeno_hover, oeno_sizes = [], [], [], [], []
    winery_x, winery_y, winery_text, winery_hover = [], [], [], []

    for node, data in G.nodes(data=True):
        x, y = pos[node]
        connections = list(G.neighbors(node))

        if data["node_type"] == "Oenologist":
            oeno_x.append(x)
            oeno_y.append(y)
            oeno_text.append(node)
            prizes = data["prizes"]
            oeno_sizes.append(18 + (prizes * 4))
            oeno_hover.append(
                f"<b>🍷 {node}</b><br>"
                f"Wineries: {', '.join(connections)}<br>"
                f"Total Prizes: {prizes}"
            )
        else:
            winery_x.append(x)
            winery_y.append(y)
            winery_text.append(node)
            winery_hover.append(
                f"<b>🏛️ {node}</b><br>"
                f"Region: {data['region']}<br>"
                f"Oenologists: {', '.join(connections)}"
            )

    oeno_trace = go.Scatter(
        x=oeno_x,
        y=oeno_y,
        mode="markers+text",
        name="Oenologist (sized by prizes)",
        text=oeno_text,
        textposition="top center",
        textfont=dict(size=11, color="#4A0E17"),
        hovertext=oeno_hover,
        hoverinfo="text",
        marker=dict(
            size=oeno_sizes,
            color="#722F37",
            line=dict(width=2, color="#FFFFFF"),
        ),
    )

    winery_trace = go.Scatter(
        x=winery_x,
        y=winery_y,
        mode="markers+text",
        name="Winery",
        text=winery_text,
        textposition="bottom center",
        textfont=dict(size=10, color="#3A5A40"),
        hovertext=winery_hover,
        hoverinfo="text",
        marker=dict(
            symbol="diamond",
            size=16,
            color="#D4A373",
            line=dict(width=1.5, color="#4A0E17"),
        ),
    )

    fig = go.Figure(data=[edge_trace, oeno_trace, winery_trace])
    fig.update_layout(
        title="Oenologist & Winery Connection Network",
        showlegend=True,
        hovermode="closest",
        plot_bgcolor="#FAF8F5",
        paper_bgcolor="#FAF8F5",
        height=600,
        margin=dict(b=20, l=20, r=20, t=60),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1
        ),
    )
    return fig


# --- MAIN APP EXECUTION ---
try:
    df_careers, df_prizes = load_data()
except Exception as e:
    st.error(
        f"Could not load 'careers.csv' or 'prizes.csv'. Make sure both files are in the same folder as this script. Error: {e}"
    )
    st.stop()

# Sidebar Filters
st.sidebar.header("Filter Trajectories")

all_oenologists = sorted(df_careers["Oenologist"].dropna().unique())
selected_oenologists = st.sidebar.multiselect(
    "Select Oenologists",
    options=all_oenologists,
    default=all_oenologists,
)

all_regions = sorted(df_careers["Region"].dropna().unique())
selected_regions = st.sidebar.multiselect(
    "Select Wine Regions",
    options=all_regions,
    default=all_regions,
)

fc = df_careers[
    (df_careers["Oenologist"].isin(selected_oenologists))
    & (df_careers["Region"].isin(selected_regions))
]
fp = df_prizes[df_prizes["Oenologist"].isin(fc["Oenologist"].unique())]

# Header & KPIs
st.title("🍷 Oenologists: Winery Careers & Accolades")
st.markdown(
    "Explore the professional journeys of winemakers across estates, shared winery networks, and major awards."
)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Oenologists Shown", fc["Oenologist"].nunique())
col2.metric("Wineries Represented", fc["Winery"].nunique())
col3.metric("Total Prizes", len(fp))
col4.metric("Wine Regions", fc["Region"].nunique())

st.divider()

# Visualization Tabs
if fc.empty:
    st.warning("No data matches your current filter selection.")
else:
    view_tab1, view_tab2 = st.tabs(["📅 Career Timeline", "🕸️ Network Graph"])

    with view_tab1:
        timeline_fig = build_timeline_chart(fc, fp, len(selected_oenologists))
        st.plotly_chart(timeline_fig, use_container_width=True)

    with view_tab2:
        st.markdown(
            "Explore shared winery histories. **Burgundy circles** represent oenologists (sized by total prizes); **gold diamonds** represent wineries."
        )
        net_fig = build_network_chart(fc, fp)
        if net_fig:
            st.plotly_chart(net_fig, use_container_width=True)
        else:
            st.info("Not enough data to build network.")

# Detailed Tables
st.subheader("Detailed Career & Award Records")
data_tab1, data_tab2 = st.tabs(["🏛️ Winery Tenures", "🏆 Awards & Recognition"])

with data_tab1:
    display_careers = fc[
        ["Oenologist", "Winery", "Role", "Region", "Start_Year", "End_Year"]
    ].sort_values(by=["Oenologist", "Start_Year"], ascending=[True, False])
    st.dataframe(display_careers, use_container_width=True, hide_index=True)

with data_tab2:
    if not fp.empty:
        display_prizes = fp[
            ["Year", "Oenologist", "Prize_Name", "Wine_Name", "Winery"]
        ].sort_values(by="Year", ascending=False)
        st.dataframe(display_prizes, use_container_width=True, hide_index=True)
    else:
        st.info("No prizes recorded for the selected oenologists.")

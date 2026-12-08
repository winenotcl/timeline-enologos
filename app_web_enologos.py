import datetime
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Oenologists & Winery Trajectories", page_icon="🍷", layout="wide"
)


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

    prizes["Year"] = pd.to_numeric(prizes["Year"], errors="coerce")
    prizes["Prize_Date"] = pd.to_datetime(
        prizes["Year"].dropna().astype(int).astype(str) + "-06-15"
    )
    return careers, prizes


df_careers, df_prizes = load_data()

st.title("🍷 Oenologists: Winery Careers & Accolades")

all_oenologists = sorted(df_careers["Oenologist"].dropna().unique())
selected = st.multiselect(
    "Filter by Oenologist", options=all_oenologists, default=all_oenologists
)

fc = df_careers[df_careers["Oenologist"].isin(selected)]
fp = df_prizes[df_prizes["Oenologist"].isin(selected)]

if fc.empty:
    st.info("Select at least one oenologist above.")
else:
    fig = px.timeline(
        fc,
        x_start="Start_Date",
        x_end="End_Date",
        y="Oenologist",
        color="Winery",
        hover_data=["Role", "Region", "Start_Year", "End_Year"],
    )
    if not fp.empty:
        fig.add_trace(
            go.Scatter(
                x=fp["Prize_Date"],
                y=fp["Oenologist"],
                mode="markers",
                name="🏆 Prize",
                marker=dict(symbol="diamond", size=13, color="#FFD700"),
                hovertext=fp["Prize_Name"] + " (" + fp["Year"].astype(str) + ")",
            )
        )
    fig.update_layout(yaxis=dict(autorange="reversed"), height=450)
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Careers")
st.dataframe(fc, use_container_width=True, hide_index=True)

st.subheader("Prizes")
st.dataframe(fp, use_container_width=True, hide_index=True)
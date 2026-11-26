import streamlit as st
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LogNorm, Normalize
from matplotlib.ticker import FuncFormatter

st.set_page_config(page_title="Lab 7 | Maps", layout="wide")

INK = "#1F2A37"
SUBTLE = "#52606D"
OCEAN = "#EAF1F7"
HIGHLIGHT = "#D1495B"
NEUTRAL = "#D5DCE4"

plt.rcParams.update({
    "figure.dpi": 150,
    "font.size": 10,
    "text.color": INK,
    "axes.titlesize": 14,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.titlepad": 12,
})

# Equal-area projections keep country areas comparable; Mercator and Plate Carrée do not
projection_options = {
    "Plate Carrée (EPSG:4326)": "EPSG:4326",
    "Web Mercator (EPSG:3857)": "EPSG:3857",
    "Robinson": "ESRI:54030",
    "Equal Earth (EPSG:8857)": "EPSG:8857",
    "Mollweide (equal-area)": "ESRI:54009",
}
COLOR_SCHEMES = ["OrRd", "YlGn", "Blues", "Purples", "Greens"]


@st.cache_data
def load_data():
    gdf = gpd.read_file("ne_110m_admin_0_countries/ne_110m_admin_0_countries.shp")
    # The shapefile's column is POP_EST (upper case), so the lab sheet's lower-case check
    # would always fall through to random numbers. Use the real 2019 estimates instead.
    gdf["pop_est"] = gdf["POP_EST"]
    # Area must be measured in an equal-area CRS; dividing by .area in degrees (EPSG:4326)
    # inflates high-latitude countries and gives a meaningless unit.
    gdf["area_km2"] = gdf.to_crs("EPSG:6933").area / 1e6
    gdf["pop_density"] = gdf["pop_est"] / gdf["area_km2"]
    return gdf


gdf = load_data()
country_col = "name" if "name" in gdf.columns else "NAME"
# Antarctica has no population and stretches to infinity in Mercator; leave it off data maps
inhabited = gdf[gdf[country_col] != "Antarctica"].copy()


def clean_axes(ax):
    ax.set_xticks([])
    ax.set_yticks([])
    # geopandas labels axes with CRS units ("Geodetic latitude"); meaningless without ticks
    ax.set_xlabel("")
    ax.set_ylabel("")
    for spine in ax.spines.values():
        spine.set_visible(False)


def density_norm(series, use_log):
    positive = series[series > 0]
    if use_log:
        return LogNorm(vmin=positive.min(), vmax=positive.max())
    return Normalize(vmin=0, vmax=series.max())


def add_colorbar(fig, ax, cmap, norm, use_log):
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    cbar = fig.colorbar(sm, ax=ax, orientation="horizontal", fraction=0.04, pad=0.02, aspect=45)
    cbar.outline.set_visible(False)
    cbar.ax.tick_params(colors=SUBTLE, labelsize=8)
    # Plain numbers ("100") instead of matplotlib's default 10² notation on log scales
    cbar.ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}" if v >= 1 else f"{v:g}"))
    scale = "log scale" if use_log else "linear scale"
    cbar.set_label(f"People per km² ({scale})", color=SUBTLE, fontsize=9)


# ── Sidebar ──────────────────────────────────────────────────────────────────
st.sidebar.subheader("Choose a Map Type")
map_type = st.sidebar.radio("Select Map Type", [
    "Map Cosmetics",
    "Map Visual Hierarchy",
    "Choropleth Map",
    "Geo Projection",
])
st.sidebar.divider()
st.sidebar.caption(
    "Data: Natural Earth 1:110m admin-0 countries, population estimates (2019). "
    f"{len(gdf)} countries."
)

# ── Header ───────────────────────────────────────────────────────────────────
st.caption("TFB3133 DATA VISUALIZATION · LAB 7")
st.title("Interactive Map Visualization Examples")
st.markdown(
    f"<p style='color:{SUBTLE}; font-size:1.05rem; margin-top:-0.5rem'>"
    "Four ways to style and encode a world map: cosmetics, visual hierarchy, "
    "choropleth colour, and the projection underneath it all.</p>",
    unsafe_allow_html=True,
)

# ── 1. Map Cosmetics ─────────────────────────────────────────────────────────
if map_type == "Map Cosmetics":
    st.subheader("1. Map Cosmetics")
    c1, c2, c3, c4 = st.columns(4)
    land = c1.color_picker("Land", "#87CEEB")
    border = c2.color_picker("Borders", "#1F2A37")
    background = c3.color_picker("Background", "#D3D3D3")
    line_w = c4.slider("Border width", 0.1, 1.5, 0.5, step=0.1)

    fig, ax = plt.subplots(figsize=(11, 5.8))
    gdf.plot(ax=ax, color=land, edgecolor=border, linewidth=line_w)
    ax.set_title("Styled Map Example")
    ax.set_facecolor(background)
    fig.patch.set_facecolor(background)
    clean_axes(ax)
    fig.tight_layout()
    with st.container(border=True):
        st.pyplot(fig, clear_figure=True)
    st.caption(
        "Cosmetics change how the map feels, not what it says: land, border and background "
        "colours carry no data here. Keep borders thin so they frame countries without "
        "competing with them."
    )

# ── 2. Map Visual Hierarchy ──────────────────────────────────────────────────
elif map_type == "Map Visual Hierarchy":
    st.subheader("2. Map Visual Hierarchy")
    highlighted_countries = st.multiselect(
        "Select countries to highlight in red",
        sorted(gdf[country_col].unique()),
        default=["Brazil", "India", "China", "Australia", "South Africa", "Russia"],
    )
    show_labels = st.toggle("Label highlighted countries", value=True)

    gdf["color"] = gdf[country_col].apply(
        lambda x: HIGHLIGHT if x in highlighted_countries else NEUTRAL)
    fig, ax = plt.subplots(figsize=(11, 5.8))
    # Neutral countries get white borders so they recede; highlighted ones get a dark outline
    gdf.plot(color=gdf["color"], edgecolor="white", linewidth=0.4, ax=ax)
    gdf[gdf["color"] == HIGHLIGHT].plot(ax=ax, facecolor="none", edgecolor=INK, linewidth=0.6)
    if show_labels:
        for _, row in gdf[gdf["color"] == HIGHLIGHT].iterrows():
            pt = row.geometry.representative_point()
            ax.annotate(row[country_col], (pt.x, pt.y), ha="center", va="center",
                        fontsize=8, fontweight="bold", color="white",
                        bbox=dict(boxstyle="round,pad=0.25", fc=INK, ec="none", alpha=0.75))
    ax.set_title(f"{len(highlighted_countries)} selected countries highlighted in red")
    ax.set_facecolor(OCEAN)
    clean_axes(ax)
    fig.tight_layout()
    with st.container(border=True):
        st.pyplot(fig, clear_figure=True)
    st.caption(
        "Visual hierarchy: one saturated colour for the countries that matter and a pale, "
        "uniform grey for the rest, so the eye lands on the selection first."
    )

# ── 3. Choropleth Map ────────────────────────────────────────────────────────
elif map_type == "Choropleth Map":
    st.subheader("3. Choropleth Map")
    c1, c2 = st.columns([1, 2], vertical_alignment="bottom")
    color_choice = c1.selectbox("Choose Color Scheme", COLOR_SCHEMES, index=0)
    use_log_scale = c2.checkbox("Use Log Transformation", value=True)

    # A log colour scale (rather than log1p-transformed values) keeps the legend in real
    # people per km², so readers can still read actual densities off it.
    norm = density_norm(inhabited["pop_density"], use_log_scale)
    left, right = st.columns([3, 1.25], gap="medium")
    with left.container(border=True):
        fig, ax = plt.subplots(figsize=(11, 6.2))
        inhabited.plot(column="pop_density", cmap=color_choice, norm=norm,
                       edgecolor="white", linewidth=0.3, ax=ax)
        ax.set_title(f"Population Density by Country (Color Scheme: {color_choice})")
        ax.set_facecolor(OCEAN)
        clean_axes(ax)
        add_colorbar(fig, ax, color_choice, norm, use_log_scale)
        fig.tight_layout()
        st.pyplot(fig, clear_figure=True)
    with right.container(border=True):
        st.markdown("**Most densely populated**")
        top = (inhabited.nlargest(8, "pop_density")[[country_col, "pop_density"]]
               .rename(columns={country_col: "Country", "pop_density": "per km²"}))
        st.dataframe(top, hide_index=True, width="stretch",
                     column_config={"per km²": st.column_config.NumberColumn(format="%.0f", width="small")})
        st.caption("People per km², 2019 estimates.")
    st.caption(
        "Densities range from almost zero (Greenland) to about 1,200 people per km² "
        "(Bangladesh). On a linear scale a few "
        "countries take the darkest colour and almost everything else looks the same; the log "
        "scale spreads the colours so differences across the whole range stay visible."
    )

# ── 4. Geo Projection ────────────────────────────────────────────────────────
elif map_type == "Geo Projection":
    st.subheader("4. Geo Projection")
    c1, c2, c3 = st.columns([1.6, 1, 2], vertical_alignment="bottom")
    proj_choice = c1.selectbox("Select a Projection", list(projection_options.keys()), index=2)
    color_choice = c2.selectbox("Choose Color Scheme", COLOR_SCHEMES, index=0)
    use_log_scale = c3.checkbox("Use Log Transformation for Population Density", value=True)

    gdf_proj = inhabited.to_crs(projection_options[proj_choice])
    norm = density_norm(inhabited["pop_density"], use_log_scale)
    fig, ax = plt.subplots(figsize=(11, 6.2))
    gdf_proj.plot(column="pop_density", cmap=color_choice, norm=norm,
                  edgecolor="white", linewidth=0.3, ax=ax)
    ax.set_title(f"Map in {proj_choice} Projection")
    ax.set_facecolor(OCEAN)
    clean_axes(ax)
    add_colorbar(fig, ax, color_choice, norm, use_log_scale)
    fig.tight_layout()
    with st.container(border=True):
        st.pyplot(fig, clear_figure=True)

    notes = {
        "Plate Carrée (EPSG:4326)": "Longitude and latitude drawn as a square grid. Simple, but "
                                    "shapes stretch sideways towards the poles.",
        "Web Mercator (EPSG:3857)": "Preserves local shapes and angles (good for navigation) but "
                                    "hugely inflates high latitudes: Greenland looks as big as Africa.",
        "Robinson": "A compromise projection: neither area nor shape is exact, but overall "
                    "distortion is low, so it looks natural for world maps.",
        "Equal Earth (EPSG:8857)": "Equal-area, so country sizes are comparable. A good default "
                                   "for choropleths, where area otherwise biases attention.",
        "Mollweide (equal-area)": "Equal-area ellipse. Areas are true, but shapes near the edges "
                                  "are sheared.",
    }
    st.info(notes[proj_choice])

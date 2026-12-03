import gzip
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Airbnb | Data Analytics", page_icon="🏙️", layout="wide")

DATA_PATH = Path(__file__).parent / "data" / "Airbnb_Open_Data.csv.gz"

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');
html,body,[class*="css"]{font-family:'DM Sans',sans-serif}
.stApp{background:#f5f7fb}.block-container{padding-top:1.5rem;max-width:1500px}
.hero{padding:28px 30px;border-radius:20px;background:linear-gradient(115deg,#111827,#243b53 55%,#256d85);color:white;margin-bottom:20px}
.hero h1{font-family:'Manrope',sans-serif;font-size:34px;font-weight:800;margin:0 0 8px}
.hero p{color:#dbeafe;font-size:14px;margin:0}.eyebrow{text-transform:uppercase;letter-spacing:2px;font-size:11px;color:#a5f3fc;font-weight:700;margin-bottom:9px}
.metric{background:white;border:1px solid #e8edf4;border-radius:15px;padding:17px 18px;box-shadow:0 3px 14px #0f172a09;min-height:105px}
.metric-label{font-size:12px;color:#64748b;font-weight:600;margin-bottom:8px}
.metric-value{font-family:'Manrope',sans-serif;font-size:25px;color:#0f172a;font-weight:800}
.metric-note{font-size:11px;color:#94a3b8;margin-top:4px}
.section-title{font-family:'Manrope',sans-serif;font-size:21px;font-weight:800;color:#172033;margin:10px 0 2px}
.section-sub{color:#64748b;font-size:12px;margin-bottom:14px}
div[data-testid="stPlotlyChart"]{background:white;border:1px solid #e8edf4;border-radius:14px;padding:8px}
.sidebar-note{background:#eef6ff;border-radius:12px;padding:12px;font-size:12px;color:#334155}
footer{visibility:hidden}
</style>
""", unsafe_allow_html=True)

@st.cache_data(show_spinner="Preparing Airbnb data…")
def load_data():
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_PATH}")
    with gzip.open(DATA_PATH, "rt", encoding="utf-8", errors="replace") as f:
        data = pd.read_csv(f, low_memory=False)

    # Cleaning steps adapted from the original notebook's data-cleaning cells.
    data = data.rename(columns={
        "id":"ID","NAME":"Name","host id":"Host_id",
        "host_identity_verified":"Host_Identity_Verified","host name":"Host_Name",
        "neighbourhood group":"Neighbourhood_group","country code":"Country_code",
        "room type":"Room_type","Construction year":"Construction_year",
        "service fee":"Service_fee","minimum nights":"Minimum_nights",
        "number of reviews":"No_of_reviews","last review":"Last_review",
        "review rate number":"Ratings",
        "calculated host listings count":"calculated_host_listings_count",
        "availability 365":"availability_365"
    })
    data = data.drop_duplicates(subset="ID", keep="first")
    data["Host_Identity_Verified"] = data["Host_Identity_Verified"].fillna("unconfirmed")
    data["Host_Name"] = data["Host_Name"].fillna("Unknown Host").astype(str).str.strip().str.title()
    data["Neighbourhood_group"] = data["Neighbourhood_group"].replace({"brookln":"Brooklyn","manhatan":"Manhattan"})
    data = data.dropna(subset=["Neighbourhood_group"])
    data["neighbourhood"] = data["neighbourhood"].fillna("Unknown")
    data["Country_code"] = data["Country_code"].fillna("US")
    data["instant_bookable"] = data["instant_bookable"].fillna(False).astype(str).str.lower().isin(["true","1","yes"])
    data["cancellation_policy"] = data["cancellation_policy"].fillna("Not_Mentioned")
    data["Construction_year"] = pd.to_numeric(data["Construction_year"], errors="coerce").fillna(2014).astype("int64")
    for col in ["price","Service_fee"]:
        data[col] = data[col].astype(str).str.replace(r"[$,]","",regex=True).str.strip()
        data[col] = pd.to_numeric(data[col].replace({"":np.nan,"nan":np.nan}), errors="coerce")
    data = data.dropna(subset=["price"])
    data["Minimum_nights"] = pd.to_numeric(data["Minimum_nights"],errors="coerce").fillna(1)
    data["Minimum_nights"] = data["Minimum_nights"].astype(str).str.replace("-","",regex=False)
    data["Minimum_nights"] = pd.to_numeric(data["Minimum_nights"],errors="coerce").fillna(1).astype("int64")
    data["No_of_reviews"] = pd.to_numeric(data["No_of_reviews"],errors="coerce").fillna(0)
    data["Last_review"] = pd.to_datetime(data["Last_review"],errors="coerce")
    data = data.drop(columns=["reviews per month"], errors="ignore")
    data["Ratings"] = pd.to_numeric(data["Ratings"],errors="coerce")
    data["calculated_host_listings_count"] = pd.to_numeric(data["calculated_host_listings_count"],errors="coerce")
    host_counts = data["Host_Name"].value_counts()
    data["calculated_host_listings_count"] = data["calculated_host_listings_count"].fillna(data["Host_Name"].map(host_counts)).fillna(1)
    data["availability_365"] = pd.to_numeric(data["availability_365"],errors="coerce").fillna(0)
    data["last_review_month"] = data["Last_review"].dt.month
    data["last_review_year"] = data["Last_review"].dt.year
    data["availability_category"] = pd.cut(data["availability_365"],[-1,60,180,365],
        labels=["Low (0–60 days)","Moderate (61–180 days)","High (181–365 days)"])
    return data

try:
    df = load_data()
except Exception as err:
    st.error(f"Dataset loading failed: {err}")
    st.stop()

st.sidebar.markdown("## 🎛️ Dashboard controls")
st.sidebar.caption("The Airbnb dataset is preloaded. No upload is needed.")
groups = sorted(df["Neighbourhood_group"].dropna().unique())
rooms = sorted(df["Room_type"].dropna().unique())
selected_groups = st.sidebar.multiselect("Neighbourhood group",groups,default=groups)
selected_rooms = st.sidebar.multiselect("Room type",rooms,default=rooms)
lo = max(0,int(df["price"].quantile(.01)))
hi = max(lo+1,int(df["price"].quantile(.99)))
price_range = st.sidebar.slider("Price range ($)",lo,hi,(lo,hi))
bookable = st.sidebar.selectbox("Instant bookable",["All","Yes","No"])
st.sidebar.markdown("---")
st.sidebar.markdown(f'<div class="sidebar-note"><b>Dataset:</b> Airbnb Open Data<br><b>Source rows:</b> {len(df):,}<br><b>Loaded automatically</b></div>',unsafe_allow_html=True)

data = df[df["Neighbourhood_group"].isin(selected_groups)&df["Room_type"].isin(selected_rooms)&df["price"].between(*price_range)].copy()
if bookable=="Yes": data=data[data["instant_bookable"]]
elif bookable=="No": data=data[~data["instant_bookable"]]

st.markdown("""<div class="hero"><div class="eyebrow">Data analytics portfolio project</div>
<h1>Airbnb Market Intelligence</h1>
<p>Explore listing distribution, pricing patterns, host activity, availability and guest review signals across New York City.</p></div>""",unsafe_allow_html=True)
if data.empty:
    st.warning("No listings match these filters. Widen your filters.")
    st.stop()

def metric(label,value,note):
    st.markdown(f'<div class="metric"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>',unsafe_allow_html=True)
cols=st.columns(5)
with cols[0]: metric("LISTINGS",f"{len(data):,}","After filters")
with cols[1]: metric("AVG. PRICE",f"${data.price.mean():,.0f}","Mean nightly price")
with cols[2]: metric("MEDIAN PRICE",f"${data.price.median():,.0f}","Median nightly price")
with cols[3]: metric("AVG. RATING",f"{data.Ratings.mean():.2f}" if data.Ratings.notna().any() else "N/A","Out of 5")
with cols[4]: metric("TOTAL REVIEWS",f"{data.No_of_reviews.sum():,.0f}","Review count")

tabs=st.tabs(["📊 Overview","💵 Pricing","📍 Neighbourhoods","🏠 Listings","🧑‍💼 Hosts","📅 Availability","⭐ Reviews","🔎 Data explorer"])
def chart(fig):
    fig.update_layout(template="plotly_white",margin=dict(l=15,r=15,t=55,b=15),font=dict(family="DM Sans"))
    st.plotly_chart(fig,use_container_width=True,config={"displaylogo":False,"scrollZoom":True})

with tabs[0]:
    st.markdown('<div class="section-title">Market overview</div><div class="section-sub">A high-level view of the filtered listing market.</div>',unsafe_allow_html=True)
    a,b=st.columns(2)
    with a:
        x=data["Neighbourhood_group"].value_counts().rename_axis("Neighbourhood group").reset_index(name="Listings")
        chart(px.bar(x,x="Neighbourhood group",y="Listings",color="Neighbourhood group",title="Listings by neighbourhood group",text_auto=True))
    with b:
        x=data["Room_type"].value_counts().rename_axis("Room type").reset_index(name="Listings")
        chart(px.pie(x,names="Room type",values="Listings",hole=.58,title="Room type mix"))
    a,b=st.columns(2)
    with a: chart(px.histogram(data,x="price",color="Room_type",nbins=45,marginal="box",title="Nightly price distribution"))
    with b:
        sample=data.sample(min(4500,len(data)),random_state=42)
        chart(px.scatter(sample,x="No_of_reviews",y="Ratings",color="Room_type",size="calculated_host_listings_count",
                         hover_data=["Name","Neighbourhood_group"],title="Guest ratings vs review volume",opacity=.65))

with tabs[1]:
    st.markdown('<div class="section-title">Pricing analysis</div><div class="section-sub">Compare price levels across room types and neighbourhoods.</div>',unsafe_allow_html=True)
    a,b=st.columns(2)
    with a:
        x=data.groupby("Room_type",as_index=False).price.median().sort_values("price",ascending=False)
        chart(px.bar(x,x="Room_type",y="price",color="Room_type",title="Median price by room type",text_auto=".0f"))
    with b: chart(px.box(data,x="Room_type",y="price",color="Room_type",points="outliers",title="Price spread by room type"))
    x=data.groupby("neighbourhood",as_index=False).price.mean().sort_values("price",ascending=False).head(12)
    chart(px.bar(x.sort_values("price"),x="price",y="neighbourhood",orientation="h",color="price",title="12 highest average-price neighbourhoods",color_continuous_scale="Teal"))

with tabs[2]:
    st.markdown('<div class="section-title">Neighbourhood intelligence</div><div class="section-sub">Listing density and price differences across New York City.</div>',unsafe_allow_html=True)
    a,b=st.columns(2)
    with a:
        x=data.neighbourhood.value_counts().head(15).rename_axis("Neighbourhood").reset_index(name="Listings")
        chart(px.bar(x.sort_values("Listings"),x="Listings",y="Neighbourhood",orientation="h",color="Listings",title="Top 15 neighbourhoods by listing count"))
    with b:
        x=data.groupby("Neighbourhood_group",as_index=False).price.mean()
        chart(px.bar(x,x="Neighbourhood_group",y="price",color="Neighbourhood_group",title="Average price by neighbourhood group",text_auto=".0f"))
    coords=data.dropna(subset=["lat","long"]).sample(min(4500,len(data.dropna(subset=["lat","long"]))),random_state=42)
    if not coords.empty:
        fig=px.scatter_mapbox(coords,lat="lat",lon="long",color="Room_type",hover_name="Name",
            hover_data=["Neighbourhood_group","neighbourhood","price"],zoom=9,height=500,title="Listing locations (sample up to 4,500)")
        fig.update_layout(mapbox_style="carto-positron")
        chart(fig)

with tabs[3]:
    st.markdown('<div class="section-title">Listing-level exploration</div><div class="section-sub">Inspect individual properties and booking characteristics.</div>',unsafe_allow_html=True)
    cols=[c for c in ["Name","Neighbourhood_group","neighbourhood","Room_type","price","Service_fee","Minimum_nights","No_of_reviews","Ratings","availability_365","instant_bookable"] if c in data]
    sort=st.selectbox("Sort listings by",["price","No_of_reviews","Ratings","availability_365","Minimum_nights"])
    asc=st.checkbox("Ascending order",False)
    st.dataframe(data[cols].sort_values(sort,ascending=asc).head(1000),use_container_width=True,hide_index=True)
    st.caption("Showing up to 1,000 rows. Export all filtered rows from Data explorer.")

with tabs[4]:
    st.markdown('<div class="section-title">Host performance</div><div class="section-sub">Understand host portfolio size and identity verification patterns.</div>',unsafe_allow_html=True)
    a,b=st.columns(2)
    with a:
        x=data.groupby("Host_Name",as_index=False).calculated_host_listings_count.max().sort_values("calculated_host_listings_count").tail(12)
        chart(px.bar(x,x="calculated_host_listings_count",y="Host_Name",orientation="h",color="calculated_host_listings_count",title="Hosts with largest portfolios"))
    with b:
        x=data.groupby("Host_Identity_Verified",as_index=False).agg(Listings=("ID","count"),Avg_Rating=("Ratings","mean"),Avg_Price=("price","mean"))
        chart(px.bar(x,x="Host_Identity_Verified",y="Listings",color="Host_Identity_Verified",title="Listings by host verification status",text_auto=True))
    st.dataframe(x,use_container_width=True,hide_index=True)

with tabs[5]:
    st.markdown('<div class="section-title">Availability patterns</div><div class="section-sub">Explore how much of the year listings are marked available.</div>',unsafe_allow_html=True)
    a,b=st.columns(2)
    with a:
        x=data["availability_category"].value_counts().rename_axis("Availability").reset_index(name="Listings")
        chart(px.pie(x,names="Availability",values="Listings",hole=.55,title="Availability category mix"))
    with b: chart(px.histogram(data,x="availability_365",color="Room_type",nbins=35,title="Availability days distribution"))
    x=data.dropna(subset=["last_review_month"]).groupby("last_review_month").size().reset_index(name="Listings")
    if not x.empty:
        x["Month"]=x.last_review_month.map(lambda m:pd.Timestamp(2000,int(m),1).strftime("%b"))
        chart(px.line(x,x="Month",y="Listings",markers=True,title="Review activity by last-review month"))

with tabs[6]:
    st.markdown('<div class="section-title">Guest reviews & ratings</div><div class="section-sub">Review volume, rating patterns and relationships with listing attributes.</div>',unsafe_allow_html=True)
    a,b=st.columns(2)
    with a:
        x=data.Ratings.dropna().value_counts().sort_index().rename_axis("Rating").reset_index(name="Listings")
        chart(px.bar(x,x="Rating",y="Listings",color="Rating",title="Rating distribution",text_auto=True))
    with b:
        x=data.groupby("Room_type",as_index=False).Ratings.mean()
        chart(px.bar(x,x="Room_type",y="Ratings",color="Room_type",title="Average rating by room type",text_auto=".2f"))
    cols=["No_of_reviews","Ratings","Minimum_nights","availability_365","price","calculated_host_listings_count"]
    chart(px.imshow(data[cols].corr(numeric_only=True),text_auto=".2f",aspect="auto",title="Correlation between numerical variables",color_continuous_scale="Teal"))

with tabs[7]:
    st.markdown('<div class="section-title">Data explorer & key findings</div><div class="section-sub">Search the cleaned dataset and review automatically calculated findings.</div>',unsafe_allow_html=True)
    q=st.text_input("Search listing name or neighbourhood")
    view=data
    if q:
        view=view[view.Name.astype(str).str.contains(q,case=False,na=False)|view.neighbourhood.astype(str).str.contains(q,case=False,na=False)]
    st.dataframe(view.head(2000),use_container_width=True,hide_index=True)
    st.markdown("#### Automatically generated insights")
    st.write(f"- **Largest listing market:** {data.Neighbourhood_group.value_counts().idxmax()}.")
    st.write(f"- **Most common room type:** {data.Room_type.value_counts().idxmax()}.")
    st.write(f"- **Highest average-price neighbourhood:** {data.groupby('neighbourhood').price.mean().idxmax()}.")
    st.write(f"- **Price spread:** median ${data.price.median():,.0f}; mean ${data.price.mean():,.0f}.")
    st.download_button("⬇️ Download filtered, cleaned data (CSV)",data.to_csv(index=False).encode("utf-8"),
        file_name="airbnb_cleaned_filtered.csv",mime="text/csv")

st.markdown("---")
st.caption("Built with Python, Pandas, Plotly and Streamlit • Airbnb Open Data • Interactive portfolio dashboard")

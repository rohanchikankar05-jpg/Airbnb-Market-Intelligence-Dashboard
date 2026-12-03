# Airbnb Market Intelligence Dashboard

An interactive Airbnb data analytics portfolio project built with Python, Pandas, Plotly and Streamlit.

## Live demo
Deploy this repository to Streamlit Community Cloud and add your app URL here.

## Project overview
This project explores Airbnb listings across New York City, focusing on:
- Listing distribution by neighbourhood group and room type
- Price patterns, medians, spreads and neighbourhood comparisons
- Host portfolio size and identity verification
- Availability patterns
- Review counts, ratings and correlations
- Listing-level search and filtered CSV export

## Dataset
The original `Airbnb_Open_Data.csv` is bundled as `data/Airbnb_Open_Data.csv.gz`. The app loads it automatically at startup. Visitors do **not** need to upload a dataset.

## Data preparation
The notebook's cleaning workflow is carried into the app: column renaming, duplicate ID removal, neighbourhood spelling standardization, missing-value handling, numeric conversion, review date parsing and availability categorization. Some operations are made defensive so the app can run reliably on Streamlit.

## Tech stack
Python · Pandas · NumPy · Plotly · Streamlit

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud
1. Push the complete repository, including the `data` folder, to GitHub.
2. In Streamlit Community Cloud, create an app from that repository.
3. Set the main file path to `app.py`.
4. Deploy. The dashboard loads the bundled dataset automatically.

## Interactivity
Plotly charts support hover details, zooming, panning, legend filtering and selection. Sidebar filters update the KPIs, charts and tables.

## Note
This is an exploratory analysis of the supplied Airbnb Open Data file. Interpret data quality limitations and unusual values carefully; the app does not claim that the dataset represents current live Airbnb inventory.

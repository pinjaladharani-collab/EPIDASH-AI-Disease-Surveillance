import sqlite3
from pathlib import Path
from datetime import date

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

APP_DIR = Path(__file__).parent
DATA_DIR = APP_DIR / "data"
DB_PATH = APP_DIR / "epidash.db"
SAMPLE_PATH = DATA_DIR / "sample_surveillance.csv"

st.set_page_config(page_title="EpiDash | Disease Surveillance", page_icon="🩺", layout="wide")

# ==========================================
# PROFESSIONAL EPIDASH DASHBOARD DESIGN
# ==========================================

st.markdown("""
<style>
/* Improve dashboard text visibility */
.stApp,
.stApp p,
.stApp label,
.stApp span,
.stMarkdown,
.stMetric label,
.stMetric [data-testid="stMetricValue"],
.stSelectbox,
.stMultiSelect,
.stTextInput,
.stDateInput {
    color: #102A43 !important;
}

/* Darker headings */
h1, h2, h3, h4, h5 {
    color: #0B1F33 !important;
    font-weight: 700 !important;
}

/* Darker chart and table text */
[data-testid="stDataFrame"],
[data-testid="stTable"] {
    color: #102A43 !important;
}

/* Darker input text */
input, textarea {
    color: #102A43 !important;
    -webkit-text-fill-color: #102A43 !important;
}
/* Make all dashboard text clearly visible */
.stApp,
.stApp p,
.stApp label,
.stApp span,
.stApp div,
.stMarkdown,
.stSelectbox,
.stMultiSelect {
    color: #172B4D;
}

/* Headings */
h1, h2, h3, h4 {
    color: #102A43 !important;
    font-weight: 700 !important;
}

/* Dropdown and input text */
.stSelectbox div,
.stMultiSelect div,
input,
textarea {
    color: #172B4D !important;
}

/* Sidebar text */
section[data-testid="stSidebar"] * {
    color: #FFFFFF !important;
}

/* Data table text */
[data-testid="stDataFrame"] {
    color: #172B4D !important;
}
/* Main application background */
.stApp {
    background-color: #F4F7FB;
    color: #243247;
    font-family: 'Segoe UI', sans-serif;
}

/* Main content spacing */
.block-container {
    padding-top: 1.8rem;
    padding-bottom: 3rem;
    max-width: 1450px;
}

/* Main headings */
h1 {
    color: #142D4E !important;
    font-size: 2.5rem !important;
    font-weight: 800 !important;
}

h2, h3 {
    color: #193B63 !important;
    font-weight: 700 !important;
}

/* Paragraph text */
p {
    color: #52647A;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #102A43, #183B5B);
}

[data-testid="stSidebar"] * {
    color: #FFFFFF !important;
}

/* Sidebar navigation */
[data-testid="stSidebar"] [data-testid="stRadio"] label {
    background-color: transparent;
    padding: 10px 12px;
    border-radius: 9px;
}

/* Metric cards */
[data-testid="stMetric"] {
    background: #FFFFFF;
    padding: 22px;
    border-radius: 16px;
    border: 1px solid #E1EAF3;
    box-shadow: 0 5px 18px rgba(31, 55, 80, 0.06);
    min-height: 125px;
}

/* Metric labels */
[data-testid="stMetricLabel"] {
    color: #60758C !important;
    font-size: 0.95rem !important;
    font-weight: 600 !important;
}

/* Metric values */
[data-testid="stMetricValue"] {
    color: #123B63 !important;
    font-size: 2rem !important;
    font-weight: 800 !important;
}

/* Buttons */
.stButton > button,
.stDownloadButton > button {
    background: #1769AA;
    color: white;
    border: none;
    border-radius: 9px;
    padding: 10px 20px;
    font-weight: 600;
    transition: 0.2s;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    background: #104D80;
    color: white;
    border: none;
}

/* Dataframes */
[data-testid="stDataFrame"] {
    background: white;
    border-radius: 12px;
    border: 1px solid #E1EAF3;
    padding: 5px;
}

/* Charts */
[data-testid="stPlotlyChart"] {
    background: #FFFFFF;
    border: 1px solid #E1EAF3;
    border-radius: 15px;
    padding: 12px;
    box-shadow: 0 4px 15px rgba(31, 55, 80, 0.04);
}

/* File uploader */
[data-testid="stFileUploader"] {
    background: #FFFFFF;
    border: 1px dashed #91B6D5;
    border-radius: 12px;
    padding: 15px;
}
/* Input fields */
.stSelectbox, .stDateInput, .stSlider {
    border-radius: 9px;
}
/* Strong date picker text visibility */
[data-testid="stDateInput"] input {
    background: #FFFFFF !important;
    color: #071A2F !important;
    -webkit-text-fill-color: #071A2F !important;
    font-weight: 800 !important;
    opacity: 1 !important;
}

[data-testid="stDateInput"] label {
    color: #071A2F !important;
    font-weight: 800 !important;
}

[data-testid="stDateInput"] button {
    color: #071A2F !important;
    opacity: 1 !important;
}

/* Success and warning messages */
[data-testid="stAlert"] {
    border-radius: 12px;
}

/* Dividers */
hr {
    border-color: #DCE5EF;
}

/* Footer spacing */
footer {
    visibility: hidden;
}
</style>
""", unsafe_allow_html=True)
REQUIRED_COLUMNS = ["date", "district", "disease", "cases", "recovered", "deaths"]
def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS surveillance (
                date TEXT NOT NULL,
                district TEXT NOT NULL,
                disease TEXT NOT NULL,
                cases INTEGER NOT NULL,
                recovered INTEGER NOT NULL,
                deaths INTEGER NOT NULL
            )
        """)
        conn.commit()
def clean_data(df):
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]

    if missing:
        raise ValueError(
            "Missing required columns: " + ", ".join(missing)
        )

    out = df[REQUIRED_COLUMNS].copy()

    # Convert date and numeric columns
    out["date"] = pd.to_datetime(out["date"], errors="coerce")

    for col in ["cases", "recovered", "deaths"]:
        out[col] = pd.to_numeric(out[col], errors="coerce")

    # Clean district and disease names
    out["district"] = out["district"].astype("string").str.strip()
    out["disease"] = out["disease"].astype("string").str.strip()

    # Check missing or invalid values
    if out.isna().any().any():
        raise ValueError(
            "Some rows contain blank or invalid values. Check dates and numeric fields."
        )

    # Check blank district and disease names
    if (out["district"] == "").any() or (out["disease"] == "").any():
        raise ValueError(
            "District and disease names cannot be blank."
        )

    # Check negative values
    if (out[["cases", "recovered", "deaths"]] < 0).any().any():
        raise ValueError(
            "Cases, recovered, and deaths cannot be negative."
        )

    # Check recovered and deaths
    if (out["recovered"] > out["cases"]).any() or (
        out["deaths"] > out["cases"]
    ).any():
        raise ValueError(
            "Recovered/deaths cannot be greater than cases in the same row."
        )

    # Check duplicate records
    if out.duplicated(subset=REQUIRED_COLUMNS).any():
        raise ValueError(
            "Duplicate records found. Please remove duplicate rows."
        )

    out["date"] = out["date"].dt.strftime("%Y-%m-%d")
    out["district"] = out["district"].astype(str)
    out["disease"] = out["disease"].astype(str)

    return out

def save_rows(df, replace=False):
    with sqlite3.connect(DB_PATH) as conn:
        if replace:
            conn.execute("DELETE FROM surveillance")
        df.to_sql("surveillance", conn, if_exists="append", index=False)
        conn.commit()

def load_data():
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query("SELECT * FROM surveillance", conn, parse_dates=["date"])

def make_sample():
    rng = np.random.default_rng(17)
    dates = pd.date_range(end=pd.Timestamp.today().normalize(), periods=120, freq="D")
    districts = ["Guntur", "Prakasam", "Krishna", "NTR", "Bapatla"]
    diseases = ["Dengue", "Malaria", "Viral Fever"]
    rows = []
    for di, district in enumerate(districts):
        for dj, disease in enumerate(diseases):
            baseline = 8 + di * 2 + dj * 3
            for i, day in enumerate(dates):
                seasonal = 5 * np.sin(i / 12) + 3 * np.cos(i / 19)
                outbreak = 18 if (district == "Guntur" and disease == "Dengue" and 82 <= i <= 94) else 0
                cases = max(0, int(baseline + seasonal + outbreak + rng.normal(0, 2.5)))
                recovered = int(cases * rng.uniform(0.65, 0.9))
                deaths = int(cases * rng.uniform(0.0, 0.025))
                rows.append([day.strftime("%Y-%m-%d"), district, disease, cases, recovered, deaths])
    return pd.DataFrame(rows, columns=REQUIRED_COLUMNS)

def get_alerts(df):
    daily = df.groupby(
        ["date", "district", "disease"],
        as_index=False
    )["cases"].sum()

    alerts = []

    for (district, disease), group in daily.groupby(
        ["district", "disease"]
    ):
        group = group.sort_values("date")

        if len(group) < 8:
            continue

        recent = group.tail(7)["cases"].mean()

        previous = (
            group.iloc[-14:-7]["cases"].mean()
            if len(group) >= 14
            else group.head(7)["cases"].mean()
        )

        overall_mean = group["cases"].mean()
        overall_std = group["cases"].std(ddof=0)

        unusual = recent > overall_mean + 2 * overall_std

        growth = (
            ((recent - previous) / previous * 100)
            if previous > 0 else 0
        )

        if unusual or growth >= 50:

            # Alert Priority Classification
            if growth >= 100 or unusual and growth >= 50:
                priority = "High"
            elif growth >= 50:
                priority = "Medium"
            else:
                priority = "Low"

            alerts.append({
                "District": district,
                "Disease": disease,
                "Last 7-day average": round(recent, 1),
                "Previous 7-day average": round(previous, 1),
                "Change (%)": round(growth, 1),
                "Priority": priority,
                "Reason": (
                    "Unusually high recent average"
                    if unusual
                    else "At least 50% increase"
                )
            })

    return pd.DataFrame(alerts)
def forecast_series(df, days=14):
    daily = (
        df.groupby("date", as_index=False)["cases"]
        .sum()
        .sort_values("date")
    )

    empty_forecast = pd.DataFrame(
        columns=["date", "Predicted cases"]
    )

    if len(daily) < 30:
        return {
            "forecast": empty_forecast,
            "metrics": pd.DataFrame(),
            "best_model": "Insufficient data",
            "validation": pd.DataFrame()
        }

    daily["cases"] = pd.to_numeric(
        daily["cases"], errors="coerce"
    ).fillna(0)

    values = daily["cases"].to_numpy(dtype=float)

    features = []

    for i in range(7, len(values)):
        features.append([
            values[i - 1],
            values[i - 7],
            np.mean(values[i - 7:i])
        ])

    X = np.array(features)
    y = values[7:]

    split = int(len(X) * 0.8)

    X_train, X_test = X[:split], X[split:]
    y_train, y_test = y[:split], y[split:]

    if len(X_test) < 2:
        return {
            "forecast": empty_forecast,
            "metrics": pd.DataFrame(),
            "best_model": "Insufficient test data",
            "validation": pd.DataFrame()
        }

    models = {
        "Linear Regression": LinearRegression(),
        "Random Forest": RandomForestRegressor(
            n_estimators=100,
            random_state=42
        ),
        "Gradient Boosting": GradientBoostingRegressor(
            n_estimators=100,
            learning_rate=0.05,
            max_depth=2,
            random_state=42
        )
    }

    results = []
    best_model = None
    best_name = None
    best_mae = float("inf")
    best_predictions = None

    for name, model in models.items():
        model.fit(X_train, y_train)

        predictions = np.maximum(
            0, model.predict(X_test)
        )

        mae = mean_absolute_error(y_test, predictions)
        rmse = np.sqrt(mean_squared_error(y_test, predictions))
        r2 = r2_score(y_test, predictions)

        results.append({
            "Model": name,
            "MAE": round(mae, 2),
            "RMSE": round(rmse, 2),
            "R2 Score": round(r2, 3)
        })

        if mae < best_mae:
            best_mae = mae
            best_model = model
            best_name = name
            best_predictions = predictions

    validation = pd.DataFrame({
        "Date": pd.to_datetime(
            daily["date"].iloc[7 + split:].values
        ),
        "Actual Cases": y_test,
        "Predicted Cases": np.round(best_predictions, 1)
    })

    best_model.fit(X, y)

    history = list(values)
    future_predictions = []

    for _ in range(days):
        row = np.array([[
            history[-1],
            history[-7],
            np.mean(history[-7:])
        ]])

        prediction = max(
            0, float(best_model.predict(row)[0])
        )

        future_predictions.append(round(prediction, 1))
        history.append(prediction)

    future_dates = pd.date_range(
        pd.to_datetime(daily["date"].max()) + pd.Timedelta(days=1),
        periods=days
    )

    forecast = pd.DataFrame({
        "date": future_dates,
        "Predicted cases": future_predictions
    })

    return {
        "forecast": forecast,
        "metrics": pd.DataFrame(results),
        "best_model": best_name,
        "validation": validation
    }
init_db()
if not DB_PATH.exists() or load_data().empty:
    save_rows(make_sample())

st.sidebar.title("🩺 EpiDash")
st.sidebar.caption("Epidemiological Disease Surveillance, Prediction & Analytics")
page = st.sidebar.radio("Navigate", ["Overview", "Data Management", "Trend Prediction", "Outbreak Alerts", "Reports", "About"])

df = load_data()
if df.empty:
    st.warning("No surveillance records available. Upload a CSV in Data Management.")
    st.stop()

st.title("EpiDash")
st.caption("AI-assisted epidemiological monitoring using uploaded surveillance data. This is an educational prototype, not a clinical or public-health decision system.")

# Shared filters
with st.sidebar:
    st.divider()
    st.subheader("Filters")
    districts = ["All"] + sorted(df["district"].dropna().unique().tolist())
    diseases = ["All"] + sorted(df["disease"].dropna().unique().tolist())
    selected_district = st.selectbox("District", districts)
    selected_disease = st.selectbox("Disease", diseases)
    selected_date_range = st.date_input(
        "Select Date Range",
        value=(
            df["date"].min().date(),
            df["date"].max().date()
        ),
        min_value=df["date"].min().date(),
        max_value=df["date"].max().date()
    )
filtered = df.copy()
if selected_district != "All":
    filtered = filtered[filtered["district"] == selected_district]
if selected_disease != "All":
    filtered = filtered[filtered["disease"] == selected_disease]
if len(selected_date_range) == 2:
    start_date, end_date = selected_date_range

    filtered = filtered[
        (filtered["date"].dt.date >= start_date) &
        (filtered["date"].dt.date <= end_date)
    ]
if page == "Overview":
    st.markdown("""
    <div style="background: linear-gradient(120deg, #EAF2F8, #D6E6F5);
                padding: 28px;
                border-radius: 16px;
                margin-bottom: 25px;
                border-left: 6px solid #123B63;">
        <h1 style="color: #071A2F;
                   margin: 0;
                   font-size: 38px;
                   font-weight: 900;">
            🩺 EpiDash Dashboard
        </h1>
        <p style="color: #102A43;
                  margin: 8px 0 0 0;
                  font-size: 19px;
                  font-weight: 700;">
            Epidemiological Disease Surveillance, Prediction & Analytics
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.subheader("Surveillance Overview")
    st.caption("Monitor reported cases, recovery records and district-level disease trends.")

    total_cases = int(filtered["cases"].sum())
    total_recovered = int(filtered["recovered"].sum())
    total_deaths = int(filtered["deaths"].sum())
    total_districts = filtered["district"].nunique()

    # Professional metric cards
    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.metric("📊 Reported Cases", f"{total_cases:,}")

    with c2:
        st.metric("💚 Recovered", f"{total_recovered:,}")

    with c3:
        st.metric("⚕️ Reported Deaths", f"{total_deaths:,}")

    with c4:
        st.metric("📍 Districts Covered", total_districts)

    st.markdown("---")

    # Monthly Disease Trends
    st.subheader("📈 Monthly Disease Trends")

    monthly = filtered.copy()
    monthly["Month"] = (
        pd.to_datetime(monthly["date"])
        .dt.to_period("M")
        .dt.to_timestamp()
    )

    monthly = monthly.groupby(
        ["Month", "disease"], as_index=False
    )["cases"].sum()

    if not monthly.empty:
        fig_monthly = px.line(
            monthly,
            x="Month",
            y="cases",
            color="disease",
            markers=True,
            title="Monthly Reported Disease Cases",
            labels={
                "Month": "Month",
                "cases": "Reported Cases",
                "disease": "Disease"
            },
            color_discrete_sequence=[
                "#1769AA", "#16A085", "#8E44AD"
            ]
        )

        fig_monthly.update_layout(
            template="plotly_white",
            title_font_size=20,
            title_font_color="#102A43",
            font=dict(color="#243B53", size=13),
            paper_bgcolor="white",
            plot_bgcolor="white",
            legend_title_text="Disease",
            margin=dict(l=20, r=20, t=60, b=20),
            hovermode="x unified"
        )

        fig_monthly.update_xaxes(
            showgrid=False,
            title_font_color="#102A43"
        )

        fig_monthly.update_yaxes(
            gridcolor="#E8EEF5",
            title_font_color="#102A43"
        )

        st.plotly_chart(
            fig_monthly,
            use_container_width=True
        )

    st.markdown("---")

    # District-wise Surveillance Map
    st.subheader("🗺️ District-wise Disease Surveillance Map")

    district_locations = {
        "Guntur": (16.3067, 80.4365),
        "Prakasam": (15.5057, 80.0499),
        "Krishna": (16.1700, 81.1300),
        "NTR": (16.5062, 80.6480),
        "Bapatla": (15.9040, 80.4670)
    }

    map_data = filtered.groupby(
        "district", as_index=False
    )["cases"].sum()

    map_data["Latitude"] = map_data["district"].map(
        lambda x: district_locations.get(x, (None, None))[0]
    )

    map_data["Longitude"] = map_data["district"].map(
        lambda x: district_locations.get(x, (None, None))[1]
    )

    map_data = map_data.dropna(
        subset=["Latitude", "Longitude"]
    )

    if not map_data.empty:
        fig_map = px.scatter_geo(
            map_data,
            lat="Latitude",
            lon="Longitude",
            size="cases",
            color="cases",
            hover_name="district",
            scope="asia",
            projection="mercator",
            title="Reported Cases Across Districts",
            labels={"cases": "Reported Cases"},
            color_continuous_scale="Blues"
        )

        fig_map.update_geos(
            center={"lat": 16.0, "lon": 80.5},
            lataxis_range=[14.5, 17.5],
            lonaxis_range=[78.5, 82.0],
            showcountries=True,
            showland=True,
            landcolor="#F0F4F8",
            countrycolor="#AAB8C5"
        )

        fig_map.update_layout(
            template="plotly_white",
            title_font_color="#102A43",
            font=dict(color="#243B53"),
            paper_bgcolor="white",
            margin=dict(l=10, r=10, t=60, b=10)
        )

        st.plotly_chart(
            fig_map,
            use_container_width=True
        )
    else:
        st.info("No mapped district records are available for these filters.")

    st.markdown("---")

    # Disease-wise and District-wise Analysis
    st.subheader("📊 Comparative Disease Analysis")

    left, right = st.columns(2)

    # Disease-wise comparison
    with left:
        by_disease = filtered.groupby(
            "disease", as_index=False
        ).agg(
            Reported_Cases=("cases", "sum"),
            Recovered=("recovered", "sum"),
            Deaths=("deaths", "sum")
        )

        by_disease = by_disease.sort_values(
            "Reported_Cases", ascending=False
        )

        disease_chart = by_disease.melt(
            id_vars="disease",
            var_name="Category",
            value_name="Count"
        )

        fig_disease = px.bar(
            disease_chart,
            x="disease",
            y="Count",
            color="Category",
            barmode="group",
            title="Disease-wise Comparison",
            labels={
                "disease": "Disease",
                "Count": "Number of Records"
            },
            color_discrete_sequence=[
                "#1769AA", "#16A085", "#E67E22"
            ]
        )

        fig_disease.update_layout(
            template="plotly_white",
            title_font_color="#102A43",
            font=dict(color="#243B53"),
            paper_bgcolor="white",
            plot_bgcolor="white",
            legend_title_text="Category",
            margin=dict(l=15, r=15, t=60, b=15)
        )

        st.plotly_chart(
            fig_disease,
            use_container_width=True
        )

    # District-wise comparison
    with right:
        by_district = filtered.groupby(
            "district", as_index=False
        )["cases"].sum().sort_values(
            "cases", ascending=False
        )

        fig_district = px.bar(
            by_district,
            x="district",
            y="cases",
            title="District-wise Reported Cases",
            color="cases",
            color_continuous_scale="Blues",
            labels={
                "district": "District",
                "cases": "Reported Cases"
            }
        )

        fig_district.update_layout(
            template="plotly_white",
            title_font_color="#102A43",
            font=dict(color="#243B53"),
            paper_bgcolor="white",
            plot_bgcolor="white",
            coloraxis_showscale=False,
            margin=dict(l=15, r=15, t=60, b=15)
        )

        fig_district.update_xaxes(
            tickangle=-20,
            showgrid=False
        )

        fig_district.update_yaxes(
            gridcolor="#E8EEF5"
        )

        st.plotly_chart(
            fig_district,
            use_container_width=True
        )
elif page == "Data Management":
    if st.session_state.get("save_success"):
        st.success(st.session_state.pop("save_success"))
    st.subheader("Upload and manage surveillance data")
    st.write("CSV columns required: `date`, `district`, `disease`, `cases`, `recovered`, `deaths`.")

    # Dataset Summary
    st.subheader("Dataset Summary")

    total_records = len(df)
    total_districts = df["district"].nunique()
    total_diseases = df["disease"].nunique()
    start_date = pd.to_datetime(df["date"]).min().strftime("%d-%m-%Y")
    end_date = pd.to_datetime(df["date"]).max().strftime("%d-%m-%Y")

    summary_col1, summary_col2, summary_col3, summary_col4 = st.columns(4)
    summary_col1.metric("Total Records", f"{total_records:,}")
    summary_col2.metric("Districts", total_districts)
    summary_col3.metric("Diseases", total_diseases)
    summary_col4.metric("Date Coverage", f"{start_date} to {end_date}")

    # Data Quality Analysis
    st.subheader("Data Quality Analysis")

    missing_by_column = df[REQUIRED_COLUMNS].isna().sum()
    total_missing = int(missing_by_column.sum())
    duplicate_records = int(df.duplicated(subset=REQUIRED_COLUMNS).sum())

    numeric_columns = ["cases", "recovered", "deaths"]
    numeric_data = df[numeric_columns].apply(pd.to_numeric, errors="coerce")
    invalid_numeric_values = int(numeric_data.isna().sum().sum())
    negative_values = int((numeric_data < 0).sum().sum())

    quality_col1, quality_col2, quality_col3, quality_col4 = st.columns(4)
    quality_col1.metric("Missing Values", total_missing)
    quality_col2.metric("Duplicate Records", duplicate_records)
    quality_col3.metric("Invalid Numeric Values", invalid_numeric_values)
    quality_col4.metric("Negative Values", negative_values)

    quality_table = pd.DataFrame({
        "Column": REQUIRED_COLUMNS,
        "Missing Values": [int(missing_by_column[column]) for column in REQUIRED_COLUMNS]
    })
    st.markdown("**Missing values by column**")
    st.dataframe(quality_table, use_container_width=True, hide_index=True)
    # Download Data Quality Report
    st.markdown("### Download Data Quality Report")

    quality_report = pd.DataFrame({
        "Quality Check": [
            "Missing Values",
            "Duplicate Records",
            "Invalid Numeric Values",
            "Negative Values"
        ],
        "Count": [
            total_missing,
            duplicate_records,
            invalid_numeric_values,
            negative_values
        ]
    })

    st.download_button(
        label="Download Data Quality Report",
        data=quality_report.to_csv(index=False),
        file_name="epidash_data_quality_report.csv",
        mime="text/csv"
    )
    if total_missing == 0 and duplicate_records == 0 and invalid_numeric_values == 0 and negative_values == 0:
        st.success("No missing, duplicate, invalid numeric, or negative values were found in the current dataset.")
    else:
        st.warning("Potential data-quality issues were found. Review the summary before using this dataset for analysis.")

    st.download_button("Download sample CSV", data=make_sample().to_csv(index=False), file_name="sample_surveillance.csv", mime="text/csv")
    uploaded = st.file_uploader("Choose a surveillance CSV file", type=["csv"])
    replace = st.checkbox("Replace existing records (otherwise append)", value=False)
    if uploaded is not None:
        try:
            incoming = clean_data(pd.read_csv(uploaded))
            st.success(f"Validated {len(incoming)} rows.")
            st.dataframe(incoming.head(20), use_container_width=True)

            if st.button("Save uploaded data", type="primary"):
                save_rows(incoming, replace=replace)

                st.session_state["save_success"] = (
                    f"Data saved successfully! {len(incoming)} records saved."
                )

                st.rerun()

        except Exception as exc:
            st.error(str(exc))
    st.markdown("**Current records**")
    st.dataframe(df.sort_values("date", ascending=False).head(100), use_container_width=True)

elif page == "Trend Prediction":
    st.subheader("Advanced ML-Based Trend Prediction")

    st.write(
        "Compare machine learning models and estimate "
        "short-term disease case trends."
    )

    horizon = st.slider(
        "Forecast horizon (days)",
        min_value=7,
        max_value=30,
        value=14
    )

    result = forecast_series(filtered, horizon)

    pred = result["forecast"]
    metrics = result["metrics"]
    best_model = result["best_model"]
    validation = result["validation"]

    if not metrics.empty:

        st.success(f"Best Performing Model: {best_model}")

        st.subheader("Model Performance Comparison")

        st.dataframe(
            metrics,
            use_container_width=True,
            hide_index=True
        )

        st.subheader("Model Evaluation Metrics")

        best_metrics = metrics[
            metrics["Model"] == best_model
        ].iloc[0]

        col1, col2, col3 = st.columns(3)

        col1.metric("MAE", best_metrics["MAE"])
        col2.metric("RMSE", best_metrics["RMSE"])
        col3.metric("R² Score", best_metrics["R2 Score"])

        st.subheader("Actual vs Predicted Cases")

        validation_chart = validation.melt(
            id_vars=["Date"],
            value_vars=["Actual Cases", "Predicted Cases"],
            var_name="Series",
            value_name="Cases"
        )

        st.plotly_chart(
            px.line(
                validation_chart,
                x="Date",
                y="Cases",
                color="Series",
                markers=True,
                title="Actual vs Predicted Cases"
            ),
            use_container_width=True
        )

        st.subheader("Future Disease Case Forecast")

        hist = (
            filtered.groupby("date", as_index=False)["cases"]
            .sum()
            .sort_values("date")
        )

        hist["Series"] = "Historical"
        pred["Series"] = "Forecast"

        chart_data = pd.concat([
            hist.rename(
                columns={"cases": "Cases", "date": "Date"}
            )[["Date", "Cases", "Series"]],

            pred.rename(
                columns={
                    "Predicted cases": "Cases",
                    "date": "Date"
                }
            )[["Date", "Cases", "Series"]]
        ])

        st.plotly_chart(
            px.line(
                chart_data,
                x="Date",
                y="Cases",
                color="Series",
                markers=True,
                title="Historical Data and Future Forecast"
            ),
            use_container_width=True
        )

        st.dataframe(
            pred,
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "Forecasts are experimental estimates based on historical "
            "case counts. They do not account for population, weather, "
            "interventions, reporting delays or other epidemiological factors."
        )

    else:
        st.warning(
            "Insufficient historical data for reliable model evaluation. "
            "At least 30 daily records are required."
        )
elif page == "Outbreak Alerts":
    st.subheader("Potential Unusual-Activity Alerts")

    alerts = get_alerts(filtered)

    if alerts.empty:
        st.success("No unusual increases detected.")
    else:
        st.warning(f"{len(alerts)} district/disease combinations need review.")

        # Alert Summary
        st.subheader("Alert Summary")

        total_alerts = len(alerts)
        affected_districts = alerts["District"].nunique()
        affected_diseases = alerts["Disease"].nunique()

        col1, col2, col3 = st.columns(3)
        col1.metric("Total Alerts", total_alerts)
        col2.metric("Affected Districts", affected_districts)
        col3.metric("Affected Diseases", affected_diseases)

        # Disease-wise Alert Comparison
        st.subheader("Disease-wise Alert Comparison")

        disease_alerts = alerts.groupby(
            "Disease", as_index=False
        ).size()

        fig_alerts = px.bar(
            disease_alerts,
            x="Disease",
            y="size",
            color="Disease",
            title="Alerts by Disease",
            labels={"size": "Number of Alerts"}
        )

        st.plotly_chart(fig_alerts, use_container_width=True)

        # District-wise Alert Summary
        st.subheader("District-wise Alert Summary")

        district_alerts = alerts.groupby(
            "District", as_index=False
        ).size()

        fig_district_alerts = px.bar(
            district_alerts,
            x="District",
            y="size",
            color="District",
            title="Alerts by District",
            labels={"size": "Number of Alerts"}
        )

        st.plotly_chart(fig_district_alerts, use_container_width=True)

        # Alert Details
        st.subheader("Alert Details")
        st.dataframe(alerts, use_container_width=True)

    st.caption(
        "Alerts are statistical flags for human review, "
        "not confirmation of an outbreak."
    )
elif page == "Reports":
    st.subheader("Download reports")
    st.write("Export the filtered records and calculated alert table for academic review.")

    st.download_button(
        "Download filtered surveillance data",
        data=filtered.to_csv(index=False),
        file_name="epidash_surveillance_report.csv",
        mime="text/csv"
    )

    alerts = get_alerts(filtered)

    if alerts.empty:
        alert_csv = "message\nNo unusual increases detected.\n"
    else:
        alert_csv = alerts.to_csv(index=False)

    st.download_button(
        "Download alert summary",
        data=alert_csv,
        file_name="epidash_alerts.csv",
        mime="text/csv"
    )

    st.dataframe(
        filtered.groupby(
            ["district", "disease"], as_index=False
        ).agg(
            total_cases=("cases", "sum"),
            total_recovered=("recovered", "sum"),
            total_deaths=("deaths", "sum")
        ),
        use_container_width=True
    )

elif page == "About":
    st.subheader("Project information")
    st.markdown("""
    **EPIDASH: AI-Powered Epidemiological Disease Surveillance, Prediction and Analytics System**

    **Purpose:** Organize disease surveillance records, visualize case trends, estimate short-term trends, and flag unusual increases for review.

    **Technology stack**
    - Python — application logic and data processing
    - Streamlit — interactive web interface
    - Pandas and NumPy — data cleaning and numerical analysis
    - Plotly — interactive charts
    - SQLite — local record storage

    **Main modules:** Data Upload & Validation, Analytics Dashboard, Trend Estimation, Outbreak Alerts, and Report Export.

    **Limitations:** This prototype uses a simple linear trend and threshold-based alert rules. It does not provide diagnosis, treatment advice, validated outbreak detection, or official public-health recommendations. Use synthetic or properly de-identified data for demonstrations.
    """)
    st.info("For a college demonstration, start with the included synthetic dataset and explain that real-world deployment would require validation, privacy safeguards, access control, and review by public-health experts.")

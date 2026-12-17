import sqlite3
from pathlib import Path
from datetime import date, datetime
import io
import json
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

APP_DIR = Path(__file__).parent
DATA_DIR = APP_DIR / "data"
DB_PATH = APP_DIR / "epidash.db"
SAMPLE_PATH = DATA_DIR / "sample_surveillance.csv"
REQUIRED_COLUMNS = ["date", "district", "disease", "cases", "recovered", "deaths"]
NUMERIC_COLUMNS = ["cases", "recovered", "deaths"]

st.set_page_config(page_title="EpiDash | Epidemiological Intelligence", page_icon="🩺", layout="wide")

st.markdown("""
<style>
.stApp {
    background:
      radial-gradient(ellipse at 18% 12%, rgba(0,174,255,.13), transparent 32%),
      radial-gradient(ellipse at 88% 78%, rgba(0,92,180,.16), transparent 34%),
      linear-gradient(135deg,#020817 0%,#06162B 48%,#071D35 100%);
    color:#E6F4FF;
    font-family:'Segoe UI',sans-serif;
}
.block-container {padding-top:1.6rem;padding-bottom:3rem;max-width:1550px}
h1,h2,h3,h4 {color:#EAF7FF!important;font-weight:800!important}
p,.stMarkdown, label {color:#B8CDE0}
[data-testid="stSidebar"] {
    background:linear-gradient(180deg,#020B18 0%,#06223D 55%,#031426 100%);
    border-right:1px solid rgba(0,190,255,.32);
}
[data-testid="stSidebar"] * {color:#E5F5FF!important}
[data-testid="stMetric"] {
    background:linear-gradient(145deg,rgba(10,39,67,.96),rgba(5,22,42,.96));
    padding:18px;border:1px solid rgba(0,174,255,.30);
    border-radius:15px;box-shadow:0 0 22px rgba(0,153,255,.10), inset 0 1px 0 rgba(255,255,255,.04);
}
[data-testid="stMetricLabel"] {color:#9FC7E5!important;font-weight:600}
[data-testid="stMetricValue"] {color:#F2FAFF!important;font-weight:800}
[data-testid="stMetricDelta"] {color:#50D7C5!important}
.stButton>button,.stDownloadButton>button {
    background:linear-gradient(100deg,#087DBB,#07518B);
    color:#F4FBFF;border:1px solid rgba(72,198,255,.45);
    border-radius:9px;font-weight:700;box-shadow:0 0 14px rgba(0,150,255,.13)
}
.stButton>button:hover,.stDownloadButton>button:hover {
    background:linear-gradient(100deg,#079BD7,#0868A8);color:white;border-color:#53D8FF
}
[data-testid="stDataFrame"],[data-testid="stPlotlyChart"] {
    background:rgba(5,21,40,.78);border:1px solid rgba(0,174,255,.23);
    border-radius:13px;box-shadow:0 0 18px rgba(0,130,220,.08)
}
[data-baseweb="select"] > div,[data-baseweb="input"] > div,
[data-baseweb="textarea"] > div {
    background:#0A2946!important;color:#EAF7FF!important;
    border-color:#24618A!important;border-radius:9px!important
}
[data-baseweb="select"] *,[data-baseweb="input"] input,
[data-baseweb="textarea"] textarea {color:#EAF7FF!important}
hr {border-color:rgba(74,160,210,.28)}
div[data-testid="stAlert"] {background:rgba(8,42,70,.88);border:1px solid rgba(0,174,255,.25)}
.stCaption {color:#89AFCB!important}
footer {visibility:hidden}
/* Dark Neon Chart Visibility */
[data-testid="stPlotlyChart"] {
    background: #06162B !important;
    border: 1px solid #087DBB !important;
    border-radius: 14px;
}

/* Improve dashboard text */
[data-testid="stApp"] {
    color: #EAF6FF !important;
}

h1, h2, h3, h4 {
    color: #EAF6FF !important;
}

/* Sidebar dropdown visibility */
[data-testid="stSidebar"] [data-baseweb="select"] > div {
    background-color: #0A2946 !important;
    color: white !important;
}
</style>
""", unsafe_allow_html=True)


# --------------------------- DATABASE ---------------------------
def init_db():
    DATA_DIR.mkdir(exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS surveillance (
                date TEXT NOT NULL, district TEXT NOT NULL, disease TEXT NOT NULL,
                cases INTEGER NOT NULL, recovered INTEGER NOT NULL, deaths INTEGER NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS alert_reviews (
                alert_key TEXT PRIMARY KEY, status TEXT NOT NULL DEFAULT 'Open',
                note TEXT DEFAULT '', updated_at TEXT NOT NULL
            )
        """)
        conn.commit()


def clean_data(raw):
    missing = [c for c in REQUIRED_COLUMNS if c not in raw.columns]
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))
    out = raw[REQUIRED_COLUMNS].copy()
    out["date"] = pd.to_datetime(out["date"], errors="coerce")
    for col in NUMERIC_COLUMNS:
        out[col] = pd.to_numeric(out[col], errors="coerce")
    out["district"] = out["district"].astype("string").str.strip()
    out["disease"] = out["disease"].astype("string").str.strip()
    if out.isna().any().any():
        raise ValueError("Blank or invalid values found. Check dates, names and numeric columns.")
    if (out["district"] == "").any() or (out["disease"] == "").any():
        raise ValueError("District and disease names cannot be blank.")
    if (out[NUMERIC_COLUMNS] < 0).any().any():
        raise ValueError("Cases, recovered and deaths cannot be negative.")
    if (out[NUMERIC_COLUMNS] % 1 != 0).any().any():
        raise ValueError("Cases, recovered and deaths must be whole numbers.")
    if (out["recovered"] + out["deaths"] > out["cases"]).any():
        raise ValueError("Recovered + deaths cannot exceed cases in a row.")
    if out.duplicated(subset=REQUIRED_COLUMNS).any():
        raise ValueError("Duplicate records found in the uploaded file.")
    out["date"] = out["date"].dt.strftime("%Y-%m-%d")
    out["district"] = out["district"].astype(str)
    out["disease"] = out["disease"].astype(str)
    return out


def save_rows(data, replace=False):
    with sqlite3.connect(DB_PATH) as conn:
        if replace:
            conn.execute("DELETE FROM surveillance")
        existing = pd.read_sql_query("SELECT * FROM surveillance", conn)
        if not existing.empty:
            combined = pd.concat([existing, data], ignore_index=True)
            combined = combined.drop_duplicates(subset=REQUIRED_COLUMNS, keep="last")
            conn.execute("DELETE FROM surveillance")
            combined.to_sql("surveillance", conn, if_exists="append", index=False)
        else:
            data.drop_duplicates(subset=REQUIRED_COLUMNS).to_sql(
                "surveillance", conn, if_exists="append", index=False
            )
        conn.commit()


def load_data():
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query(
            "SELECT * FROM surveillance", conn, parse_dates=["date"]
        )


def make_sample():
    rng = np.random.default_rng(17)
    dates = pd.date_range(end=pd.Timestamp.today().normalize(), periods=180, freq="D")
    districts = ["Guntur", "Prakasam", "Krishna", "NTR", "Bapatla"]
    diseases = ["Dengue", "Malaria", "Viral Fever"]
    rows = []
    for di, district in enumerate(districts):
        for dj, disease in enumerate(diseases):
            baseline = 8 + di * 2 + dj * 3
            for i, day in enumerate(dates):
                seasonal = 5*np.sin(i/12) + 3*np.cos(i/19)
                synthetic_signal = 18 if district == "Guntur" and disease == "Dengue" and 115 <= i <= 127 else 0
                cases = max(0, int(baseline + seasonal + synthetic_signal + rng.normal(0, 2.5)))
                recovered = int(cases * rng.uniform(.65, .88))
                deaths = int(cases * rng.uniform(0, .015))
                rows.append([day.strftime("%Y-%m-%d"), district, disease, cases, recovered, deaths])
    return pd.DataFrame(rows, columns=REQUIRED_COLUMNS)


# --------------------------- DATA / ANALYTICS ---------------------------
def daily_series(data):
    if data.empty:
        return pd.DataFrame(columns=["date", "cases"])
    daily = data.groupby("date", as_index=False)["cases"].sum()
    daily["date"] = pd.to_datetime(daily["date"])
    return daily.sort_values("date").set_index("date").asfreq("D", fill_value=0).rename_axis("date").reset_index()


def moving_average_forecast(y, horizon, window=7):
    vals = np.asarray(y, dtype=float)
    level = float(np.mean(vals[-min(window, len(vals)):]))
    return np.repeat(max(0, level), horizon)


def linear_forecast(y, horizon):
    vals = np.asarray(y, dtype=float)
    if len(vals) < 3:
        return moving_average_forecast(vals, horizon)
    x = np.arange(len(vals), dtype=float)
    slope, intercept = np.polyfit(x, vals, 1)
    slope = float(np.clip(slope, -max(np.mean(vals), 1)*.15, max(np.mean(vals), 1)*.15))
    future_x = np.arange(len(vals), len(vals)+horizon)
    return np.maximum(0, slope*future_x + intercept)


def seasonal_naive_forecast(y, horizon, season=7):
    vals = np.asarray(y, dtype=float)
    if len(vals) >= season:
        return np.array([vals[-season + (i % season)] for i in range(horizon)], dtype=float)
    return moving_average_forecast(vals, horizon)


def exponential_forecast(y, horizon, alpha=.35):
    vals = np.asarray(y, dtype=float)
    level = float(vals[0])
    for value in vals[1:]:
        level = alpha*float(value) + (1-alpha)*level
    return np.repeat(max(0, level), horizon)


def forecast_model(y, horizon, model):
    if model == "Linear trend":
        return linear_forecast(y, horizon)
    if model == "7-day moving average":
        return moving_average_forecast(y, horizon, 7)
    if model == "Weekly seasonal naive":
        return seasonal_naive_forecast(y, horizon, 7)
    if model == "Exponential smoothing":
        return exponential_forecast(y, horizon)
    preds = [
        linear_forecast(y, horizon),
        moving_average_forecast(y, horizon, 7),
        seasonal_naive_forecast(y, horizon, 7),
        exponential_forecast(y, horizon),
    ]
    return np.maximum(0, np.mean(np.vstack(preds), axis=0))


def backtest_models(y, min_train=None, horizon=7):
    vals = np.asarray(y, dtype=float)
    min_train = min_train or max(21, min(60, len(vals)//2))
    model_names = ["Ensemble", "Linear trend", "7-day moving average",
                   "Weekly seasonal naive", "Exponential smoothing"]
    rows = []
    if len(vals) <= min_train + horizon:
        return pd.DataFrame(columns=["Model", "MAE", "RMSE", "MAPE (%)", "MASE", "Test windows"])
    for name in model_names:
        errors, abs_pct, mase_values = [], [], []
        for end in range(min_train, len(vals)-horizon+1, horizon):
            train, actual = vals[:end], vals[end:end+horizon]
            pred = forecast_model(train, horizon, name)
            err = actual-pred
            errors.extend(np.abs(err))
            abs_pct.extend((np.abs(err)/np.maximum(actual, 1))*100)
            scale = np.mean(np.abs(np.diff(train))) if len(train) > 1 else np.nan
            if scale and np.isfinite(scale):
                mase_values.extend(np.abs(err)/scale)
        rows.append({
            "Model": name,
            "MAE": round(float(np.mean(errors)), 3) if errors else np.nan,
            "RMSE": round(float(np.sqrt(np.mean(np.square(errors)))), 3) if errors else np.nan,
            "MAPE (%)": round(float(np.mean(abs_pct)), 2) if abs_pct else np.nan,
            "MASE": round(float(np.mean(mase_values)), 3) if mase_values else np.nan,
            "Test windows": len(errors)//horizon
        })
    return pd.DataFrame(rows).sort_values("MAE")


def forecast_with_interval(data, horizon, model):
    hist = daily_series(data)
    y = hist["cases"].to_numpy(dtype=float)
    if len(y) < 14:
        return pd.DataFrame(), "At least 14 daily observations are recommended for this forecast."
    pred = forecast_model(y, horizon, model)
    # Rolling one-step residuals provide a data-derived, approximate uncertainty band.
    residuals = []
    start = max(14, len(y)-min(60, len(y)-1))
    for i in range(start, len(y)):
        train = y[:i]
        estimate = forecast_model(train, 1, model)[0]
        residuals.append(abs(y[i]-estimate))
    radius = float(np.quantile(residuals, .90)) if residuals else float(np.std(y))
    radius = max(radius, 1.0)
    dates = pd.date_range(hist["date"].max()+pd.Timedelta(days=1), periods=horizon)
    result = pd.DataFrame({
        "Date": dates,
        "Predicted cases": np.round(pred, 1),
        "Lower 90% band": np.round(np.maximum(0, pred-radius), 1),
        "Upper 90% band": np.round(pred+radius, 1)
    })
    return result, None


def detect_anomalies(data):
    daily = data.groupby(["date", "district", "disease"], as_index=False)["cases"].sum()
    results = []
    for (district, disease), group in daily.groupby(["district", "disease"]):
        group = group.sort_values("date").copy()
        if len(group) < 14:
            continue
        recent = group.tail(1).iloc[0]
        baseline = group.iloc[:-1]["cases"].tail(28)
        med = float(baseline.median())
        mad = float(np.median(np.abs(baseline-med)))
        robust_z = 0.6745*(float(recent["cases"])-med)/mad if mad > 0 else 0
        if mad == 0 and recent["cases"] > med:
            robust_z = 3.5
        if robust_z >= 3:
            results.append({
                "Date": pd.to_datetime(recent["date"]).date(),
                "District": district, "Disease": disease,
                "Latest cases": int(recent["cases"]),
                "Baseline median": round(med, 1),
                "Robust anomaly score": round(robust_z, 2),
                "Signal": "Unusual high observation"
            })
    return pd.DataFrame(results)


def get_alerts(data):
    daily = data.groupby(["date", "district", "disease"], as_index=False)["cases"].sum()
    alerts = []
    for (district, disease), group in daily.groupby(["district", "disease"]):
        group = group.sort_values("date")
        if len(group) < 14:
            continue
        recent = float(group.tail(7)["cases"].mean())
        previous = float(group.iloc[-14:-7]["cases"].mean())
        baseline = float(group.iloc[:-7]["cases"].mean())
        std = float(group.iloc[:-7]["cases"].std(ddof=0)) if len(group) > 8 else 0
        growth = ((recent-previous)/previous*100) if previous > 0 else (100.0 if recent > 0 else 0.0)
        robust_baseline = float(group.iloc[:-7]["cases"].median())
        unusual = recent > baseline + 2*std if std > 0 else recent > baseline
        if growth >= 30 or unusual or recent > robust_baseline*1.5:
            priority = "High" if growth >= 100 or recent > baseline + 3*max(std, 1) else (
                "Medium" if growth >= 50 or unusual else "Low")
            alerts.append({
                "District": district, "Disease": disease,
                "Last 7-day avg": round(recent, 1),
                "Previous 7-day avg": round(previous, 1),
                "Change (%)": round(growth, 1),
                "Priority": priority,
                "Reason": "Recent increase versus prior period" if growth >= 30 else "Above historical baseline"
            })
    return pd.DataFrame(alerts)


def quality_summary(data):
    missing = int(data[REQUIRED_COLUMNS].isna().sum().sum())
    duplicates = int(data.duplicated(subset=REQUIRED_COLUMNS).sum())
    invalid = int(data[NUMERIC_COLUMNS].isna().sum().sum())
    negative = int((data[NUMERIC_COLUMNS] < 0).sum().sum())
    return {"Missing values": missing, "Duplicate rows": duplicates,
            "Invalid numeric values": invalid, "Negative values": negative}


def alert_key(row):
    return "|".join([str(row["District"]), str(row["Disease"])])


def load_reviews():
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query("SELECT * FROM alert_reviews", conn)


def save_review(key, status, note):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            INSERT INTO alert_reviews(alert_key,status,note,updated_at)
            VALUES(?,?,?,?)
            ON CONFLICT(alert_key) DO UPDATE SET
            status=excluded.status,note=excluded.note,updated_at=excluded.updated_at
        """, (key, status, note, datetime.now().isoformat(timespec="seconds")))
        conn.commit()


def make_pdf_unavailable_message():
    return "PDF export is not enabled in this lightweight deployment. Download CSV reports instead."


# --------------------------- APP START ---------------------------
init_db()
if load_data().empty:
    save_rows(make_sample())

df = load_data()
if not df.empty:
    df["date"] = pd.to_datetime(df["date"], errors="coerce")

st.sidebar.title("🩺 EpiDash")
st.sidebar.caption("Advanced Epidemiological Intelligence")
pages = ["Overview", "Data Management", "Forecast Lab", "Risk Intelligence",
         "Alert Center", "Model Evaluation", "Reports", "About"]
page = st.sidebar.radio("Navigate", pages)

with st.sidebar:
    st.divider()
    st.subheader("Global filters")
    districts = ["All"] + sorted(df["district"].dropna().unique().tolist())
    diseases = ["All"] + sorted(df["disease"].dropna().unique().tolist())
    district_filter = st.selectbox("District", districts)
    disease_filter = st.selectbox("Disease", diseases)
    min_d, max_d = df["date"].min().date(), df["date"].max().date()
    date_range = st.date_input("Date range", value=(min_d, max_d), min_value=min_d, max_value=max_d)
    st.caption("All charts and analytical modules use these filters.")

filtered = df.copy()
if district_filter != "All":
    filtered = filtered[filtered["district"] == district_filter]
if disease_filter != "All":
    filtered = filtered[filtered["disease"] == disease_filter]
if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    filtered = filtered[filtered["date"].dt.date.between(date_range[0], date_range[1])]

st.title("EpiDash")
st.caption("AI-assisted epidemiological monitoring, forecasting and analytical decision support. Educational prototype only; not an official public-health system.")

if filtered.empty:
    st.warning("No records match the selected filters. Change the filters or upload more records.")
    st.stop()

# --------------------------- OVERVIEW ---------------------------
if page == "Overview":
    st.markdown("""
    <div style="background:linear-gradient(120deg,rgba(5,32,58,.98),rgba(7,62,101,.94));padding:25px;border-radius:16px;border:1px solid rgba(42,190,255,.42);border-left:6px solid #16B9F5;box-shadow:0 0 28px rgba(0,153,255,.15)">
    <h1 style="margin:0;color:#EAF8FF!important;text-shadow:0 0 16px rgba(0,180,255,.25)">🩺 EpiDash Intelligence Dashboard</h1>
    <p style="margin:8px 0 0;color:#BDEBFF;font-size:18px;font-weight:700">Surveillance • Forecasting • Risk Signals • Model Evaluation</p>
    </div>""", unsafe_allow_html=True)
    st.subheader("Surveillance at a glance")
    total_cases = int(filtered["cases"].sum())
    recovered = int(filtered["recovered"].sum())
    deaths = int(filtered["deaths"].sum())
    districts_count = filtered["district"].nunique()
    recovery_rate = recovered/total_cases*100 if total_cases else 0
    c1,c2,c3,c4,c5 = st.columns(5)
    c1.metric("Reported cases", f"{total_cases:,}")
    c2.metric("Recovered", f"{recovered:,}")
    c3.metric("Reported deaths", f"{deaths:,}")
    c4.metric("Districts", districts_count)
    c5.metric("Recovery share", f"{recovery_rate:.1f}%")
    st.caption("Recovery share is calculated from uploaded aggregate records; it is not a patient-level outcome rate.")
    st.divider()

    left,right = st.columns([1.6,1])
    with left:
        st.subheader("Daily disease activity")
        daily = filtered.groupby(["date","disease"],as_index=False)["cases"].sum()
        fig = px.line(daily,x="date",y="cases",color="disease",markers=False,
                      labels={"date":"Date","cases":"Reported cases","disease":"Disease"})
        fig.update_layout(template="plotly_dark",paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",font=dict(color="#D8EEFF"),hovermode="x unified",margin=dict(l=10,r=10,t=20,b=10))
        st.plotly_chart(fig,use_container_width=True)
    with right:
        st.subheader("Disease contribution")
        disease_mix = filtered.groupby("disease",as_index=False)["cases"].sum()
        fig = px.pie(disease_mix,names="disease",values="cases",hole=.55)
        fig.update_layout(margin=dict(l=5,r=5,t=10,b=5),legend_title="Disease")
        st.plotly_chart(fig,use_container_width=True)

    a,b = st.columns(2)
    with a:
        st.subheader("District comparison")
        by_dist = filtered.groupby("district",as_index=False)["cases"].sum().sort_values("cases",ascending=False)
        st.plotly_chart(px.bar(by_dist,x="district",y="cases",color="cases",color_continuous_scale="Blues"),use_container_width=True)
    with b:
        st.subheader("Monthly case profile")
        monthly = filtered.assign(month=filtered["date"].dt.to_period("M").dt.to_timestamp())
        monthly = monthly.groupby(["month","disease"],as_index=False)["cases"].sum()
        st.plotly_chart(px.area(monthly,x="month",y="cases",color="disease"),use_container_width=True)

    st.subheader("Current analytical signals")
    alerts = get_alerts(filtered)
    anomalies = detect_anomalies(filtered)
    x,y = st.columns(2)
    x.metric("Potential trend alerts", len(alerts))
    y.metric("Latest-day anomaly signals", len(anomalies))
    st.info("Signals are statistical screening results that require human review. They do not establish an outbreak.")

# --------------------------- DATA MANAGEMENT ---------------------------
elif page == "Data Management":
    st.subheader("Dataset management and quality intelligence")
    summary = quality_summary(df)
    a,b,c,d = st.columns(4)
    a.metric("Records",f"{len(df):,}")
    b.metric("Districts",df["district"].nunique())
    c.metric("Diseases",df["disease"].nunique())
    d.metric("Quality checks flagged",sum(v>0 for v in summary.values()))
    st.markdown("#### Data quality checks")
    qcols = st.columns(4)
    for col,(label,value) in zip(qcols,summary.items()):
        col.metric(label,value)
    st.dataframe(pd.DataFrame({"Check":list(summary.keys()),"Count":list(summary.values())}),use_container_width=True,hide_index=True)
    st.download_button("Download current dataset",df.to_csv(index=False).encode(), "epidash_current_data.csv","text/csv")
    st.download_button("Download sample CSV",make_sample().to_csv(index=False).encode(),"epidash_sample_data.csv","text/csv")
    st.divider()
    st.markdown("#### Upload surveillance records")
    st.write("Required columns: date, district, disease, cases, recovered, deaths.")
    uploaded = st.file_uploader("Upload CSV",type=["csv"])
    replace = st.checkbox("Replace all existing records",value=False)
    if uploaded:
        try:
            incoming = clean_data(pd.read_csv(uploaded))
            st.success(f"{len(incoming):,} rows passed validation.")
            st.dataframe(incoming.head(15),use_container_width=True)
            if st.button("Save validated data",type="primary"):
                save_rows(incoming,replace=replace)
                st.success("Records saved. Refreshing dashboard.")
                st.rerun()
        except Exception as exc:
            st.error(f"Upload validation failed: {exc}")
    st.divider()
    st.markdown("#### Recent records")
    st.dataframe(df.sort_values("date",ascending=False).head(100),use_container_width=True,hide_index=True)

# --------------------------- FORECAST LAB ---------------------------
elif page == "Forecast Lab":
    st.subheader("Forecast Lab — multi-model projections")
    st.write("Compare transparent statistical forecasting methods and inspect approximate uncertainty bands.")
    model = st.selectbox("Forecast model",["Ensemble","Linear trend","7-day moving average","Weekly seasonal naive","Exponential smoothing"])
    horizon = st.slider("Forecast horizon (days)",7,30,14)
    hist = daily_series(filtered)
    forecast, error = forecast_with_interval(filtered,horizon,model)
    if error:
        st.warning(error)
    else:
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=hist["date"],y=hist["cases"],name="Historical",mode="lines"))
        fig.add_trace(go.Scatter(x=forecast["Date"],y=forecast["Upper 90% band"],name="Upper band",line=dict(width=0),showlegend=False))
        fig.add_trace(go.Scatter(x=forecast["Date"],y=forecast["Lower 90% band"],name="Approx. 90% interval",fill="tonexty",line=dict(width=0),opacity=.2))
        fig.add_trace(go.Scatter(x=forecast["Date"],y=forecast["Predicted cases"],name=f"{model} forecast",mode="lines+markers",line=dict(dash="dash")))
        fig.update_layout(template="plotly_dark",paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",font=dict(color="#D8EEFF"),hovermode="x unified",yaxis_title="Reported cases",xaxis_title="Date")
        st.plotly_chart(fig,use_container_width=True)
        k1,k2,k3 = st.columns(3)
        k1.metric("Forecast model",model)
        k2.metric("Average projected daily cases",f"{forecast['Predicted cases'].mean():,.1f}")
        k3.metric("Projected total",f"{forecast['Predicted cases'].sum():,.0f}")
        st.dataframe(forecast,use_container_width=True,hide_index=True)
        st.download_button("Download forecast CSV",forecast.to_csv(index=False).encode(),"epidash_forecast.csv","text/csv")
    st.warning("Forecast intervals are approximate empirical residual bands, not calibrated clinical confidence intervals. The models use reported case history only and do not include population, mobility, vaccination, weather or intervention data.")

# --------------------------- RISK INTELLIGENCE ---------------------------
elif page == "Risk Intelligence":
    st.subheader("Regional risk intelligence")
    st.write("A transparent prioritization score combines recent growth, historical deviation and recent case volume. It is a screening aid, not a validated probability of an outbreak.")
    daily = filtered.groupby(["date","district","disease"],as_index=False)["cases"].sum()
    rows=[]
    for (district,disease),g in daily.groupby(["district","disease"]):
        g=g.sort_values("date")
        if len(g)<14: continue
        recent=float(g.tail(7)["cases"].mean())
        prior=float(g.iloc[-14:-7]["cases"].mean())
        hist=g.iloc[:-7]["cases"]
        med=float(hist.median())
        std=float(hist.std(ddof=0))
        growth=max(0,(recent-prior)/prior*100) if prior>0 else (100 if recent>0 else 0)
        deviation=max(0,(recent-med)/(std if std>0 else 1))
        # Weighted transparent score, clipped to 100; not a disease-risk probability.
        score=float(np.clip(.45*min(growth,200)/2 + .35*min(deviation,5)/5*100 + .20*min(recent,100),0,100))
        band="High review priority" if score>=70 else "Moderate review priority" if score>=40 else "Routine monitoring"
        rows.append({"District":district,"Disease":disease,"Risk screening score":round(score,1),
                     "Priority band":band,"7-day average":round(recent,1),"Growth (%)":round(growth,1),
                     "Historical median":round(med,1)})
    risk=pd.DataFrame(rows)
    if risk.empty:
        st.info("At least 14 days of data are needed for risk screening.")
    else:
        risk=risk.sort_values("Risk screening score",ascending=False)
        st.dataframe(risk,use_container_width=True,hide_index=True)
        st.plotly_chart(px.bar(risk,x="District",y="Risk screening score",color="Priority band",
                               hover_data=["Disease","Growth (%)","7-day average"],barmode="group"),use_container_width=True)
        st.download_button("Download risk screening table",risk.to_csv(index=False).encode(),"epidash_risk_screening.csv","text/csv")
    anomalies=detect_anomalies(filtered)
    st.subheader("Robust anomaly screening")
    if anomalies.empty:
        st.success("No latest-day robust high-anomaly signals detected for the selected data.")
    else:
        st.dataframe(anomalies,use_container_width=True,hide_index=True)
    st.caption("The robust anomaly score uses median absolute deviation over prior observations. Sparse, incomplete or synthetic datasets can produce misleading signals.")

# --------------------------- ALERT CENTER ---------------------------
elif page == "Alert Center":
    st.subheader("Alert Center — review and audit")
    alerts=get_alerts(filtered)
    reviews=load_reviews()
    if alerts.empty:
        st.success("No threshold-based review signals for the selected filters.")
    else:
        st.caption(f"{len(alerts)} statistical signal(s) need review.")
        if not reviews.empty:
            alerts["Alert key"]=alerts.apply(alert_key,axis=1)
            alerts=alerts.merge(reviews[["alert_key","status","note","updated_at"]],
                                left_on="Alert key",right_on="alert_key",how="left")
        else:
            alerts["Alert key"]=alerts.apply(alert_key,axis=1)
            alerts["status"]="Open";alerts["note"]="";alerts["updated_at"]=""
        alerts["status"]=alerts["status"].fillna("Open")
        st.dataframe(alerts.drop(columns=["alert_key"],errors="ignore"),use_container_width=True,hide_index=True)
        st.divider()
        st.markdown("#### Review an alert")
        selected=st.selectbox("Select district / disease",alerts["Alert key"].tolist())
        row=alerts[alerts["Alert key"]==selected].iloc[0]
        status=st.selectbox("Review status",["Open","Under review","Reviewed","Dismissed"],
                            index=["Open","Under review","Reviewed","Dismissed"].index(row["status"]))
        note=st.text_area("Reviewer note",value="" if pd.isna(row["note"]) else str(row["note"]))
        if st.button("Save review status",type="primary"):
            save_review(selected,status,note)
            st.success("Review status saved.")
            st.rerun()
        st.download_button("Download alert register",alerts.to_csv(index=False).encode(),"epidash_alert_register.csv","text/csv")
    st.info("Alerts are flags for human review only. Do not use them as automatic public-health instructions.")

# --------------------------- MODEL EVALUATION ---------------------------
elif page == "Model Evaluation":
    st.subheader("Model evaluation and benchmark")
    st.write("Rolling-origin backtesting compares candidate methods on earlier portions of the selected time series.")
    horizon=st.selectbox("Backtest forecast horizon",[3,7,14],index=1)
    hist=daily_series(filtered)
    y=hist["cases"].to_numpy(dtype=float)
    if len(y)<35:
        st.warning("At least 35 daily observations are recommended for a meaningful rolling backtest.")
    else:
        scores=backtest_models(y,horizon=horizon)
        st.dataframe(scores,use_container_width=True,hide_index=True)
        if not scores.empty:
            best=scores.iloc[0]
            st.success(f"Lowest MAE in this backtest: {best['Model']} (MAE {best['MAE']}).")
            fig=px.bar(scores,x="Model",y="MAE",color="Model",title="Rolling backtest — lower MAE is better")
            st.plotly_chart(fig,use_container_width=True)
            st.download_button("Download model benchmark",scores.to_csv(index=False).encode(),"epidash_model_benchmark.csv","text/csv")
    st.caption("Metrics: MAE and RMSE measure error in cases; MAPE is percentage error with a floor for zero actuals; MASE scales errors against a naive one-step benchmark. Results depend on data quality and test-window design. No model is guaranteed to outperform a research paper.")

# --------------------------- REPORTS ---------------------------
elif page == "Reports":
    st.subheader("Analytical report exports")
    st.write("Download filtered records, alert signals, anomaly flags and forecast outputs for academic review.")
    alerts=get_alerts(filtered)
    anomalies=detect_anomalies(filtered)
    hist=daily_series(filtered)
    horizon=st.slider("Report forecast horizon",7,30,14)
    model=st.selectbox("Report forecast model",["Ensemble","Linear trend","7-day moving average","Weekly seasonal naive","Exponential smoothing"])
    forecast,_=forecast_with_interval(filtered,horizon,model)
    c1,c2=st.columns(2)
    c1.download_button("Download surveillance records",filtered.to_csv(index=False).encode(),"epidash_surveillance.csv","text/csv")
    c2.download_button("Download alert signals",alerts.to_csv(index=False).encode() if not alerts.empty else b"","epidash_alerts.csv","text/csv")
    c3,c4=st.columns(2)
    c3.download_button("Download anomaly signals",anomalies.to_csv(index=False).encode() if not anomalies.empty else b"","epidash_anomalies.csv","text/csv")
    c4.download_button("Download forecast",forecast.to_csv(index=False).encode() if not forecast.empty else b"","epidash_forecast.csv","text/csv")
    st.subheader("District and disease summary")
    summary=filtered.groupby(["district","disease"],as_index=False).agg(
        total_cases=("cases","sum"),total_recovered=("recovered","sum"),total_deaths=("deaths","sum"))
    st.dataframe(summary,use_container_width=True,hide_index=True)
    st.download_button("Download summary",summary.to_csv(index=False).encode(),"epidash_summary.csv","text/csv")

# --------------------------- ABOUT ---------------------------
elif page == "About":
    st.subheader("Project architecture and responsible-use notes")
    st.markdown("""
    **EPIDASH — AI-Powered Epidemiological Disease Surveillance, Prediction and Analytics System**

    **Core modules**
    - Data ingestion, schema validation and duplicate protection.
    - Interactive surveillance dashboard and district/disease comparisons.
    - Multi-method forecasting with an ensemble baseline.
    - Approximate residual-based prediction bands.
    - Rolling-origin model evaluation (MAE, RMSE, MAPE and MASE).
    - Robust anomaly screening and transparent regional prioritization.
    - Alert review workflow with persistent status and reviewer notes.
    - CSV exports for reproducible academic analysis.

    **Technology:** Python, Streamlit, Pandas, NumPy, Plotly and SQLite.

    **Research distinction:** This implementation adds operational analytics and model evaluation around the supplied dataset. It does not reproduce a full physics-informed neural network (PINN), and it does not establish that its forecasts outperform the referenced paper. A fair comparison requires the same datasets, train/test splits, baselines, metrics and reproducible experiments.

    **Limitations:** The application uses aggregate reported records. It does not have patient-level data, population denominators, mobility, vaccination, hospitalization, weather or intervention variables unless these are added to the data model. Forecasts and scores are exploratory estimates, not validated outbreak probabilities or public-health recommendations.

    **Privacy and safety:** Use synthetic or properly de-identified data for demonstrations. A real deployment requires privacy controls, access management, security review, data governance and expert validation.
    """)
    st.info("For your academic presentation, describe this as an advanced research prototype and clearly separate implemented features from future research work.")

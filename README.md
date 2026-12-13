# EPIDASH — AI-Powered Epidemiological Disease Surveillance, Prediction and Analytics System

A GitHub-ready academic prototype built with Python, Streamlit, Pandas, NumPy, Plotly and SQLite.

## Live Demo

Try the deployed EpiDash application:

https://epidash-dharani.streamlit.app/

## Dashboard Preview

EpiDash provides an interactive dashboard for monitoring disease cases, comparing district-level data, viewing historical trends, and identifying unusual increases.

## Features
- Interactive disease surveillance dashboard
- CSV upload with schema and value validation
- District and disease filters
- Historical case-trend visualizations
- Simple short-term linear trend estimate
- Threshold-based unusual-increase alerts
- CSV report downloads
- Local SQLite storage
- Included synthetic sample dataset

## Project structure
```text
EPIDASH/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
└── data/
    └── sample_surveillance.csv
```

## Setup (Windows)
1. Install Python 3.10 or newer.
2. Download or clone this repository.
3. Open PowerShell in the project folder.
4. Create a virtual environment:
   ```powershell
   py -m venv .venv
   ```
5. Activate it:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```
6. Install dependencies:
   ```powershell
   python -m pip install -r requirements.txt
   ```
7. Run:
   ```powershell
   python -m streamlit run app.py
   ```

If PowerShell blocks activation, you can run Streamlit without activating the environment:
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

## CSV format
Your CSV must contain these exact column names:

| Column | Meaning |
|---|---|
| `date` | Date in a recognizable format |
| `district` | District/region name |
| `disease` | Disease name |
| `cases` | Reported cases (integer or numeric) |
| `recovered` | Recovered count |
| `deaths` | Reported deaths |

A sample CSV is included in `data/sample_surveillance.csv`. You can also download a sample from the app.

## Upload to GitHub
1. Create a new repository on GitHub named `EPIDASH`.
2. Extract this ZIP file.
3. Open the extracted `EPIDASH_GitHub_Project` folder.
4. Upload the files and the `data` folder to the repository, or use Git:
   ```bash
   git init
   git add .
   git commit -m "Initial EPIDASH project"
   git branch -M main
   git remote add origin https://github.com/YOUR-USERNAME/EPIDASH.git
   git push -u origin main
   ```

## Important academic and data note
The included dataset is synthetic and intended only for demonstration. The trend estimate is a simple baseline, and alerts are statistical flags requiring human review. This application is not a diagnostic tool and must not be used for real clinical or public-health decisions. Do not upload identifiable patient information to a public GitHub repository.

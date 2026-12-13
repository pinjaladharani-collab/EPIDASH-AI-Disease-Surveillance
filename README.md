# EpiDash

AI-assisted epidemiological monitoring using uploaded surveillance data. This is an educational prototype, not a clinical or public-health decision system.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-Web_App-red)
![License](https://img.shields.io/badge/License-MIT-green)
![Status](https://img.shields.io/badge/Status-Educational_Prototype-orange)

### 🩺 EpiDash Dashboard

**Epidemiological Disease Surveillance, Prediction & Analytics**
## Dashboard Preview

Explore the live EpiDash application:

🚀 **[Open EpiDash Live Dashboard](https://epidash-dharani.streamlit.app/)**

The dashboard includes:
- 📊 Surveillance Overview and key metrics
- 📈 Monthly Disease Trends
- 🗺️ District-wise Disease Surveillance
- 🔍 Comparative Disease Analysis
- 📉 Trend Prediction
- ⚠️ Outbreak Alerts
- 📄 Report Generation
- 
## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Streamlit | Interactive web application |
| Pandas | Data processing and analysis |
| NumPy | Numerical calculations |
| Plotly | Interactive charts and visualizations |
| SQLite | Database management |
| GitHub | Source code management |
| Streamlit Community Cloud | Application deployment |

## Key Features

1. **Disease Surveillance:** Monitor reported disease cases across different districts.
2. **Data Management:** Upload, validate, and manage surveillance datasets.
3. **Interactive Dashboard:** Display important statistics using charts and visualizations.
4. **Disease Trend Analysis:** Analyze monthly disease trends.
5. **Trend Prediction:** Estimate future case trends using a basic linear regression approach.
6. **Outbreak Alerts:** Identify unusual increases in reported cases for further review.
7. **District-wise Analysis:** Compare disease cases across districts.
8. **Report Generation:** Generate downloadable surveillance reports.
   
## Project Workflow

1. **Data Upload:** Users upload disease surveillance data in CSV format.
2. **Data Validation:** The system checks the uploaded data for required columns and valid values.
3. **Data Processing:** Pandas and NumPy process and organize the surveillance records.
4. **Database Storage:** SQLite stores the processed surveillance data.
5. **Data Visualization:** Plotly displays disease trends and district-wise comparisons.
6. **Trend Prediction:** The system estimates future disease trends using a basic linear regression approach.
7. **Outbreak Alerts:** Statistical checks identify unusual increases for further investigation.
8. **Report Generation:** Users can generate reports from the available surveillance data.

## Project Objectives

- To develop an interactive disease surveillance web application.
- To simplify the management of disease surveillance datasets.
- To analyze disease patterns across different districts.
- To visualize monthly disease trends through interactive charts.
- To estimate future disease trends using basic prediction techniques.
- To identify unusual increases in reported cases for further investigation.
- To generate useful reports from surveillance data.
- To provide an accessible educational prototype for understanding epidemiological data analysis.

## Installation and Setup

### Prerequisites

- Python 3.10 or later
- Git
- A web browser

### Step 1: Clone the Repository

```bash
git clone https://github.com/pinjaladharani-collab/EPIDASH-AI-Disease-Surveillance.git
```

### Step 2: Open the Project Folder

```bash
cd EPIDASH-AI-Disease-Surveillance
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Run the Application

```bash
streamlit run app.py
```
## Project Structure

```text
EPIDASH-AI-Disease-Surveillance/
│
├── data/
│   └── sample_surveillance.csv
│
├── app.py
├── requirements.txt
├── README.md
├── LICENSE
└── .gitignore
```

### File Description

| File/Folder | Description |
|---|---|
| data/ | Contains sample surveillance data |
| app.py | Main Streamlit application |
| requirements.txt | Required Python libraries |
| README.md | Project documentation |
| LICENSE | Project license |
| .gitignore | Files excluded from Git tracking |
The application will open in your web browser.
## Future Enhancements

- Integrate advanced machine learning models for improved trend forecasting.
- Develop interactive geographical disease distribution maps.
- Add automated email notifications for unusual case increases.
- Support real-time surveillance data integration.
- Improve dashboard customization and visualization.
- Add role-based access for different users.
- Enhance data security and privacy features.
- Support additional disease categories and geographical regions.

## Expected Impact

EpiDash aims to demonstrate how data analytics, visualization, and predictive techniques can support the understanding of epidemiological disease patterns.

## Project Scope and Limitations

EpiDash is an academic educational prototype. Its predictions and alerts are not clinically validated and must not be used as the basis for real-world public-health decisions.

### Surveillance Overview

Monitor reported cases, recovery records and district-level disease trends.

📊 Reported Cases: **28,146**

💚 Recovered: **20,851**

⚕️ Reported Deaths: **0**

📍 Districts Covered: **5**

---

### 📈 Monthly Disease Trends

---

### 🗺️ District-wise Disease Surveillance

---

### 📊 Comparative Disease Analysis

## Project Information

**Project Title:** EPIDASH: AI-Powered Epidemiological Disease Surveillance, Prediction and Analytics System

**Project Type:** Academic Project

**Domain:** Artificial Intelligence and Machine Learning

**Programming Language:** Python

**Application Framework:** Streamlit

**Database:** SQLite

**Project Status:** Educational Prototype

## Developer

**Dharani Pinjala**

B.Tech – Artificial Intelligence and Machine Learning

PACE Institute of Technology and Sciences

## Disclaimer

EpiDash is developed for academic and educational purposes. The sample data, predictions, and alerts are illustrative. This application is not a clinically validated disease surveillance system and should not be used for actual public-health decisions.
## Acknowledgements

We would like to express our sincere gratitude to:

- **PACE Institute of Technology and Sciences** for providing the academic environment and support.
- **Project Guide:** Dr. K. Harshavardhan Reddy for guidance and valuable suggestions.
- The Python and Streamlit communities for providing useful documentation and development resources.
- The open-source developer community for the libraries and tools used in this project.

## Conclusion

EpiDash demonstrates an educational approach to epidemiological data management, visualization, trend estimation, and statistical alert generation using Python and Streamlit.

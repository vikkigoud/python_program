# 📊 Survey Result Explorer (StudentLife Hack · Project #92)

A beginner-friendly **pure-Python** web app (Streamlit – no HTML/CSS/JS needed) to
clean a small student-survey dataset and visualise response counts.

## Run it
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py          # or: streamlit run app.py
```
It opens at http://localhost:8501

## Features (mapped to the brief)
| Brief requirement | Where |
|---|---|
| Menu-driven interface | sidebar menu in `app.py` |
| Defensive input validation | `survey/models.py` (`validate_record`) – used by form, import and loader |
| Core logic: clean dataset | `survey/cleaning.py` (normalise, de-duplicate, flag anomalies) |
| Local persistence (JSON/CSV) | `survey/storage.py` → `data/survey_data.json` (atomic save, corrupt-file recovery) |
| Search / filter | **Browse & Search** page, `analytics.search` |
| Executive summary | **Dashboard**, `analytics.summarize` |
| Matplotlib charts | `survey/plots.py` (5 charts, PNG download) |
| Markdown / TXT audit / CSV export | `survey/reports.py`, **Reports & Export** page |
| Threshold warnings | `analytics.warnings` (shown on Dashboard) |
| Bulk CSV import + error log | **Import CSV** page, `storage.parse_csv_import` |

## Demo script
1. Dashboard → show status, warnings, trends.
2. Add Response → type age `abc`, sleep `30` → see validation errors → fix → save.
3. Clean Data → remove the 2 seeded duplicates.
4. Charts → show visuals.
5. Stop the app (Ctrl+C), re-run → data is still there (persistence).
6. Import CSV → upload `data/sample_messy_import.csv` → see error log → import valid rows.
7. Reports & Export → download Markdown report.

## Project layout
```
main.py                 Entry point (python main.py)
app.py                  Streamlit UI
survey/                 models, storage, cleaning, analytics, plots, reports
data/sample_survey.*    40 sample records (CSV + JSON, incl. boundary cases & duplicates)
data/sample_messy_import.csv   bad rows to demo import validation
```
Delete `data/survey_data.json` (or press *Reset to sample data*) to start fresh.

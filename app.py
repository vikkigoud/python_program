"""Survey Result Explorer - Streamlit app.  Run:  streamlit run app.py"""
from datetime import date

import pandas as pd
import streamlit as st

from survey import analytics, cleaning, plots, reports, storage
from survey.models import DEPARTMENTS, FIELDS, RECOMMEND, LIMITS, validate_record

st.set_page_config(page_title="Survey Result Explorer", page_icon="📊", layout="wide")

# ---------------------------------------------------------------- state ----
if "records" not in st.session_state:
    st.session_state.records, st.session_state.load_msg = storage.load_records()
    storage.log_action(f"App started - {st.session_state.load_msg}")


def commit(records: list[dict], action: str) -> None:
    """Single place where data is changed: update memory, save to disk, log."""
    st.session_state.records = records
    storage.save_records(records)
    storage.log_action(action)


def df_of(records):
    return pd.DataFrame(records, columns=FIELDS)


records = st.session_state.records

# -------------------------------------------------------------- sidebar ----
st.sidebar.title("📊 Survey Result Explorer")
st.sidebar.caption("StudentLife Hack · Project #92")
page = st.sidebar.radio("Menu", [
    "🏠 Dashboard", "➕ Add Response", "🔎 Browse & Search", "🧹 Clean Data",
    "📈 Charts", "📤 Reports & Export", "📥 Import CSV"])
st.sidebar.divider()
st.sidebar.metric("Records stored", len(records))
st.sidebar.caption(st.session_state.load_msg)
if st.sidebar.button("↩ Reset to sample data"):
    recs, _ = storage._sanitise(storage._read_json_list(storage.SAMPLE_JSON))
    commit(recs, "Reset dataset to sample data")
    st.rerun()

# ------------------------------------------------------------ dashboard ----
if page.endswith("Dashboard"):
    st.title("🏠 Executive Summary")
    s = analytics.summarize(records)
    if not s["total"]:
        st.info("No data yet. Add a response or import a CSV.")
        st.stop()
    badge = {"Healthy": "🟢", "Needs attention": "🟠", "Critical": "🔴"}[s["status"]]
    st.subheader(f"Status: {badge} {s['status']}")
    c = st.columns(5)
    c[0].metric("Responses", s["total"])
    c[1].metric("Avg satisfaction", f"{s['avg_satisfaction']} / 5")
    c[2].metric("Avg stress", f"{s['avg_stress']} / 10")
    c[3].metric("Avg sleep", f"{s['avg_sleep']} h")
    c[4].metric("Would recommend", f"{round(100*s['recommend_counts']['Yes']/s['total'])}%")

    left, right = st.columns([1, 1])
    with left:
        st.markdown("#### ⚠️ Warnings")
        w = analytics.warnings(records)
        if not w:
            st.success("No threshold warnings.")
        for level, msg in w:
            {"critical": st.error, "warning": st.warning, "info": st.info}[level](msg)
    with right:
        st.markdown("#### 📌 Key trends")
        for t in s["trends"]:
            st.markdown(f"- {t}")
    st.markdown("#### By department")
    st.dataframe(pd.DataFrame(s["by_department"]).T.rename_axis("Department"))

# --------------------------------------------------------------- add -------
elif page.endswith("Add Response"):
    st.title("➕ Add a survey response")
    st.caption("Try typing bad values (e.g. age = 'abc' or sleep = 30) to see the validation.")
    with st.form("add_form", clear_on_submit=False):
        c1, c2 = st.columns(2)
        d = c1.date_input("Date", value=date.today(), max_value=date.today())
        age = c2.text_input("Age (16-60)", value="20")
        year = c1.selectbox("Year of study", [1, 2, 3, 4, 5])
        dept = c2.selectbox("Department", DEPARTMENTS)
        sleep = c1.text_input("Sleep hours per night (0-16)", value="7")
        stress = c2.slider("Stress level", 1, 10, 5)
        sat = c1.slider("Overall satisfaction", 1, 5, 3)
        rec = c2.radio("Would you recommend it?", RECOMMEND, horizontal=True)
        comment = st.text_area("Comment (optional, max 300 chars)")
        submitted = st.form_submit_button("Save response", type="primary")
    if submitted:
        rec_obj, errs = validate_record({
            "date": d, "age": age, "year": year, "department": dept,
            "sleep_hours": sleep, "stress_level": stress, "satisfaction": sat,
            "recommend": rec, "comment": comment})
        if errs:
            st.error("Please fix the following:")
            for e in errs:
                st.markdown(f"- {e}")
        else:
            row = rec_obj.to_dict()
            row["id"] = storage.next_id(records)
            commit(records + [row], f"Added response #{row['id']} ({row['department']})")
            st.success(f"Saved as response #{row['id']}. It will still be here after a restart.")
            records = st.session_state.records

# -------------------------------------------------------------- browse -----
elif page.endswith("Browse & Search"):
    st.title("🔎 Browse & Search")
    c = st.columns([2, 2, 1, 1, 2])
    kw = c[0].text_input("Keyword (any field / comment)")
    dept = c[1].selectbox("Department", ["All"] + DEPARTMENTS)
    yr = c[2].selectbox("Year", ["All", 1, 2, 3, 4, 5])
    rc = c[3].selectbox("Recommend", ["All"] + RECOMMEND)
    sr = c[4].slider("Satisfaction", 1, 5, (1, 5))
    found = analytics.search(records, kw, None if dept == "All" else dept,
                             None if yr == "All" else yr,
                             None if rc == "All" else rc, sr)
    st.write(f"**{len(found)}** of {len(records)} records match.")
    if found:
        page_size = st.selectbox("Rows per page", [10, 20, 50], index=0)
        pages = max(1, -(-len(found) // page_size))
        pg = st.number_input("Page", 1, pages, 1)
        chunk = found[(pg - 1) * page_size: pg * page_size]
        st.dataframe(df_of(chunk), hide_index=True)
        st.caption(f"Page {pg} of {pages}")
        with st.expander("🗑 Delete records"):
            ids = st.multiselect("Choose record IDs to delete", [r["id"] for r in found])
            if ids and st.button("Delete selected", type="primary"):
                commit([r for r in records if r["id"] not in ids],
                       f"Deleted record(s) {ids}")
                st.rerun()

# --------------------------------------------------------------- clean -----
elif page.endswith("Clean Data"):
    st.title("🧹 Clean the dataset")
    st.write("Re-validates every record, removes duplicates and flags anomalies.")
    drop = st.checkbox("Also remove anomalous entries (otherwise they are only flagged)")
    cleaned, rep = cleaning.clean_dataset(records, drop_anomalies=drop)
    c = st.columns(4)
    c[0].metric("Records in", rep["input"])
    c[1].metric("Duplicates", len(rep["duplicates"]))
    c[2].metric("Invalid", len(rep["invalid"]))
    c[3].metric("Records out", rep["output"])
    if rep["duplicates"]:
        st.warning(f"Duplicate record IDs to remove: {rep['duplicates']}")
    if rep["invalid"]:
        st.error("Invalid records:")
        st.dataframe(pd.DataFrame(rep["invalid"]), hide_index=True)
    if rep["anomalies_flagged"]:
        st.info("Anomalies flagged:")
        st.dataframe(pd.DataFrame(rep["anomalies_flagged"]), hide_index=True)
    if not (rep["duplicates"] or rep["invalid"] or rep["normalised"] or rep["anomalies_dropped"]):
        st.success("Nothing to clean - dataset is already tidy.")
    elif st.button("Apply cleaning", type="primary"):
        commit(cleaned, f"Cleaned dataset: {rep['input']} -> {rep['output']} records "
                        f"({len(rep['duplicates'])} duplicates, {len(rep['invalid'])} invalid, "
                        f"{len(rep['anomalies_dropped'])} anomalies removed)")
        st.rerun()

# -------------------------------------------------------------- charts -----
elif page.endswith("Charts"):
    st.title("📈 Visual summaries")
    if not records:
        st.info("No data to plot yet.")
        st.stop()
    chosen = st.multiselect("Charts to show", list(plots.ALL_CHARTS),
                            default=list(plots.ALL_CHARTS))
    cols = st.columns(2)
    for i, name in enumerate(chosen):
        fig = plots.ALL_CHARTS[name](records)
        with cols[i % 2]:
            st.pyplot(fig)
            st.download_button(f"⬇ {name} (PNG)", plots.fig_to_png(fig),
                               file_name=name.lower().replace(" ", "_") + ".png",
                               mime="image/png", key=f"dl_{i}")

# ------------------------------------------------------------- reports -----
elif page.endswith("Reports & Export"):
    st.title("📤 Reports & export")
    md = reports.markdown_report(records)
    audit = storage.read_audit()
    c = st.columns(5)
    c[0].download_button("Summary (.md)", md, "summary.md", "text/markdown")
    c[1].download_button("Audit log (.txt)", reports.text_audit_log(records, audit),
                         "audit_log.txt", "text/plain")
    c[2].download_button("Summary (.csv)", reports.csv_summary(records), "summary.csv", "text/csv")
    c[3].download_button("All data (.csv)", storage.records_to_csv(records), "survey_data.csv", "text/csv")
    import json as _json
    c[4].download_button("All data (.json)", _json.dumps(records, indent=2),
                         "survey_data.json", "application/json")
    t1, t2 = st.tabs(["Markdown preview", "Activity log"])
    t1.markdown(md)
    t2.code("\n".join(audit) or "(no activity yet)")

# -------------------------------------------------------------- import -----
elif page.endswith("Import CSV"):
    st.title("📥 Bulk import")
    st.write("Required columns: `date, age, year, department, sleep_hours, stress_level, "
             "satisfaction, recommend` (optional: `comment`).")
    try:
        with open(storage.DATA_DIR / "sample_messy_import.csv", "rb") as fh:
            st.download_button("Download a sample messy CSV to try", fh.read(),
                               "sample_messy_import.csv", "text/csv")
    except OSError:
        pass
    up = st.file_uploader("Choose a CSV file", type="csv")
    if up is not None:
        try:
            text = up.getvalue().decode("utf-8-sig")
        except UnicodeDecodeError:
            st.error("Could not read file - please save it as UTF-8 CSV.")
            st.stop()
        valid, errors = storage.parse_csv_import(text)
        c = st.columns(2)
        c[0].metric("Valid rows", len(valid))
        c[1].metric("Rows with errors", len(errors))
        if errors:
            st.error("Row-by-row error log (line numbers include the header row):")
            st.dataframe(pd.DataFrame(errors), hide_index=True)
        if valid:
            st.success("Valid rows ready to import:")
            st.dataframe(df_of(valid).drop(columns="id"), hide_index=True)
            if st.button(f"Import {len(valid)} valid rows", type="primary"):
                new, nid = [], storage.next_id(records)
                for row in valid:
                    row["id"] = nid
                    nid += 1
                    new.append(row)
                commit(records + new, f"Imported {len(new)} rows from {up.name} "
                                      f"({len(errors)} rejected)")
                st.rerun()

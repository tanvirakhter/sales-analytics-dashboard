import io
import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st

st.set_page_config(page_title="CSV Explorer", page_icon="📊", layout="wide")

st.title("📊 CSV Upload & Data Explorer (Localhost)")
st.caption("Upload a CSV, preview, clean basics, run quick EDA, and download outputs.")

# ---------- Upload ----------
uploaded = st.file_uploader("Upload a CSV file", type=["csv"])

if uploaded is None:
    st.info("Upload a CSV to begin.")
    st.stop()

# ---------- Read ----------
# Options
with st.sidebar:
    st.header("Import settings")
    sep = st.selectbox("Separator", [",", ";", "\t", "|"], index=0)
    encoding = st.selectbox("Encoding", ["utf-8", "latin1", "utf-16"], index=0)
    na_values_text = st.text_input("Treat these as NA (comma-separated)", value="")
    n_rows_preview = st.slider("Rows to preview", 10, 500, 50)

na_values = [x.strip() for x in na_values_text.split(",") if x.strip()] or None

def load_csv(file, sep, na_values):
    for enc in ["utf-8", "latin1", "cp1252"]:
        try:
            return pd.read_csv(file, sep=sep, encoding=enc, na_values=na_values)
        except:
            continue
    raise ValueError("Unable to decode file")

df = load_csv(uploaded, sep, na_values)


# ---------- Tabs ----------
tab1, tab2, tab3, tab4 = st.tabs(["Preview", "Summary", "Cleaning", "Charts"])

# ---------- Preview ----------
with tab1:
    st.subheader("Data Preview")
    st.write(f"**Rows:** {len(df):,}  |  **Columns:** {df.shape[1]:,}")
    st.dataframe(df.head(n_rows_preview), use_container_width=True)

    st.subheader("Column types")
    dtypes_df = pd.DataFrame({"column": df.columns, "dtype": [str(t) for t in df.dtypes]})
    st.dataframe(dtypes_df, use_container_width=True)

# ---------- Summary ----------
with tab2:
    st.subheader("Missing values")
    miss = df.isna().sum().sort_values(ascending=False)
    miss_df = pd.DataFrame({"missing_count": miss, "missing_%": (miss / len(df) * 100).round(2)})
    st.dataframe(miss_df, use_container_width=True)

    st.subheader("Numeric summary")
    num_cols = df.select_dtypes(include="number").columns.tolist()
    if num_cols:
        st.dataframe(df[num_cols].describe().T, use_container_width=True)
    else:
        st.info("No numeric columns found.")

    st.subheader("Categorical summary")
    cat_cols = df.select_dtypes(exclude="number").columns.tolist()
    if cat_cols:
        col = st.selectbox("Choose a categorical column", cat_cols)
        vc = df[col].astype("string").value_counts(dropna=False).head(30)
        st.dataframe(vc.to_frame("count"), use_container_width=True)
    else:
        st.info("No categorical columns found.")

# ---------- Cleaning ----------
with tab3:
    st.subheader("Basic Cleaning Tools")

    clean_df = df.copy()

    c1, c2, c3 = st.columns(3)
    with c1:
        drop_duplicates = st.checkbox("Drop duplicates", value=True)
    with c2:
        trim_strings = st.checkbox("Trim whitespace in text columns", value=True)
    with c3:
        try_parse_dates = st.checkbox("Try parse date columns (auto)", value=False)

    # Apply cleaning
    if drop_duplicates:
        clean_df = clean_df.drop_duplicates()

    if trim_strings:
        text_cols = clean_df.select_dtypes(include=["object", "string"]).columns
        for c in text_cols:
            clean_df[c] = clean_df[c].astype("string").str.strip()

    if try_parse_dates:
        # attempt parse object cols as datetime if they look like dates
        obj_cols = clean_df.select_dtypes(include=["object", "string"]).columns
        for c in obj_cols:
            sample = clean_df[c].dropna().astype("string").head(50)
            # heuristic: only try if the sample has digits and separators common to dates
            if sample.str.contains(r"\d").mean() > 0.6 and sample.str.contains(r"[-/]").mean() > 0.4:
                parsed = pd.to_datetime(clean_df[c], errors="coerce", dayfirst=True)
                # if enough parse success, keep it
                if parsed.notna().mean() > 0.6:
                    clean_df[c] = parsed

    st.write(f"**After cleaning:** Rows {len(clean_df):,} | Columns {clean_df.shape[1]:,}")
    st.dataframe(clean_df.head(n_rows_preview), use_container_width=True)

    st.subheader("Download cleaned CSV")
    csv_bytes = clean_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "⬇️ Download cleaned_data.csv",
        data=csv_bytes,
        file_name="cleaned_data.csv",
        mime="text/csv",
    )

# ---------- Charts ----------
with tab4:
    st.subheader("Quick Charts")

    num_cols = df.select_dtypes(include="number").columns.tolist()
    if not num_cols:
        st.info("No numeric columns to plot.")
        st.stop()

    chart_type = st.selectbox("Chart type", ["Histogram", "Boxplot", "Line (needs date column)"])
    y_col = st.selectbox("Numeric column", num_cols)

    if chart_type == "Histogram":
        bins = st.slider("Bins", 5, 100, 30)
        fig = plt.figure()
        plt.hist(df[y_col].dropna(), bins=bins)
        plt.title(f"Histogram: {y_col}")
        plt.xlabel(y_col)
        plt.ylabel("Count")
        st.pyplot(fig)

    elif chart_type == "Boxplot":
        fig = plt.figure()
        plt.boxplot(df[y_col].dropna(), vert=True)
        plt.title(f"Boxplot: {y_col}")
        plt.ylabel(y_col)
        st.pyplot(fig)

    else:  # Line
        # find date-like columns
        date_candidates = [c for c in df.columns if "date" in c.lower() or "time" in c.lower()]
        date_col = st.selectbox("Date/time column", date_candidates if date_candidates else df.columns.tolist())

        tmp = df[[date_col, y_col]].copy()
        tmp[date_col] = pd.to_datetime(tmp[date_col], errors="coerce", dayfirst=True)
        tmp = tmp.dropna(subset=[date_col, y_col]).sort_values(date_col)

        if tmp.empty:
            st.error("Could not parse the selected date column (no valid dates). Try another column.")
        else:
            freq = st.selectbox("Resample frequency", ["D", "W", "M"])
            series = tmp.set_index(date_col)[y_col].resample(freq).sum()

            fig = plt.figure()
            plt.plot(series.index, series.values)
            plt.title(f"{y_col} over time ({freq})")
            plt.xlabel("Date")
            plt.ylabel(y_col)
            st.pyplot(fig)

# ---------- Footer ----------
st.caption("Tip: Put this on GitHub as a mini tool: **CSV Explorer**. Recruiters love small usable apps.")

import numpy as np
from flask import Flask, render_template, request, redirect, url_for, send_file, jsonify
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
import os
from groq import Groq
import chardet

app = Flask(__name__)

# ── Paste your API key here ────────────────────────────
import os
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")

# ── Load ANY file (messy or clean) ────────────────────
def load_any_file(filepath):
    ext = filepath.rsplit(".", 1)[-1].lower()

    # Excel files
    if ext in ["xlsx", "xls"]:
        try:
            return pd.read_excel(filepath)
        except Exception as e:
            raise ValueError(f"Could not read Excel file: {e}")

    # CSV — try multiple encodings + delimiters
    encodings = ["utf-8", "utf-8-sig", "latin-1", "cp1252"]
    delimiters = [",", ";", "\t", "|"]

    # Auto-detect encoding
    with open(filepath, "rb") as f:
        raw = f.read()
        detected = chardet.detect(raw)
        detected_enc = detected.get("encoding", "utf-8")
        if detected_enc and detected_enc not in encodings:
            encodings.insert(0, detected_enc)

    for encoding in encodings:
        for delimiter in delimiters:
            try:
                df = pd.read_csv(filepath, encoding=encoding,
                                 sep=delimiter, on_bad_lines="skip")
                if len(df.columns) > 1:
                    # Clean column names
                    df.columns = df.columns.str.strip()
                    # Strip whitespace from string columns
                    for col in df.select_dtypes(include="object").columns:
                        df[col] = df[col].str.strip()
                    return df
            except Exception:
                continue

    raise ValueError("Could not read file. Please check the format.")


# ── Detect column types ────────────────────────────────
def detect_columns(df):
    numeric_cols = df.select_dtypes(include=["int64","float64"]).columns.tolist()
    categorical_cols = [
        col for col in df.select_dtypes(include=["object"]).columns
        if df[col].nunique() < 30
    ]
    return numeric_cols, categorical_cols


# ── Generate charts ────────────────────────────────────
def get_chart_data(df):
    numeric_cols, categorical_cols = detect_columns(df)
    charts = []

    for col in categorical_cols[:5]:
        top = df[col].value_counts().head(10)
        charts.append({
            "title": col,
            "labels": [str(x) for x in top.index.tolist()],
            "values": [int(x) for x in top.values.tolist()],
        })

    for col in numeric_cols[:4]:
        data = df[col].dropna()
        counts, bins = np.histogram(data, bins=12)
        labels = [f"{float(bins[i]):.1f}" for i in range(len(counts))]
        charts.append({
            "title": col,
            "labels": labels,
            "values": [int(x) for x in counts.tolist()],
        })

    return charts


# ── Build summary ──────────────────────────────────────
def get_summary(df):
    numeric_cols, categorical_cols = detect_columns(df)
    missing = df.isnull().sum()
    missing = missing[missing > 0].to_dict()
    numeric_stats = None
    if numeric_cols:
        numeric_stats = df[numeric_cols].describe().round(2).to_html(
            classes="stats-table", border=0)
    top_values = {}
    for col in categorical_cols[:6]:
        top_values[col] = df[col].value_counts().head(5).to_dict()
    return {
        "rows": f"{len(df):,}",
        "cols": len(df.columns),
        "columns": df.columns.tolist(),
        "missing": missing,
        "numeric_stats": numeric_stats,
        "top_values": top_values
    }


# ── Export Excel report ────────────────────────────────
def export_report(df):
    numeric_cols, categorical_cols = detect_columns(df)
    with pd.ExcelWriter("report.xlsx", engine="openpyxl") as writer:
        df.head(100).to_excel(writer, sheet_name="Raw Data", index=False)
        if numeric_cols:
            df[numeric_cols].describe().round(2).to_excel(
                writer, sheet_name="Numeric Stats")
        for col in categorical_cols[:5]:
            vc = df[col].value_counts().reset_index()
            vc.columns = [col, "Count"]
            vc.to_excel(writer, sheet_name=col[:25], index=False)
        missing = df.isnull().sum().reset_index()
        missing.columns = ["Column", "Missing Values"]
        missing.to_excel(writer, sheet_name="Missing Values", index=False)


# ── AI Insights via Claude ─────────────────────────────
def get_ai_insights(df, filename):
    numeric_cols, categorical_cols = detect_columns(df)

    summary_text = f"""
Dataset name: {filename}
Total rows: {len(df):,}
Total columns: {len(df.columns)}
Column names: {df.columns.tolist()}
Missing values: {df.isnull().sum().to_dict()}
"""
    if numeric_cols:
        summary_text += f"\nNumeric stats:\n{df[numeric_cols].describe().round(2).to_string()}"

    for col in categorical_cols[:4]:
        summary_text += f"\n\n{col} top values: {df[col].value_counts().head(5).to_dict()}"

    client = Groq(api_key=GROQ_API_KEY)

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{
            "role": "user",
            "content": f"""You are a senior data analyst. Analyze this dataset and respond in this exact format:

## 🔍 Key Insights
- [insight 1]
- [insight 2]
- [insight 3]
- [insight 4]

## ✅ What the Company SHOULD Do
- [recommendation 1]
- [recommendation 2]
- [recommendation 3]

## ❌ What the Company Should NOT Do
- [warning 1]
- [warning 2]
- [warning 3]

## 📋 Data Quality Assessment
[2-3 sentences about data quality, missing values, and reliability]

Be specific and base everything on the actual data.

Dataset summary:
{summary_text}"""
        }],
        max_tokens=1500
    )

    return response.choices[0].message.content


# ── Routes ─────────────────────────────────────────────
@app.route("/", methods=["GET", "POST"])
def upload():
    error = None
    if request.method == "POST":
        file = request.files["file"]
        if file:
            ext = file.filename.rsplit(".", 1)[-1].lower()
            if ext in ["csv", "xlsx", "xls"]:
                os.makedirs("uploads", exist_ok=True)
                filepath = os.path.join("uploads", file.filename)
                file.save(filepath)
                try:
                    load_any_file(filepath)  # validate it loads
                    return redirect(url_for("dashboard", filename=file.filename))
                except Exception as e:
                    error = str(e)
            else:
                error = "Please upload a CSV or Excel (.xlsx/.xls) file."
    return render_template("upload.html", error=error)


@app.route("/dashboard/<filename>")
def dashboard(filename):
    df = load_any_file(os.path.join("uploads", filename))
    summary = get_summary(df)
    chart_data = get_chart_data(df)
    return render_template("dashboard.html",
                           chart_data=chart_data,
                           summary=summary,
                           filename=filename)


@app.route("/ai-insights/<filename>")
def ai_insights(filename):
    try:
        df = load_any_file(os.path.join("uploads", filename))
        insights = get_ai_insights(df, filename)
        return jsonify({"status": "ok", "insights": insights})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})


@app.route("/export/<filename>")
def export(filename):
    df = load_any_file(os.path.join("uploads", filename))
    export_report(df)
    return send_file("report.xlsx", as_attachment=True)


if __name__ == "__main__":
    os.makedirs("uploads", exist_ok=True)
    os.makedirs("static/charts", exist_ok=True)
    app.run(debug=True)
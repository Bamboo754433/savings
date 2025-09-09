# app.py — Saving Money Tracker
# Run: streamlit run app.py

import streamlit as st
import pandas as pd
import datetime
import json
import io

st.set_page_config(page_title="💰 Saving Money Tracker", page_icon="💰", layout="wide")

# ---------------- State ----------------
if "data" not in st.session_state:
    st.session_state.data = pd.DataFrame(columns=["Date","Type","Category","Amount","Note"])

# ---------------- Sidebar: Add entry ----------------
st.sidebar.header("➕ Add entry")

t = st.sidebar.radio("Type", ["Income","Expense"])
cat = st.sidebar.selectbox("Category", 
    ["Salary","Gift","Food","Rent","Transport","Shopping","Fun","Bills","Other"], 
    index=0 if t=="Income" else 2)
amt = st.sidebar.number_input("Amount", min_value=0.0, format="%.2f")
note = st.sidebar.text_input("Note")
date = st.sidebar.date_input("Date", datetime.date.today())

if st.sidebar.button("Add"):
    new = pd.DataFrame([{
        "Date": pd.to_datetime(date),
        "Type": t,
        "Category": cat,
        "Amount": amt if t=="Income" else -amt,
        "Note": note
    }])
    st.session_state.data = pd.concat([st.session_state.data, new], ignore_index=True)
    st.sidebar.success("Added!")

# ---------------- Main ----------------
st.title("💰 Saving Money Tracker")

df = st.session_state.data.copy()
if df.empty:
    st.info("No records yet. Add some income or expenses on the left!")
else:
    df = df.sort_values("Date")
    df["Balance"] = df["Amount"].cumsum()

    # Summary
    c1,c2,c3 = st.columns(3)
    with c1:
        st.metric("Total Income", f"${df[df.Amount>0].Amount.sum():,.2f}")
    with c2:
        st.metric("Total Expense", f"${-df[df.Amount<0].Amount.sum():,.2f}")
    with c3:
        st.metric("Balance", f"${df.Balance.iloc[-1]:,.2f}")

    # Charts
    tab1, tab2 = st.tabs(["📈 Balance over time","🥧 Expense breakdown"])
    with tab1:
        st.line_chart(df.set_index("Date")[["Balance"]])
    with tab2:
        exp = df[df.Amount<0]
        if not exp.empty:
            pie = exp.groupby("Category")["Amount"].sum().abs()
            st.bar_chart(pie)
        else:
            st.info("No expenses yet!")

    # Table
    st.subheader("All records")
    st.dataframe(df[["Date","Type","Category","Amount","Note"]], use_container_width=True)

    # Export
    st.subheader("Export / Import")
    buf = io.BytesIO()
    df.to_csv(buf, index=False)
    st.download_button("💾 Download CSV", buf.getvalue(), "money.csv", "text/csv")

    js = df.to_json(date_format="iso", orient="records")
    st.download_button("💾 Download JSON", js, "money.json", "application/json")

    # Import
    up = st.file_uploader("Upload JSON/CSV", type=["json","csv"])
    if up is not None:
        try:
            if up.name.endswith(".csv"):
                newdf = pd.read_csv(up, parse_dates=["Date"])
            else:
                newdf = pd.read_json(up, convert_dates=["Date"])
            st.session_state.data = newdf
            st.success("Imported successfully!")
        except Exception as e:
            st.error(f"Import failed: {e}")

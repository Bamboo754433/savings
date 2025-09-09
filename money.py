# app.py — Saving Money Tracker (with custom categories + undo button)
import streamlit as st
import pandas as pd
import datetime
import io

st.set_page_config(page_title="💰 Saving Money Tracker", page_icon="💰", layout="wide")

# ---------------- State ----------------
if "data" not in st.session_state:
    st.session_state.data = pd.DataFrame(columns=["Date","Type","Category","Amount","Note"])

# ---------------- Sidebar: Add entry ----------------
st.sidebar.header("➕ Add entry")

t = st.sidebar.radio("Type", ["Income","Expense"])

# built-in categories
base_cats_income = ["Salary","Gift","Other"]
base_cats_expense = ["Food","Rent","Transport","Shopping","Fun","Bills","Other"]

if t == "Income":
    cat_choice = st.sidebar.selectbox("Category", base_cats_income + ["(Other...)"])
else:
    cat_choice = st.sidebar.selectbox("Category", base_cats_expense + ["(Other...)"])

# if user selects (Other...), show a text input box
if cat_choice == "(Other...)":
    custom_cat = st.sidebar.text_input("Enter your category name:")
    cat = custom_cat if custom_cat.strip() else "Other"
else:
    cat = cat_choice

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
    st.sidebar.success(f"Added entry in '{cat}'!")

# ---------------- Main ----------------
st.title("💰 Saving Money Tracker")

# Undo / Go Back button
if not st.session_state.data.empty:
    if st.button("↩️ Undo Last Entry"):
        st.session_state.data = st.session_state.data.iloc[:-1]
        st.success("Last entry removed!")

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


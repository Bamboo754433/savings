# app.py — Saving Money Tracker (custom categories + undo + specific delete)
import streamlit as st
import pandas as pd
import datetime
import io

st.set_page_config(page_title="💰 Saving Money Tracker", page_icon="💰", layout="wide")

# ---------------- State ----------------
if "data" not in st.session_state:
    st.session_state.data = pd.DataFrame(columns=["ID","Date","Type","Category","Amount","Note"])
if "next_id" not in st.session_state:
    st.session_state.next_id = 1  # incrementing ID for each new row

def ensure_ids(df: pd.DataFrame):
    """Guarantee an ID column exists and is int; also fix next_id."""
    if "ID" not in df.columns:
        df = df.copy()
        df.insert(0, "ID", range(st.session_state.next_id, st.session_state.next_id + len(df)))
        st.session_state.next_id += len(df)
    else:
        # fill any missing IDs
        if df["ID"].isna().any():
            missing = df["ID"].isna().sum()
            fill_ids = range(st.session_state.next_id, st.session_state.next_id + missing)
            df.loc[df["ID"].isna(), "ID"] = list(fill_ids)
            st.session_state.next_id += missing
        # bump next_id above current max
        if not df.empty:
            st.session_state.next_id = max(st.session_state.next_id, int(df["ID"].max()) + 1)
    df["ID"] = df["ID"].astype(int, errors="ignore")
    return df

st.session_state.data = ensure_ids(st.session_state.data)

# ---------------- Sidebar: Add entry ----------------
st.sidebar.header("➕ Add entry")

t = st.sidebar.radio("Type", ["Income","Expense"])

base_cats_income = ["Salary","Gift","Other"]
base_cats_expense = ["Food","Rent","Transport","Shopping","Fun","Bills","Other"]

if t == "Income":
    cat_choice = st.sidebar.selectbox("Category", base_cats_income + ["(Other...)"])
else:
    cat_choice = st.sidebar.selectbox("Category", base_cats_expense + ["(Other...)"])

if cat_choice == "(Other...)":
    custom_cat = st.sidebar.text_input("Enter your category name:")
    cat = custom_cat.strip() if custom_cat.strip() else "Other"
else:
    cat = cat_choice

amt = st.sidebar.number_input("Amount", min_value=0.0, format="%.2f")
note = st.sidebar.text_input("Note")
date = st.sidebar.date_input("Date", datetime.date.today())

if st.sidebar.button("Add"):
    new = pd.DataFrame([{
        "ID": st.session_state.next_id,
        "Date": pd.to_datetime(date),
        "Type": t,
        "Category": cat,
        "Amount": amt if t=="Income" else -amt,
        "Note": note
    }])
    st.session_state.next_id += 1
    st.session_state.data = pd.concat([st.session_state.data, new], ignore_index=True)
    st.sidebar.success(f"Added entry #{int(new.iloc[0]['ID'])} in '{cat}'")

# ---------------- Main ----------------
st.title("💰 Saving Money Tracker")

# Undo / Go Back button
if not st.session_state.data.empty:
    if st.button("↩️ Undo Last Entry"):
        last_id = int(st.session_state.data.iloc[-1]["ID"])
        st.session_state.data = st.session_state.data.iloc[:-1]
        st.success(f"Removed last entry #{last_id}")

df = st.session_state.data.copy()
if df.empty:
    st.info("No records yet. Add some income or expenses on the left!")
else:
    df = df.sort_values(["Date","ID"])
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
    tab1, tab2, tab3 = st.tabs(["📈 Balance over time","🥧 Expense breakdown","🗑️ Manage entries"])
    with tab1:
        st.line_chart(df.set_index("Date")[["Balance"]])
    with tab2:
        exp = df[df.Amount<0]
        if not exp.empty:
            pie = exp.groupby("Category")["Amount"].sum().abs().sort_values(ascending=False)
            st.bar_chart(pie)
        else:
            st.info("No expenses yet!")

    # --- Specific deletion UI ---
    with tab3:
        st.subheader("Delete specific entries")
        # Quick single-ID delete
        col_a, col_b = st.columns([2,1])
        with col_a:
            del_id = st.number_input("Enter Entry ID to delete", min_value=1, step=1)
        with col_b:
            if st.button("Delete ID"):
                if del_id in set(df["ID"].astype(int).tolist()):
                    st.session_state.data = st.session_state.data[st.session_state.data["ID"] != del_id]
                    st.success(f"Deleted entry #{int(del_id)}")
                else:
                    st.warning("That ID was not found.")

        st.markdown("---")
        st.caption("Or select multiple rows below and press **Delete selected**:")

        show_cols = ["ID","Date","Type","Category","Amount","Note"]
        view = df[show_cols].copy()
        view["Delete?"] = False

        edited = st.data_editor(
            view,
            hide_index=True,
            num_rows="fixed",
            disabled=["ID","Date","Type","Category","Amount","Note"],  # only allow ticking Delete?
            use_container_width=True,
            key="manage_editor"
        )

        if st.button("🗑️ Delete selected"):
            to_delete = edited.loc[edited["Delete?"], "ID"].astype(int).tolist()
            if to_delete:
                st.session_state.data = st.session_state.data[~st.session_state.data["ID"].isin(to_delete)]
                st.success(f"Deleted {len(to_delete)} entr{'y' if len(to_delete)==1 else 'ies'}: {to_delete}")
            else:
                st.info("No rows were selected for deletion.")

    # Table
    st.subheader("All records")
    st.dataframe(df[["ID","Date","Type","Category","Amount","Note"]], use_container_width=True)

    # Export / Import
    st.subheader("Export / Import")
    buf = io.BytesIO()
    df.drop(columns=["Balance"]).to_csv(buf, index=False)
    st.download_button("💾 Download CSV", buf.getvalue(), "money.csv", "text/csv")

    js = df.drop(columns=["Balance"]).to_json(date_format="iso", orient="records")
    st.download_button("💾 Download JSON", js, "money.json", "application/json")

    up = st.file_uploader("Upload JSON/CSV", type=["json","csv"])
    if up is not None:
        try:
            if up.name.endswith(".csv"):
                newdf = pd.read_csv(up, parse_dates=["Date"])
            else:
                newdf = pd.read_json(up, convert_dates=["Date"])
            newdf = ensure_ids(newdf)
            st.session_state.data = newdf
            st.success("Imported successfully!")
        except Exception as e:
            st.error(f"Import failed: {e}")


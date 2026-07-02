
import streamlit as st
import pandas as pd

from realistic_backend import (
    BankSystem,
    Audit,
    INDIAN_STATES,
    BRANCHES,
    ADMIN_USERNAME,
    ADMIN_PASSWORD,
)
from database import connect_to_database

st.set_page_config(
    page_title="Bank Management System",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="collapsed",
)

bank = BankSystem()

st.markdown(
    """
<style>
.stApp {
    background: linear-gradient(135deg, #eef4ff 0%, #f8fbff 50%, #e8fbff 100%);
    color: #0f172a;
}
[data-testid="stHeader"] { background: rgba(0,0,0,0); }
.block-container { padding-top: 2rem; max-width: 1250px; }
.hero {
    background: rgba(255,255,255,0.88);
    border: 1px solid rgba(148,163,184,0.25);
    border-radius: 30px;
    padding: 34px 38px;
    box-shadow: 0 22px 60px rgba(15,23,42,0.08);
    margin-bottom: 30px;
}
.badge {
    display: inline-block;
    background: #dbeafe;
    color: #2563eb;
    padding: 8px 14px;
    border-radius: 999px;
    font-weight: 800;
    font-size: 13px;
}
.title { font-size: 42px; font-weight: 900; margin-top: 18px; }
.subtitle { color: #64748b; font-size: 17px; margin-top: 8px; }
.metric-card {
    background: rgba(255,255,255,0.90);
    border: 1px solid rgba(148,163,184,0.25);
    border-radius: 24px;
    padding: 26px;
    box-shadow: 0 18px 45px rgba(15,23,42,0.07);
    min-height: 135px;
}
.metric-label { color: #64748b; font-size: 14px; font-weight: 800; }
.metric-value { color: #0f172a; font-size: 30px; font-weight: 900; margin-top: 13px; }
.section { font-size: 26px; font-weight: 850; margin: 18px 0; }
.account-pill {
    background: #ecfdf5;
    color: #047857;
    padding: 5px 9px;
    border-radius: 10px;
    font-family: monospace;
}
.info-box {
    background: #eff6ff;
    border: 1px solid #bfdbfe;
    color: #1d4ed8;
    border-radius: 18px;
    padding: 14px 18px;
    margin-bottom: 14px;
}
.danger {
    background: #fff7ed;
    border: 1px solid #fed7aa;
    color: #9a3412;
    border-radius: 18px;
    padding: 15px 18px;
    margin-bottom: 14px;
}
.stButton > button { border-radius: 14px; min-height: 45px; font-weight: 700; }
.stTextInput input, .stNumberInput input { border-radius: 14px; }
</style>
""",
    unsafe_allow_html=True,
)


def init_state():
    defaults = {
        "role": None,
        "account": None,
        "pin": None,
        "last_account_number": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


init_state()


def rupee(value):
    try:
        return f"₹{float(value):,.2f}"
    except Exception:
        return "₹0.00"


def hero():
    st.markdown(
        """
        <div class="hero">
            <span class="badge">REALISTIC ACCOUNT NUMBERS + ADMIN PANEL</span>
            <div class="title">🏦 Bank Management System</div>
            <div class="subtitle">
                A modern banking dashboard with state and branch based account numbers,
                customer services, admin analytics and PostgreSQL integration.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def logout():
    st.session_state.role = None
    st.session_state.account = None
    st.session_state.pin = None
    st.rerun()


def get_accounts_df():
    connection = connect_to_database()
    if not connection:
        return pd.DataFrame()

    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT account_number, name, balance, state, branch, created_at
            FROM accounts
            ORDER BY created_at DESC
            """
        )
        rows = cursor.fetchall()
        cursor.close()
        connection.close()
        return pd.DataFrame(
            rows,
            columns=["Account Number", "Name", "Balance", "State", "Branch", "Created At"],
        )
    except Exception as error:
        st.error(f"Could not load accounts: {error}")
        return pd.DataFrame()


def get_logs_df(account_number=None):
    if account_number:
        logs = bank.get_single_audit_logs(account_number)
    else:
        logs = bank.get_all_audit_logs()

    if not logs:
        return pd.DataFrame(columns=["ID", "Holder Name", "Action", "Amount", "Date & Time"])

    df = pd.DataFrame(logs)
    df = df.rename(
        columns={
            "id": "ID",
            "holder_name": "Holder Name",
            "action": "Action",
            "amount": "Amount",
            "timestamp": "Date & Time",
        }
    )
    if "Amount" in df.columns:
        df["Amount"] = df["Amount"].astype(float)
    return df


def refresh_account():
    account = st.session_state.account
    pin = st.session_state.pin
    if account and pin:
        fresh = bank.read_account(account.get_account_number(), pin)
        if fresh:
            st.session_state.account = fresh


def landing_page():
    hero()

    customer_tab, admin_tab = st.tabs(["👤 Customer Login / Create Account", "🛡️ Admin Login"])

    with customer_tab:
        left, right = st.columns(2, gap="large")

        with left:
            st.markdown('<div class="section">Login to your account</div>', unsafe_allow_html=True)
            with st.container(border=True):
                account_number = st.text_input(
                    "Account Number",
                    placeholder="Example: PB-CHD-BMS-2026-123456",
                    key="cust_acc",
                )
                pin = st.text_input("4-digit PIN", type="password", max_chars=4, key="cust_pin")

                if st.button("Login", use_container_width=True, key="cust_login"):
                    account = bank.read_account(account_number.strip().upper(), pin.strip())
                    if account:
                        st.session_state.role = "customer"
                        st.session_state.account = account
                        st.session_state.pin = pin.strip()
                        st.rerun()
                    else:
                        st.error("Wrong account number or PIN.")

        with right:
            st.markdown('<div class="section">Create new account</div>', unsafe_allow_html=True)
            with st.container(border=True):
                name = st.text_input("Full Name", placeholder="Enter account holder name", key="new_name")
                state = st.selectbox("Select State", list(INDIAN_STATES.keys()), index=0)
                branch = st.selectbox("Select Branch", list(BRANCHES.keys()), index=0)
                new_pin = st.text_input("Create 4-digit PIN", type="password", max_chars=4, key="new_pin")
                confirm_pin = st.text_input("Confirm PIN", type="password", max_chars=4, key="confirm_pin")

                st.markdown(
                    f"""
                    <div class="info-box">
                        Your account number will look like:
                        <b>{INDIAN_STATES[state]}-{BRANCHES[branch]}-BMS-YEAR-XXXXXX</b>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                if st.button("Create Account", use_container_width=True, key="create_acc"):
                    if not name.strip():
                        st.error("Name cannot be empty.")
                    elif len(new_pin) != 4 or not new_pin.isdigit():
                        st.error("PIN must be exactly 4 digits.")
                    elif new_pin != confirm_pin:
                        st.error("PINs do not match.")
                    else:
                        account = bank.create_account(name.strip(), new_pin, state, branch)
                        if account:
                            st.session_state.last_account_number = account.get_account_number()
                            st.success(f"Account created successfully. Account Number: {account.get_account_number()}")
                        else:
                            st.error("Account could not be created.")

            if st.session_state.last_account_number:
                st.info(f"Save this Account Number: {st.session_state.last_account_number}")

    with admin_tab:
        st.markdown('<div class="section">Admin Login</div>', unsafe_allow_html=True)
        col1, col2, col3 = st.columns([1, 1.2, 1])
        with col2:
            with st.container(border=True):
                username = st.text_input("Admin Username", key="admin_user")
                password = st.text_input("Admin Password", type="password", key="admin_pass")

                if st.button("Login as Admin", use_container_width=True, key="admin_login"):
                    if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
                        st.session_state.role = "admin"
                        st.rerun()
                    else:
                        st.error("Invalid admin credentials.")

            st.caption("Default login: admin / admin123")


def customer_dashboard():
    refresh_account()
    account = st.session_state.account
    pin = st.session_state.pin

    if not account:
        logout()

    col1, col2 = st.columns([3, 1])
    with col1:
        st.markdown(
            f"""
            <div class="section">Welcome, {account.get_name()} 👋</div>
            <div>Account Number: <span class="account-pill">{account.get_account_number()}</span></div>
            <div style="margin-top:8px;color:#64748b;">Branch: {account.get_branch()} | State: {account.get_state()}</div>
            """,
            unsafe_allow_html=True,
        )
    with col2:
        if st.button("Logout", use_container_width=True):
            logout()

    logs_df = get_logs_df(account.get_account_number())

    a, b, c = st.columns(3, gap="large")
    with a:
        st.markdown(f'<div class="metric-card"><div class="metric-label">Current Balance</div><div class="metric-value">{rupee(account.get_balance())}</div></div>', unsafe_allow_html=True)
    with b:
        st.markdown(f'<div class="metric-card"><div class="metric-label">Total Transactions</div><div class="metric-value">{len(logs_df)}</div></div>', unsafe_allow_html=True)
    with c:
        st.markdown(f'<div class="metric-card"><div class="metric-label">Account Branch</div><div class="metric-value">{account.get_branch_code()}</div></div>', unsafe_allow_html=True)

    st.divider()

    deposit_tab, withdraw_tab, history_tab, profile_tab, security_tab = st.tabs(
        ["💰 Deposit", "🏧 Withdraw", "📜 History", "👤 Profile", "🔐 Security"]
    )

    with deposit_tab:
        st.markdown('<div class="section">Deposit Money</div>', unsafe_allow_html=True)
        with st.container(border=True):
            amount = st.number_input("Deposit Amount", min_value=1.0, step=100.0, format="%.2f")
            if st.button("Deposit Now", use_container_width=True):
                if bank.deposit_account(account.get_account_number(), pin, amount):
                    st.success(f"{rupee(amount)} deposited successfully.")
                    refresh_account()
                    st.rerun()
                else:
                    st.error("Deposit failed.")

    with withdraw_tab:
        st.markdown('<div class="section">Withdraw Money</div>', unsafe_allow_html=True)
        with st.container(border=True):
            amount = st.number_input("Withdraw Amount", min_value=1.0, step=100.0, format="%.2f")
            if st.button("Withdraw Now", use_container_width=True):
                if amount > account.get_balance():
                    st.error("Insufficient balance.")
                elif bank.withdraw_account(account.get_account_number(), pin, amount):
                    st.success(f"{rupee(amount)} withdrawn successfully.")
                    refresh_account()
                    st.rerun()
                else:
                    st.error("Withdrawal failed.")

    with history_tab:
        st.markdown('<div class="section">Transaction History</div>', unsafe_allow_html=True)
        df = get_logs_df(account.get_account_number())
        if df.empty:
            st.info("No transaction history found.")
        else:
            show_df = df.copy()
            show_df["Amount"] = show_df["Amount"].apply(rupee)
            st.dataframe(show_df, use_container_width=True, hide_index=True)
            st.download_button(
                "Download CSV",
                df.to_csv(index=False).encode("utf-8"),
                file_name=f"{account.get_account_number()}_transactions.csv",
                mime="text/csv",
            )

    with profile_tab:
        st.markdown('<div class="section">Update Profile</div>', unsafe_allow_html=True)
        with st.container(border=True):
            new_name = st.text_input("Account Holder Name", value=account.get_name())
            new_state = st.selectbox("State", list(INDIAN_STATES.keys()), index=list(INDIAN_STATES.keys()).index(account.get_state()) if account.get_state() in INDIAN_STATES else 0)
            new_branch = st.selectbox("Branch", list(BRANCHES.keys()), index=list(BRANCHES.keys()).index(account.get_branch()) if account.get_branch() in BRANCHES else 0)

            if st.button("Update Profile", use_container_width=True):
                if new_name.strip():
                    account.set_name(new_name.strip())
                    account.set_location(new_state, new_branch)
                    if bank.update_account(account):
                        Audit.log_action(account.get_account_number(), account.get_name(), "Profile Updated", 0.0)
                        st.success("Profile updated successfully.")
                        refresh_account()
                        st.rerun()
                else:
                    st.error("Name cannot be empty.")

    with security_tab:
        left, right = st.columns(2, gap="large")

        with left:
            st.markdown('<div class="section">Change PIN</div>', unsafe_allow_html=True)
            with st.container(border=True):
                old_pin = st.text_input("Current PIN", type="password", max_chars=4)
                new_pin = st.text_input("New PIN", type="password", max_chars=4)
                confirm_new_pin = st.text_input("Confirm New PIN", type="password", max_chars=4)

                if st.button("Change PIN", use_container_width=True):
                    if old_pin != pin:
                        st.error("Current PIN is incorrect.")
                    elif len(new_pin) != 4 or not new_pin.isdigit():
                        st.error("New PIN must be exactly 4 digits.")
                    elif new_pin != confirm_new_pin:
                        st.error("New PINs do not match.")
                    else:
                        account.set_pin_hash(new_pin)
                        if bank.update_account(account):
                            Audit.log_action(account.get_account_number(), account.get_name(), "PIN Changed", 0.0)
                            st.success("PIN changed. Please login again.")
                            logout()

        with right:
            st.markdown('<div class="section">Close Account</div>', unsafe_allow_html=True)
            st.markdown('<div class="danger">This will permanently delete your account and related audit records.</div>', unsafe_allow_html=True)
            with st.container(border=True):
                confirm_text = st.text_input("Type DELETE to confirm")
                close_pin = st.text_input("Enter PIN", type="password", max_chars=4)

                if st.button("Close Account", use_container_width=True):
                    if confirm_text != "DELETE":
                        st.error("Type DELETE exactly.")
                    elif close_pin != pin:
                        st.error("PIN is incorrect.")
                    elif bank.delete_account(account.get_account_number(), pin):
                        st.success("Account closed successfully.")
                        logout()
                    else:
                        st.error("Could not close account.")


def admin_dashboard():
    col1, col2 = st.columns([3, 1])
    with col1:
        st.markdown('<div class="section">Admin Dashboard 🛡️</div>', unsafe_allow_html=True)
        st.write("Manage customers, branches, audit logs, analytics and exports.")
    with col2:
        if st.button("Logout", use_container_width=True):
            logout()

    accounts_df = get_accounts_df()
    logs_df = get_logs_df()

    total_accounts = len(accounts_df)
    total_balance = accounts_df["Balance"].astype(float).sum() if not accounts_df.empty else 0
    total_deposits = logs_df[logs_df["Action"].str.contains("Deposited", case=False, na=False)]["Amount"].sum() if not logs_df.empty else 0
    total_withdrawals = logs_df[logs_df["Action"].str.contains("Withdrawn", case=False, na=False)]["Amount"].sum() if not logs_df.empty else 0

    c1, c2, c3, c4 = st.columns(4, gap="large")
    items = [
        ("Total Accounts", total_accounts),
        ("Total Balance", rupee(total_balance)),
        ("Total Deposits", rupee(total_deposits)),
        ("Total Withdrawals", rupee(total_withdrawals)),
    ]
    for col, (label, value) in zip([c1, c2, c3, c4], items):
        with col:
            st.markdown(f'<div class="metric-card"><div class="metric-label">{label}</div><div class="metric-value">{value}</div></div>', unsafe_allow_html=True)

    st.divider()

    analytics_tab, customers_tab, logs_tab, clear_tab = st.tabs(["📊 Analytics", "👥 Customers", "📜 Audit Logs", "🧹 Clear Logs"])

    with analytics_tab:
        st.markdown('<div class="section">Analytics</div>', unsafe_allow_html=True)
        if accounts_df.empty:
            st.info("No accounts found.")
        else:
            state_counts = accounts_df["State"].value_counts()
            branch_counts = accounts_df["Branch"].value_counts()
            st.subheader("Accounts by State")
            st.bar_chart(state_counts)
            st.subheader("Accounts by Branch")
            st.bar_chart(branch_counts)

        if not logs_df.empty:
            st.subheader("Transaction Actions")
            action_counts = logs_df["Action"].value_counts()
            st.bar_chart(action_counts)

    with customers_tab:
        st.markdown('<div class="section">Customer Accounts</div>', unsafe_allow_html=True)
        if accounts_df.empty:
            st.info("No accounts found.")
        else:
            search = st.text_input("Search by name, account number, state or branch")
            filtered = accounts_df.copy()
            if search.strip():
                s = search.strip().lower()
                filtered = filtered[
                    filtered.astype(str).apply(lambda row: row.str.lower().str.contains(s).any(), axis=1)
                ]

            show_df = filtered.copy()
            show_df["Balance"] = show_df["Balance"].apply(rupee)
            st.dataframe(show_df, use_container_width=True, hide_index=True)
            st.download_button(
                "Download Customers CSV",
                filtered.to_csv(index=False).encode("utf-8"),
                file_name="customers.csv",
                mime="text/csv",
            )

    with logs_tab:
        st.markdown('<div class="section">Audit Logs</div>', unsafe_allow_html=True)
        if logs_df.empty:
            st.info("No logs found.")
        else:
            action_filter = st.selectbox("Filter by Action", ["All"] + sorted(logs_df["Action"].dropna().unique().tolist()))
            search = st.text_input("Search logs")

            filtered = logs_df.copy()
            if action_filter != "All":
                filtered = filtered[filtered["Action"] == action_filter]
            if search.strip():
                s = search.strip().lower()
                filtered = filtered[
                    filtered.astype(str).apply(lambda row: row.str.lower().str.contains(s).any(), axis=1)
                ]

            show_df = filtered.copy()
            show_df["Amount"] = show_df["Amount"].apply(rupee)
            st.dataframe(show_df, use_container_width=True, hide_index=True)
            st.download_button(
                "Download Audit Logs CSV",
                filtered.to_csv(index=False).encode("utf-8"),
                file_name="audit_logs.csv",
                mime="text/csv",
            )

    with clear_tab:
        st.markdown('<div class="section">Clear Audit Logs</div>', unsafe_allow_html=True)
        st.markdown('<div class="danger">Be careful. Deleted audit logs cannot be recovered.</div>', unsafe_allow_html=True)

        left, right = st.columns(2, gap="large")
        with left:
            with st.container(border=True):
                st.subheader("Clear Single Account Logs")
                acc_no = st.text_input("Account Number")
                confirm = st.text_input("Type CLEAR to confirm")
                if st.button("Clear Single Logs", use_container_width=True):
                    if confirm != "CLEAR":
                        st.error("Type CLEAR to confirm.")
                    elif bank.clear_single_audit_logs(acc_no.strip().upper()):
                        st.success("Logs cleared.")
                        st.rerun()
                    else:
                        st.error("Could not clear logs.")

        with right:
            with st.container(border=True):
                st.subheader("Clear All Audit Logs")
                confirm_all = st.text_input("Type CLEAR ALL to confirm")
                if st.button("Clear All Logs", use_container_width=True):
                    if confirm_all != "CLEAR ALL":
                        st.error("Type CLEAR ALL to confirm.")
                    elif bank.clear_all_audit_logs():
                        st.success("All logs cleared.")
                        st.rerun()
                    else:
                        st.error("Could not clear all logs.")


if st.session_state.role == "customer":
    customer_dashboard()
elif st.session_state.role == "admin":
    admin_dashboard()
else:
    landing_page()

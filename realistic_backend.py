
import hashlib
import random
import string
from datetime import datetime

from database import connect_to_database


ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"


INDIAN_STATES = {
    "Punjab": "PB",
    "Delhi": "DL",
    "Haryana": "HR",
    "Rajasthan": "RJ",
    "Maharashtra": "MH",
    "Uttar Pradesh": "UP",
    "Himachal Pradesh": "HP",
    "Chandigarh": "CH",
    "Gujarat": "GJ",
    "Karnataka": "KA",
    "Tamil Nadu": "TN",
    "West Bengal": "WB",
}

BRANCHES = {
    "Chandigarh": "CHD",
    "Ludhiana": "LDH",
    "Patiala": "PTA",
    "Ropar": "RPR",
    "Delhi": "DEL",
    "Gurugram": "GGN",
    "Jaipur": "JPR",
    "Mumbai": "MUM",
    "Pune": "PUN",
    "Bengaluru": "BLR",
}


def hash_pin(pin):
    return hashlib.sha256(pin.encode()).hexdigest()


def verify_pin(input_pin, stored_hash):
    return hash_pin(input_pin) == stored_hash


def get_state_code(state):
    return INDIAN_STATES.get(state, "IN")


def get_branch_code(branch):
    return BRANCHES.get(branch, "GEN")


def initialize_tables():
    connection = connect_to_database()
    if not connection:
        return False

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS accounts (
                account_number VARCHAR(50) PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                pin VARCHAR(64) NOT NULL,
                balance DECIMAL(15,2) DEFAULT 0.00,
                state VARCHAR(100) DEFAULT 'Punjab',
                state_code VARCHAR(10) DEFAULT 'PB',
                branch VARCHAR(100) DEFAULT 'Chandigarh',
                branch_code VARCHAR(10) DEFAULT 'CHD',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS audit (
                id SERIAL PRIMARY KEY,
                account_number VARCHAR(50),
                holder_name VARCHAR(100) NOT NULL,
                action VARCHAR(64) NOT NULL,
                amount DECIMAL(15,2) DEFAULT 0.00,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

        # Safe migrations for old databases
        migrations = [
            "ALTER TABLE accounts ADD COLUMN IF NOT EXISTS state VARCHAR(100) DEFAULT 'Punjab'",
            "ALTER TABLE accounts ADD COLUMN IF NOT EXISTS state_code VARCHAR(10) DEFAULT 'PB'",
            "ALTER TABLE accounts ADD COLUMN IF NOT EXISTS branch VARCHAR(100) DEFAULT 'Chandigarh'",
            "ALTER TABLE accounts ADD COLUMN IF NOT EXISTS branch_code VARCHAR(10) DEFAULT 'CHD'",
        ]
        for query in migrations:
            cursor.execute(query)

        connection.commit()
        cursor.close()
        connection.close()
        return True

    except Exception as error:
        print(f"Error initializing tables: {error}")
        return False


class Account:
    def __init__(self, name="", pin="", account_number="", state="Punjab", branch="Chandigarh"):
        self.__state = state
        self.__state_code = get_state_code(state)
        self.__branch = branch
        self.__branch_code = get_branch_code(branch)
        self.__account_number = (
            account_number if account_number else self.__generate_account_number(self.__state_code, self.__branch_code)
        )
        self.__name = name
        self.__pin = hash_pin(pin)
        self.__balance = 0.0

    @staticmethod
    def __generate_account_number(state_code="PB", branch_code="CHD"):
        year = datetime.now().year
        unique_code = "".join(random.choices(string.digits, k=6))
        return f"{state_code}-{branch_code}-BMS-{year}-{unique_code}"

    def get_account_number(self):
        return self.__account_number

    def get_name(self):
        return self.__name

    def get_pin_hash(self):
        return self.__pin

    def get_balance(self):
        return self.__balance

    def get_state(self):
        return self.__state

    def get_state_code(self):
        return self.__state_code

    def get_branch(self):
        return self.__branch

    def get_branch_code(self):
        return self.__branch_code

    def set_name(self, name):
        self.__name = name

    def set_pin_hash(self, pin):
        self.__pin = hash_pin(pin)

    def set_balance(self, balance):
        self.__balance = balance

    def set_location(self, state, branch):
        self.__state = state
        self.__state_code = get_state_code(state)
        self.__branch = branch
        self.__branch_code = get_branch_code(branch)

    def deposit(self, amount):
        if amount <= 0:
            return False
        self.__balance += amount
        return True

    def withdraw(self, amount):
        if amount <= 0 or amount > self.__balance:
            return False
        self.__balance -= amount
        return True

    @classmethod
    def load_from_db(cls, account_number, pin):
        connection = connect_to_database()
        if not connection:
            return None

        try:
            cursor = connection.cursor()
            cursor.execute(
                """
                SELECT account_number, name, pin, balance, state, branch
                FROM accounts
                WHERE account_number = %s
                """,
                (account_number,),
            )
            result = cursor.fetchone()
            cursor.close()
            connection.close()

            if result:
                stored_pin_hash = result[2]
                if verify_pin(pin, stored_pin_hash):
                    account = cls(
                        name=result[1],
                        pin=pin,
                        account_number=result[0],
                        state=result[4] or "Punjab",
                        branch=result[5] or "Chandigarh",
                    )
                    account.set_balance(float(result[3]))
                    return account
            return None

        except Exception as error:
            print(f"Error Loading Account, {error}")
            return None

    def save_to_db(self):
        connection = connect_to_database()
        if not connection:
            return False

        try:
            cursor = connection.cursor()
            cursor.execute(
                """
                INSERT INTO accounts
                (account_number, name, pin, balance, state, state_code, branch, branch_code)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (account_number)
                DO UPDATE SET
                    name = EXCLUDED.name,
                    pin = EXCLUDED.pin,
                    balance = EXCLUDED.balance,
                    state = EXCLUDED.state,
                    state_code = EXCLUDED.state_code,
                    branch = EXCLUDED.branch,
                    branch_code = EXCLUDED.branch_code
                """,
                (
                    self.__account_number,
                    self.__name,
                    self.__pin,
                    self.__balance,
                    self.__state,
                    self.__state_code,
                    self.__branch,
                    self.__branch_code,
                ),
            )
            connection.commit()
            cursor.close()
            connection.close()
            return True

        except Exception as error:
            print(f"Error Creating/Update Account, {error}")
            return False

    def delete_from_db(self):
        connection = connect_to_database()
        if not connection:
            return False

        try:
            cursor = connection.cursor()
            cursor.execute("DELETE FROM audit WHERE account_number = %s", (self.__account_number,))
            cursor.execute("DELETE FROM accounts WHERE account_number = %s", (self.__account_number,))
            connection.commit()
            cursor.close()
            connection.close()
            return True

        except Exception as error:
            print(f"Error Closing Account, {error}")
            return False


class Audit:
    @staticmethod
    def log_action(account_number, holder_name, action, amount=0.0):
        connection = connect_to_database()
        if not connection:
            return False

        try:
            cursor = connection.cursor()
            cursor.execute(
                """
                INSERT INTO audit (account_number, holder_name, action, amount)
                VALUES (%s, %s, %s, %s)
                """,
                (account_number, holder_name, action, amount),
            )
            connection.commit()
            cursor.close()
            connection.close()
            return True

        except Exception as error:
            print(f"Error Logging Audit Action, {error}")
            return False

    @staticmethod
    def get_single_audit_logs(account_number):
        connection = connect_to_database()
        if not connection:
            return []

        try:
            cursor = connection.cursor()
            cursor.execute(
                """
                SELECT id, holder_name, action, amount, timestamp
                FROM audit
                WHERE account_number = %s
                ORDER BY timestamp DESC
                """,
                (account_number,),
            )
            results = cursor.fetchall()
            cursor.close()
            connection.close()

            return [
                {
                    "id": row[0],
                    "holder_name": row[1],
                    "action": row[2],
                    "amount": row[3],
                    "timestamp": row[4],
                }
                for row in results
            ]

        except Exception as error:
            print(f"Error Loading {account_number} Actions, {error}")
            return []

    @staticmethod
    def get_all_audit_logs():
        connection = connect_to_database()
        if not connection:
            return []

        try:
            cursor = connection.cursor()
            cursor.execute(
                """
                SELECT id, holder_name, action, amount, timestamp
                FROM audit
                ORDER BY timestamp DESC
                """
            )
            results = cursor.fetchall()
            cursor.close()
            connection.close()

            return [
                {
                    "id": row[0],
                    "holder_name": row[1],
                    "action": row[2],
                    "amount": row[3],
                    "timestamp": row[4],
                }
                for row in results
            ]

        except Exception as error:
            print(f"Error Loading all Actions, {error}")
            return []

    @staticmethod
    def clear_single_audit_log(account_number):
        connection = connect_to_database()
        if not connection:
            return False

        try:
            cursor = connection.cursor()
            cursor.execute("DELETE FROM audit WHERE account_number = %s", (account_number,))
            connection.commit()
            cursor.close()
            connection.close()
            return True

        except Exception as error:
            print(f"Error Clearing {account_number} Actions, {error}")
            return False

    @staticmethod
    def clear_all_audit_logs():
        connection = connect_to_database()
        if not connection:
            return False

        try:
            cursor = connection.cursor()
            cursor.execute("DELETE FROM audit")
            connection.commit()
            cursor.close()
            connection.close()
            return True

        except Exception as error:
            print(f"Error Clearing all Actions, {error}")
            return False


class BankSystem:
    def __init__(self):
        initialize_tables()

    def create_account(self, name, pin, state="Punjab", branch="Chandigarh"):
        account = Account(name, pin, state=state, branch=branch)
        if account.save_to_db():
            Audit.log_action(account.get_account_number(), account.get_name(), "Account Created", 0.0)
            return account
        return None

    def read_account(self, account_number, pin):
        account = Account.load_from_db(account_number, pin)
        if account:
            Audit.log_action(account_number, account.get_name(), "Details Checked", 0.0)
            return account
        return None

    def update_account(self, account):
        return account.save_to_db()

    def delete_account(self, account_number, pin):
        account = Account.load_from_db(account_number, pin)
        if account:
            return account.delete_from_db()
        return False

    def deposit_account(self, account_number, pin, amount):
        account = Account.load_from_db(account_number, pin)
        if account and account.deposit(amount):
            account.save_to_db()
            Audit.log_action(account_number, account.get_name(), "Amount Deposited", amount)
            return True
        return False

    def withdraw_account(self, account_number, pin, amount):
        account = Account.load_from_db(account_number, pin)
        if account and account.withdraw(amount):
            account.save_to_db()
            Audit.log_action(account_number, account.get_name(), "Amount Withdrawn", amount)
            return True
        return False

    def get_account_balance(self, account_number, pin):
        account = Account.load_from_db(account_number, pin)
        if account:
            Audit.log_action(account_number, account.get_name(), "Balance Checked", 0.0)
            return account.get_balance()
        return None

    def get_single_audit_logs(self, account_number):
        return Audit.get_single_audit_logs(account_number)

    def get_all_audit_logs(self):
        return Audit.get_all_audit_logs()

    def clear_single_audit_logs(self, account_number):
        return Audit.clear_single_audit_log(account_number)

    def clear_all_audit_logs(self):
        return Audit.clear_all_audit_logs()


def admin_login(username, password):
    return username == ADMIN_USERNAME and password == ADMIN_PASSWORD

import os, csv, json, hashlib, datetime, math
from decimal import Decimal, InvalidOperation
from .utils import input_date, format_money, clear_screen, pause, hash_password
from .storage import Storage

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

class FinanceApp:
    def __init__(self):
        self.storage = Storage(DATA_DIR)
        self.current_user = None

    def run(self):
        while True:
            clear_screen()
            if not self.current_user:
                self.auth_menu()
            else:
                self.main_menu()

    def auth_menu(self):
        print("=== Personal Finance Manager ===")
        print("1) Login")
        print("2) Create user")
        print("3) Exit")
        choice = input("> ").strip()
        if choice == "1":
            self.login()
        elif choice == "2":
            self.create_user()
        elif choice == "3":
            print('Goodbye!')
            raise SystemExit(0)

    def login(self):
        name = input("Username: ").strip()
        pwd = input("PIN/password: ").strip()
        user = self.storage.find_user_by_name(name)
        if not user:
            print("User not found.")
            pause()
            return
        if hash_password(pwd) != user["password"]:
            print("Incorrect password.")
            pause()
            return
        self.current_user = user
        print(f"Welcome back, {user['name']}!")
        pause()

    def create_user(self):
        name = input("Full name: ").strip()
        pwd = input("Choose a PIN/password: ").strip()
        currency = input("Currency (e.g. USD): ").strip() or "USD"
        user = {
            "user_id": self.storage.new_user_id(),
            "name": name,
            "password": hash_password(pwd),
            "currency": currency
        }
        self.storage.add_user(user)
        print("User created. You can now login.")
        pause()

    def main_menu(self):
        clear_screen()
        print(f"=== Dashboard for {self.current_user['name']} ({self.current_user['currency']}) ===")
        self.show_dashboard()
        print("\nMain Menu:")
        print("1) Transactions")
        print("2) Reports")
        print("3) Savings Goals")
        print("4) Recurring Transactions")
        print("5) Budget Manager")
        print("6) Account / Switch User / Logout")
        print("0) Exit")
        choice = input("> ").strip()
        if choice == "1":
            self.transactions_menu()
        elif choice == "2":
            self.reports_menu()
        elif choice == "3":
            self.savings_menu()
        elif choice == "4":
            self.recurring_menu()
        elif choice == "5":
            self.budget_menu()
        elif choice == "6":
            self.account_menu()
 
        elif choice == "0":
            print("Goodbye!")
            raise SystemExit(0)

    # --- Dashboard & reports ---
    def show_dashboard(self):
        trans = self.storage.get_transactions_for_user(self.current_user["user_id"])
        total_income = sum(Decimal(t["amount"]) for t in trans if t["type"] == "income")
        total_expense = sum(Decimal(t["amount"]) for t in trans if t["type"] == "expense")
        balance = total_income - total_expense
        print(f"Balance: {format_money(balance, self.current_user['currency'])}")
        print(f"Total income: {format_money(total_income, self.current_user['currency'])} | Total expense: {format_money(total_expense, self.current_user['currency'])}")
        # Savings goals progress summary
        goals = self.storage.get_goals(self.current_user["user_id"])
        if goals:
            print("Savings goals:")
            for g in goals:
                target = Decimal(g["target"])
                saved = Decimal(g.get("saved", "0"))
                pct = (saved / target * 100) if target > 0 else 0
                print(f" - {g['name']}: {format_money(saved, self.current_user['currency'])}/{format_money(target, self.current_user['currency'])} ({round(pct,1)}%)")
        # Simple financial health score
        score = self.compute_financial_health(trans)
        print(f"Financial health score: {score}/100")

    def compute_financial_health(self, trans):
        """
        Compute a simple financial health score between 0-100
        based on saving ratio, expense stability, and number of active goals.
        """
        income = sum(Decimal(t["amount"]) for t in trans if t["type"] == "income") or Decimal("0.01")
        expense = sum(Decimal(t["amount"]) for t in trans if t["type"] == "expense")
        saving_ratio = max(0, float((income - expense) / income))
        # penalty for high expense volatility (measured simply by count of transactions)
        tx_count = len(trans)
        volatility_penalty = min(0.3, tx_count / 100.0)
        base = saving_ratio * 80 + 20 * (1 - volatility_penalty)
        return min(100, max(0, int(round(base))))

    # --- Transactions menu ---
    def transactions_menu(self):
        while True:
            clear_screen()
            print("Transactions Menu")
            print("1) Add transaction")
            print("2) View all transactions")
            print("3) Edit transaction")
            print("4) Delete transaction")
            print("5) Search / Filter")
            print("0) Back")
            choice = input("> ").strip()
            if choice == "1":
                self.add_transaction()
            elif choice == "2":
                self.view_transactions()
            elif choice == "3":
                self.edit_transaction()
            elif choice == "4":
                self.delete_transaction()
            elif choice == "5":
                self.search_transactions()
            elif choice == "0":
                return

    def add_transaction(self):
        """
        Add a new income/expense transaction.
        """
        ttype = input("Type (income/expense): ").strip().lower()
        if ttype not in ("income", "expense"):
            print("Type must be 'income' or 'expense'.")
            pause(); return
        amount_s = input("Amount: ").strip()
        try:
            amount = Decimal(amount_s)
        except InvalidOperation:
            print("Invalid amount."); pause(); return
        category = input("Category (e.g. Food, Salary): ").strip() or "Other"
        date = input_date("Date (YYYY-MM-DD) [today]: ")
        description = input("Description: ").strip()
        payment_method = input("Payment method: ").strip() or "Cash"
        txn = {
            "transaction_id": self.storage.new_txn_id(),
            "user_id": self.current_user["user_id"],
            "type": ttype,
            "amount": str(amount),
            "category": category,
            "date": date.isoformat(),
            "description": description,
            "payment_method": payment_method
        }
        self.storage.add_transaction(txn)
        print("Transaction added.")
        pause()

    def view_transactions(self, rows=None):
        trans = self.storage.get_transactions_for_user(self.current_user["user_id"])
        trans = sorted(trans, key=lambda t: t["date"], reverse=True)
        if rows:
            trans = trans[:rows]
        print(f"{'ID':10} {'Date':10} {'Type':7} {'Amount':12} {'Category':12} {'Desc'}")
        for t in trans:
            print(f"{t['transaction_id'][:10]:10} {t['date']:10} {t['type']:7} {format_money(Decimal(t['amount']), self.current_user['currency']):12} {t['category'][:12]:12} {t['description'][:30]}")
        pause()

    def edit_transaction(self):
        tid = input("Transaction ID to edit (prefix allowed): ").strip()
        t = self.storage.find_transaction_by_prefix(self.current_user["user_id"], tid)
        if not t:
            print("Transaction not found."); pause(); return
        print("Leave blank to keep current value.")
        for field in ("type","amount","category","date","description","payment_method"):
            curr = t.get(field)
            new = input(f"{field} [{curr}]: ").strip()
            if new:
                if field=="amount":
                    try:
                        Decimal(new)  # validate
                    except InvalidOperation:
                        print("Invalid amount, skipped."); continue
                if field=="date":
                    try:
                        # simple validation
                        datetime.date.fromisoformat(new)
                    except Exception:
                        print("Invalid date, skipped."); continue
                t[field]=new
        self.storage.update_transaction(t)
        print("Transaction updated."); pause()

    def delete_transaction(self):
        tid = input("Transaction ID to delete (prefix allowed): ").strip()
        t = self.storage.find_transaction_by_prefix(self.current_user["user_id"], tid)
        if not t:
            print("Transaction not found."); pause(); return
        confirm = input(f"Confirm delete {t['transaction_id']}? (y/N): ").strip().lower()
        if confirm=="y":
            self.storage.delete_transaction(t["transaction_id"])
            print("Deleted.")
        else:
            print("Cancelled.")
        pause()

    def search_transactions(self):
        print("Search / Filter")
        start = input_date("Start date (YYYY-MM-DD) [none]: ", allow_empty=True)
        end = input_date("End date (YYYY-MM-DD) [none]: ", allow_empty=True)
        category = input("Category [all]: ").strip() or None
        amt_min = input("Min amount [none]: ").strip()
        amt_max = input("Max amount [none]: ").strip()
        sort = input("Sort by (date/amount) [date]: ").strip() or "date"
        results = self.storage.filter_transactions(
            user_id=self.current_user["user_id"],
            start=start,
            end=end,
            category=category,
            amt_min=Decimal(amt_min) if amt_min else None,
            amt_max=Decimal(amt_max) if amt_max else None,
            sort=sort
        )
        print(f"Found {len(results)} transactions:")
        for t in results:
            print(f"- {t['date']} {t['type']} {format_money(Decimal(t['amount']), self.current_user['currency'])} {t['category']} {t['description'][:30]}")
        pause()

    # --- Savings goals ---
    def savings_menu(self):
        while True:
            clear_screen()
            print("Savings Goals")
            print("1) Add goal")
            print("2) View goals")
            print("3) Move money to goal (record saved amount)")
            print("0) Back")
            c = input("> ").strip()
            if c=="1":
                self.add_goal()
            elif c=="2":
                self.list_goals()
            elif c=="3":
                self.add_saved_to_goal()
            elif c=="0":
                return

    def add_goal(self):
        name = input("Goal name: ").strip()
        target_s = input("Target amount: ").strip()
        try:
            target = Decimal(target_s)
        except Exception:
            print("Invalid number."); pause(); return
        due = input_date("Target date (YYYY-MM-DD) [optional]: ", allow_empty=True)
        goal = {
            "id": self.storage.new_goal_id(),
            "user_id": self.current_user["user_id"],
            "name": name,
            "target": str(target),
            "saved": "0",
            "due": due.isoformat() if due else ""
        }
        self.storage.add_goal(goal)
        print("Goal added."); pause()

    def list_goals(self):
        goals = self.storage.get_goals(self.current_user["user_id"])
        if not goals:
            print("No goals.")
            pause(); return
        for g in goals:
            saved = Decimal(g.get("saved","0"))
            target = Decimal(g["target"])
            pct = (saved/target*100) if target>0 else 0
            print(f"{g['id'][:8]} {g['name']}: {format_money(saved,self.current_user['currency'])}/{format_money(target,self.current_user['currency'])} ({round(pct,1)}%) due: {g.get('due') or 'N/A'}")
        pause()

    def add_saved_to_goal(self):
        gid = input("Goal id (prefix allowed): ").strip()
        g = self.storage.find_goal_by_prefix(self.current_user["user_id"], gid)
        if not g:
            print("Goal not found."); pause(); return
        amt = input("Amount to add to saved: ").strip()
        try:
            a = Decimal(amt)
        except Exception:
            print("Invalid amount."); pause(); return
        g["saved"] = str(Decimal(g.get("saved","0")) + a)
        self.storage.update_goal(g)
        print("Saved amount updated."); pause()

    # --- Recurring transactions ---
    def recurring_menu(self):
        while True:
            clear_screen()
            print("Recurring Transactions")
            print("1) Add recurring")
            print("2) View recurring")
            print("3) Generate due (apply now)")
            print("0) Back")
            c = input("> ").strip()
            if c=="1":
                self.add_recurring()
            elif c=="2":
                self.list_recurring()
            elif c=="3":
                self.apply_recurring_now()
            elif c=="0":
                return

    def add_recurring(self):
        name = input("Description: ").strip()
        amount_s = input("Amount: ").strip()
        try:
            amount = Decimal(amount_s)
        except Exception:
            print("Invalid."); pause(); return
        period = input("Period (monthly/weekly/daily): ").strip().lower()
        if period not in ("monthly","weekly","daily"):
            print("Invalid period."); pause(); return
        r = {
            "id": self.storage.new_recurring_id(),
            "user_id": self.current_user["user_id"],
            "description": name,
            "amount": str(amount),
            "period": period,
            "last_applied": ""
        }
        self.storage.add_recurring(r)
        print("Recurring added."); pause()

    def list_recurring(self):
        recs = self.storage.get_recurring(self.current_user["user_id"])
        for r in recs:
            print(f"{r['id'][:8]} {r['description']} {r['amount']} {r['period']} last: {r.get('last_applied') or 'never'}")
        pause()

    def apply_recurring_now(self):
        recs = self.storage.get_recurring(self.current_user["user_id"])
        count = 0
        for r in recs:
            txn = {
                "transaction_id": self.storage.new_txn_id(),
                "user_id": self.current_user["user_id"],
                "type": "expense" if Decimal(r["amount"])<0 else "income",
                "amount": str(abs(Decimal(r["amount"]))),
                "category": "Recurring",
                "date": datetime.date.today().isoformat(),
                "description": f"Recurring: {r['description']}",
                "payment_method": "Auto"
            }
            self.storage.add_transaction(txn)
            r["last_applied"] = datetime.date.today().isoformat()
            self.storage.update_recurring(r)
            count += 1
        print(f"Applied {count} recurring transactions.") 
        pause()

    # --- Budget manager ---
    def budget_menu(self):
        while True:
            clear_screen()
            print("Budget Manager")
            print("1) Set monthly budget by category")
            print("2) View budgets and usage")
            print("0) Back")
            c = input("> ").strip()
            if c=="1":
                self.set_budget()
            elif c=="2":
                self.view_budgets()
            elif c=="0":
                return

    def set_budget(self):
        cat = input("Category name: ").strip()
        amt = input("Monthly budget amount: ").strip()
        try:
            a = Decimal(amt)
        except Exception:
            print("Invalid."); pause(); return
        b = {
            "id": self.storage.new_budget_id(),
            "user_id": self.current_user["user_id"],
            "category": cat,
            "amount": str(a)
        }
        self.storage.add_budget(b)
        print("Budget set."); pause()

    def view_budgets(self):
        budgets = self.storage.get_budgets(self.current_user["user_id"])
        trans = self.storage.get_transactions_for_user(self.current_user["user_id"])
        today = datetime.date.today()
        month_str = today.strftime("%Y-%m")
        for b in budgets:
            # sum expenses for this category in current month
            used = sum(Decimal(t["amount"]) for t in trans if t["category"]==b["category"] and t["date"].startswith(month_str) and t["type"]=="expense")
            print(f"{b['category']}: used {format_money(used,self.current_user['currency'])} / budget {format_money(Decimal(b['amount']),self.current_user['currency'])}")
            # ascii bar
            pct = float(used / Decimal(b['amount'])) if Decimal(b['amount'])>0 else 0.0
            bars = int(pct*20)
            print("[" + "#"*bars + "-"*(20-bars) + f"] {round(pct*100,1)}%")
        pause()

    # --- Account management ---
    def account_menu(self):
        print("1) Switch user")
        print("2) Logout")
        print("0) Back")
        c = input("> ").strip()
        if c=="1":
            self.current_user = None
        elif c=="2":
            self.current_user = None
        elif c=="0":
            return

    def reports_menu(self):
        clear_screen()
        print("Reports:")
        print("1) Monthly summary")
        print("2) Category breakdown (current month)")
        print("3) Spending trend (ASCII chart last 6 months)")
        print("0) Back")
        c = input("> ").strip()
        if c=="1":
            self.monthly_summary()
        elif c=="2":
            self.category_breakdown()
        elif c=="3":
            self.spending_trend()
        elif c=="0":
            return

    def monthly_summary(self):
        trans = self.storage.get_transactions_for_user(self.current_user["user_id"])
        # group by month
        by_month = {}
        for t in trans:
            m = t["date"][:7]
            by_month.setdefault(m, {"income":Decimal("0"), "expense":Decimal("0")})
            if t["type"]=="income":
                by_month[m]["income"] += Decimal(t["amount"])
            else:
                by_month[m]["expense"] += Decimal(t["amount"])
        for m in sorted(by_month.keys(), reverse=True):
            inc = by_month[m]["income"]
            exp = by_month[m]["expense"]
            print(f"{m}: Income {format_money(inc,self.current_user['currency'])} | Expense {format_money(exp,self.current_user['currency'])} | Net {format_money(inc-exp,self.current_user['currency'])}")
        pause()

    def category_breakdown(self):
        trans = self.storage.get_transactions_for_user(self.current_user["user_id"])
        this_month = datetime.date.today().strftime("%Y-%m")
        by_cat = {}
        for t in trans:
            if not t["date"].startswith(this_month): continue
            by_cat.setdefault(t["category"], Decimal("0"))
            if t["type"]=="expense":
                by_cat[t["category"]] += Decimal(t["amount"])
        total = sum(by_cat.values()) or Decimal("1")
        for c,v in sorted(by_cat.items(), key=lambda x: x[1], reverse=True):
            pct = float(v/total*100)
            bars = int(pct/5)
            print(f"{c}: {format_money(v,self.current_user['currency'])} {'#'*bars} {round(pct,1)}%")
        pause()

    def spending_trend(self):
        trans = self.storage.get_transactions_for_user(self.current_user["user_id"])
        today = datetime.date.today()
        months = []
        for i in range(5,-1,-1):
            m = (today - datetime.timedelta(days=30*i)).strftime("%Y-%m")
            months.append(m)
        data = []
        for m in months:
            total = sum(Decimal(t["amount"]) for t in trans if t["date"].startswith(m) and t["type"]=="expense")
            data.append(total)
        # ASCII chart
        maxv = max(data) or Decimal("1")
        for m,v in zip(months,data):
            bars = int((v/maxv)*50) if maxv>0 else 0
            print(f"{m} | " + "*"*bars + f" {format_money(v,self.current_user['currency'])}")
        pause()

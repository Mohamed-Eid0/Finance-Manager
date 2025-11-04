import os, csv, json, re
from decimal import Decimal
from typing import List

class Storage:
    def __init__(self, data_dir):
        os.makedirs(data_dir, exist_ok=True)
        self.users_file = os.path.join(data_dir, "users.json")
        self.tx_file = os.path.join(data_dir, "transactions.csv")
        self.goals_file = os.path.join(data_dir, "goals.json")
        self.recurring_file = os.path.join(data_dir, "recurring.json")
        self.budgets_file = os.path.join(data_dir, "budgets.json")
        # ensure files exist
        for p, default in [(self.users_file, "[]"), (self.tx_file, None), (self.goals_file, "[]"), (self.recurring_file, "[]"), (self.budgets_file, "[]")]:
            if not os.path.exists(p):
                if default is None:
                    # create CSV header
                    with open(p,"w",newline='',encoding="utf-8") as f:
                        writer = csv.writer(f)
                        writer.writerow(["transaction_id","user_id","type","amount","category","date","description","payment_method"])
                else:
                    with open(p,"w",encoding="utf-8") as f:
                        f.write(default)

    # --- users ---
    def load_users(self):
        with open(self.users_file,"r",encoding="utf-8") as f:
            return json.load(f)

    def save_users(self, users):
        with open(self.users_file,"w",encoding="utf-8") as f:
            json.dump(users,f,indent=2)

    def add_user(self, user):
        users = self.load_users()
        users.append(user)
        self.save_users(users)

    def find_user_by_name(self, name):
        users = self.load_users()
        for u in users:
            if u["name"]==name:
                return u
        return None

    # --- transactions ---
    def new_txn_id(self):
        max_n = 0
        if os.path.exists(self.tx_file):
            with open(self.tx_file, "r", newline='', encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for r in reader:
                    m = re.match(r"TXN0*(\d+)$", r["transaction_id"])
                    if m:
                        try:
                            n = int(m.group(1))
                            if n > max_n:
                                max_n = n
                        except Exception:
                            continue
        next_n = max_n + 1
        return f"TXN{next_n:04d}"

    def new_user_id(self):
        # simple numeric zero-padded user ids: 0001, 0002, ...
        users = []
        if os.path.exists(self.users_file):
            users = self.load_users()
        max_n = 0
        for u in users:
            if re.fullmatch(r"\d{1,}", str(u.get("user_id",""))):
                try:
                    n = int(u["user_id"])
                    if n > max_n:
                        max_n = n
                except Exception:
                    continue
        next_n = max_n + 1
        return f"{next_n:04d}"

    def new_goal_id(self):
        # goal-N
        goals = []
        if os.path.exists(self.goals_file):
            goals = self.load_goals()
        max_n = 0
        for g in goals:
            m = re.match(r"goal-(\d+)$", g.get("id",""))
            if m:
                try:
                    n = int(m.group(1))
                    if n > max_n:
                        max_n = n
                except Exception:
                    continue
        return f"goal-{max_n+1}"

    def new_recurring_id(self):
        recs = []
        if os.path.exists(self.recurring_file):
            recs = self.load_recurring()
        max_n = 0
        for r in recs:
            m = re.match(r"recurring-(\d+)$", r.get("id",""))
            if m:
                try:
                    n = int(m.group(1))
                    if n > max_n:
                        max_n = n
                except Exception:
                    continue
        return f"recurring-{max_n+1}"

    def new_budget_id(self):
        b = []
        if os.path.exists(self.budgets_file):
            b = self.load_budgets()
        max_n = 0
        for bb in b:
            m = re.match(r"budget-(\d+)$", bb.get("id",""))
            if m:
                try:
                    n = int(m.group(1))
                    if n > max_n:
                        max_n = n
                except Exception:
                    continue
        return f"budget-{max_n+1}"

    def add_transaction(self, txn):
        with open(self.tx_file,"a",newline='',encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([txn["transaction_id"],txn["user_id"],txn["type"],txn["amount"],txn["category"],txn["date"],txn["description"],txn["payment_method"]])

    def get_transactions_for_user(self, user_id):
        res=[]
        with open(self.tx_file,"r",newline='',encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                if r["user_id"]==user_id:
                    res.append(r)
        return res

    def find_transaction_by_prefix(self, user_id, prefix):
        with open(self.tx_file,"r",newline='',encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                if r["user_id"]==user_id and r["transaction_id"].startswith(prefix):
                    return r
        return None

    def update_transaction(self, new_tx):
        rows=[]
        with open(self.tx_file,"r",newline='',encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                if r["transaction_id"]==new_tx["transaction_id"]:
                    rows.append(new_tx)
                else:
                    rows.append(r)
        # write back
        with open(self.tx_file,"w",newline='',encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["transaction_id","user_id","type","amount","category","date","description","payment_method"])
            for r in rows:
                writer.writerow([r["transaction_id"],r["user_id"],r["type"],r["amount"],r["category"],r["date"],r["description"],r["payment_method"]])

    def delete_transaction(self, txn_id):
        rows=[]
        with open(self.tx_file,"r",newline='',encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                if r["transaction_id"]!=txn_id:
                    rows.append(r)
        with open(self.tx_file,"w",newline='',encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["transaction_id","user_id","type","amount","category","date","description","payment_method"])
            for r in rows:
                writer.writerow([r["transaction_id"],r["user_id"],r["type"],r["amount"],r["category"],r["date"],r["description"],r["payment_method"]])

    def filter_transactions(self, user_id, start=None, end=None, category=None, amt_min=None, amt_max=None, sort="date"):
        res = self.get_transactions_for_user(user_id)
        out = []
        for r in res:
            d = r["date"]
            if start and d < start.isoformat(): continue
            if end and d > end.isoformat(): continue
            if category and r["category"]!=category: continue
            a = Decimal(r["amount"])
            if amt_min and a < amt_min: continue
            if amt_max and a > amt_max: continue
            out.append(r)
        if sort=="amount":
            out.sort(key=lambda x: Decimal(x["amount"]), reverse=True)
        else:
            out.sort(key=lambda x: x["date"], reverse=True)
        return out

    # --- goals ---
    def load_goals(self):
        with open(self.goals_file,"r",encoding="utf-8") as f:
            return json.load(f)

    def save_goals(self, goals):
        with open(self.goals_file,"w",encoding="utf-8") as f:
            json.dump(goals,f,indent=2)

    def add_goal(self, g):
        goals = self.load_goals()
        goals.append(g)
        self.save_goals(goals)

    def get_goals(self, user_id):
        return [g for g in self.load_goals() if g["user_id"]==user_id]

    def find_goal_by_prefix(self, user_id, prefix):
        for g in self.get_goals(user_id):
            if g["id"].startswith(prefix):
                return g
        return None

    def update_goal(self, newg):
        goals = self.load_goals()
        for i,g in enumerate(goals):
            if g["id"]==newg["id"]:
                goals[i]=newg
                break
        self.save_goals(goals)

    # --- recurring ---
    def load_recurring(self):
        with open(self.recurring_file,"r",encoding="utf-8") as f:
            return json.load(f)

    def save_recurring(self, recs):
        with open(self.recurring_file,"w",encoding="utf-8") as f:
            json.dump(recs,f,indent=2)

    def add_recurring(self, r):
        recs = self.load_recurring()
        recs.append(r)
        self.save_recurring(recs)

    def get_recurring(self, user_id):
        return [r for r in self.load_recurring() if r["user_id"]==user_id]

    def update_recurring(self, newr):
        recs = self.load_recurring()
        for i,r in enumerate(recs):
            if r["id"]==newr["id"]:
                recs[i]=newr
                break
        self.save_recurring(recs)

    # --- budgets ---
    def load_budgets(self):
        with open(self.budgets_file,"r",encoding="utf-8") as f:
            return json.load(f)

    def save_budgets(self, b):
        with open(self.budgets_file,"w",encoding="utf-8") as f:
            json.dump(b,f,indent=2)

    def add_budget(self, b):
        budgets = self.load_budgets()
        budgets.append(b)
        self.save_budgets(budgets)

    def get_budgets(self, user_id):
        return [b for b in self.load_budgets() if b["user_id"]==user_id]


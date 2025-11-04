import datetime, os, hashlib

def input_date(prompt, allow_empty=False):
    s = input(prompt)
    s = s.strip()
    if not s:
        if allow_empty:
            return None
        return datetime.date.today()
    try:
        return datetime.date.fromisoformat(s)
    except Exception:
        print("Invalid date format, using today.")
        return datetime.date.today()

def format_money(amount, currency="USD"):
    from decimal import Decimal
    a = Decimal(amount)
    return f"{currency} {a.quantize(Decimal('0.01'))}"

def clear_screen():
    os.system("cls" if os.name=='nt' else "clear")

def pause():
    input("Press Enter to continue...")

def hash_password(p):
    return hashlib.sha256(p.encode("utf-8")).hexdigest()

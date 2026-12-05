import sys, json, re, datetime, collections
import openpyxl

src, out = sys.argv[1], sys.argv[2]
ws = openpyxl.load_workbook(src, data_only=False).worksheets[0]

def parse_date(v):
    if isinstance(v, datetime.datetime):
        return v.date().isoformat()
    if isinstance(v, str):
        m = re.match(r"\s*(\d{1,2})\s*-\s*(\d{1,2})\s*-\s*(\d{4})", v)
        if m:
            d, mo, y = map(int, m.groups())
            return f"{y:04d}-{mo:02d}-{d:02d}"
    if isinstance(v, str):  # تاريخ ناتج عن دالة AI بكوكل شيت: نأخذ القيمة المخزنة بنهاية الصيغة
        m = re.search(r'\),\s*"(\d{1,2})-(\d{1,2})-(\d{4})"\)\s*$', v)
        if m:
            d, mo, y = map(int, m.groups())
            return f"{y:04d}-{mo:02d}-{d:02d}"
    return None

# اسم المجهز كما يكتب بعمود "جهة الصرف" -> الاسم الموحد
CANON = {
 'مجمع الاخوين':'مجمع الاخوين','قائمة نقد الجذور':'الجذور','مكتب الجذور':'الجذور',
 'تسديد مذخر ايليا':'ايليا','مذخر ايليا':'ايليا',
 'مذخر الضامن':'الضامن','مذخر سما الضامن':'الضامن','سما الضامن':'الضامن','الضامن':'الضامن',
 'مكتب صدف':'مكتب صدف','صدف':'مكتب صدف',
 'تسديد مذخر الجبال':'جبال','جبال':'جبال',
 'مذخر هورمان':'هورمان','هورمان':'هورمان',
 'مذخر امازون':'امازون','الرايه':'الرايه','الثريا':'الثريا',
 'مذخر بندول':'بندول','بندول':'بندول',
 'علي السيلاوي':'كوزمتك علي السيلاوي','حليب':'حليب','كوزمتك حامد':'كوزمتك حامد',
}
ASOF = "2026-11-30"   # مبلغ الكشف 113,877,471 بتاريخ 30-11 يساوي مجموع الديون بالملف

suppliers = {}
for r in range(4, 17):
    n, v = ws.cell(r, 21).value, ws.cell(r, 22).value
    if n and isinstance(v, (int, float)):
        suppliers[n.strip()] = int(v)

entries = []
def add(date, typ, amount, party="", supplier=None):
    entries.append({"date": date, "type": typ, "amount": int(round(amount)), "party": (party or "").strip(), "note": "", "supplier": supplier})

for r in range(4, ws.max_row + 1):
    date = parse_date(ws.cell(r, 2).value)
    if not date:
        continue
    C, D, E, F, G, H, I, J, K = [ws.cell(r, c).value for c in range(3, 12)]
    num = lambda x: isinstance(x, (int, float)) and x > 0
    if num(C): add(date, "daily_sales", C)
    if num(D): add(date, "other_income", D, E)
    if num(F):
        g = (G or "").strip()
        name = CANON.get(g, g)
        suppliers.setdefault(name, 0)
        add(date, "supplier_payment", F, g, name)
    if num(H): add(date, "general_expense", H, I)
    if num(J): add(date, "operating_expense", J, K)

entries.sort(key=lambda e: e["date"])
names = list(suppliers)
sid = {n: f"s{i+1}" for i, n in enumerate(names)}
state = {
  "v": 2, "settings": {"rate": 20},
  "suppliers": [{"id": sid[n], "name": n, "balance": suppliers[n], "asOf": ASOF} for n in names],
  "entries": [],
}
for i, e in enumerate(entries):
    state["entries"].append({"id": f"h{i+1}", "date": e["date"], "type": e["type"], "amount": e["amount"],
        "party": e["party"], "note": "", "supplierId": sid[e["supplier"]] if e["supplier"] else None})
json.dump(state, open(out, "w"), ensure_ascii=False)

agg = collections.defaultdict(lambda: collections.defaultdict(int))
for e in entries:
    agg[e["date"][:7]][e["type"]] += e["amount"]
print("entries:", len(entries), "suppliers:", len(names), "debt total:", sum(suppliers.values()))
for k in sorted(agg):
    print(k, dict(agg[k]))

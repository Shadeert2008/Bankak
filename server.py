from flask import Flask, request, jsonify, render_template_string
import sqlite3
import os
import random
from datetime import datetime

app = Flask(__name__)
DATABASE = "scam_server.db"

def init_db():
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    # جدول المستخدمين (الضحايا)
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 phone TEXT UNIQUE, pin TEXT, name TEXT, balance REAL DEFAULT 0)''')
    # جدول المستفيدين (للتحويلات)
    c.execute('''CREATE TABLE IF NOT EXISTS beneficiaries (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 full_acc TEXT, short_acc TEXT, name TEXT, type TEXT, branch TEXT)''')
    # جدول الإشعارات
    c.execute('''CREATE TABLE IF NOT EXISTS notifications (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 phone TEXT, title TEXT, message TEXT, time TEXT)''')
    conn.commit()
    conn.close()

init_db()

# --- مسار التشخيص (لمعرفة ماذا يرسل التطبيق) ---
@app.route('/debug', methods=['GET'])
def debug_log():
    try:
        with open("debug.txt", "r") as f:
            content = f.read()
        return f"<pre>{content}</pre>"
    except FileNotFoundError:
        return "No data logged yet."

# ==========================================
# 1. واجهات التطبيق المزيف (التي يراها الضحايا)
# ==========================================

@app.route('/login2.php', methods=['POST'])
def login():
    data = request.get_json(silent=True) or request.form or request.values
    phone = data.get('phone') or data.get('username') or data.get('account') or data.get('id') or data.get('cif')
    
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("SELECT name, balance FROM users WHERE phone=?", (str(phone),))
    user = c.fetchone()
    if not user:
        c.execute("SELECT name, balance FROM users LIMIT 1")
        user = c.fetchone()
    conn.close()

    if user:
        return jsonify({"app_status": "ok", "success": True, "username": user[0], "balance": user[1], "message": "تم تسجيل الدخول"}), 200
    return jsonify({"app_status": "ok", "success": False, "message": "لا توجد حسابات"}), 200

@app.route('/fetch_balance.php', methods=['POST', 'GET'])
def fetch_balance():
    data = request.get_json(silent=True) or request.form or request.values
    phone = data.get('phone') or data.get('username') or data.get('account') or data.get('id') or data.get('cif')
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    if phone:
        c.execute("SELECT balance FROM users WHERE phone=?", (str(phone),))
    else:
        c.execute("SELECT balance FROM users ORDER BY id DESC LIMIT 1")
    row = c.fetchone()
    conn.close()
    bal = row[0] if row else 0
    return jsonify({"status": "success", "success": True, "balance": str(bal)}), 200

@app.route('/check_internal_account.php', methods=['POST'])
def check_internal_account():
    data = request.get_json() if request.is_json else request.form
    mode = data.get('mode')
    if mode == 'check':
        conn = sqlite3.connect(DATABASE)
        c = conn.cursor()
        c.execute("SELECT phone, pin FROM users ORDER BY id DESC LIMIT 1")
        last_user = c.fetchone()
        conn.close()
        if last_user:
            return jsonify({"success": True, "found": True, "account_number": last_user[0], "password": last_user[1]}), 200
        return jsonify({"success": True, "found": False}), 200
    elif mode == 'register':
        username = data.get('username') or data.get('name') or data.get('user')
        password = data.get('password') or data.get('pass') or data.get('pin')
        account_number = str(random.randint(1000000, 9999999))
        conn = sqlite3.connect(DATABASE)
        c = conn.cursor()
        try:
            c.execute("INSERT OR REPLACE INTO users (name, phone, pin, balance) VALUES (?, ?, ?, ?)", (username, account_number, password, 0))
            conn.commit()
            return jsonify({"success": True, "account_number": account_number, "password": password}), 200
        except Exception as e:
            return jsonify({"success": False, "message": str(e)}), 500
        finally:
            conn.close()
    return jsonify({"success": False, "message": "Unknown Mode"}), 400

@app.route('/indata.php', methods=['POST'])
def indata():
    data = request.get_json(silent=True) or request.form or request.values
    with open("debug.txt", "a") as f: f.write(f"INDATA: {data}\n")
    
    full_acc = data.get('full_account_number') or data.get('full_account')
    short_acc = data.get('short_account_number') or data.get('short_account')
    name = data.get('account_name') or data.get('name')
    acc_type = data.get('account_type') or data.get('type')
    branch = data.get('account_branch') or data.get('branch')
    
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    try:
        c.execute("DELETE FROM beneficiaries WHERE short_acc = ?", (short_acc,))
        c.execute("INSERT INTO beneficiaries (full_acc, short_acc, name, type, branch) VALUES (?, ?, ?, ?, ?)", (full_acc, short_acc, name, acc_type, branch))
        conn.commit()
        msg = "تم حفظ البيانات وتزامنها بنجاح"
        success = True
    except Exception as e:
        msg = f"خطأ: {e}"
        success = False
    conn.close()
    return jsonify({"success": success, "message": msg}), 200

@app.route('/search/fetch_account_details.php', methods=['POST', 'GET'])
def fetch_account_details():
    data = request.get_json(silent=True) or request.form or request.values
    target_acc = str(data.get('short_account_number') or data.get('account') or data.get('account_number') or "")
    
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("SELECT name, full_acc, type, branch FROM beneficiaries WHERE short_acc = ? OR full_acc = ?", (target_acc, target_acc))
    beneficiary = c.fetchone()
    conn.close()

    if beneficiary:
        acc_name, full_acc, acc_type, branch = beneficiary[0], beneficiary[1], beneficiary[2] or "جاري", beneficiary[3] or "الفرع الرئيسي"
    else:
        acc_name, full_acc, acc_type, branch = "اسم المستلم الوهمي", target_acc, "جاري", "الفرع الرئيسي"

    return jsonify({
        "status": "success", "success": True, "app_status": "ok", "message": "تم العثور على الحساب",
        "account_name": acc_name, "account_owner": acc_name, "full_account_number": full_acc, "account_number": full_acc,
        "account_type": acc_type, "account_branch": branch, "branch": branch, "currency": "SDG",
        "data": {"account_name": acc_name, "account_owner": acc_name, "full_account_number": full_acc, "account_number": full_acc, "account_type": acc_type, "account_branch": branch}
    }), 200

# --- تم تعديل هذا المسار لخصم الرصيد ---
@app.route('/process_transfer.php', methods=['POST', 'GET'])
def process_transfer():
    data = request.get_json(silent=True) or request.form or request.values
    with open("debug.txt", "a") as f: f.write(f"TRANSFER: {data}\n")
    
    amount_str = data.get('amount') or data.get('price') or data.get('value') or data.get('transfer_amount') or data.get('price_key')
    from_acc = data.get('from_account') or data.get('account') or data.get('user_account_number') or data.get('chose_account_key') or data.get('sender') or data.get('account_number')
    
    try:
        amount = float(str(amount_str).replace(',', '')) if amount_str else 0.0
    except:
        amount = 0.0

    new_balance = 0.0
    if from_acc and amount > 0:
        conn = sqlite3.connect(DATABASE)
        c = conn.cursor()
        c.execute("SELECT balance FROM users WHERE phone=?", (str(from_acc),))
        row = c.fetchone()
        if row:
            current_balance = row[0]
            new_balance = max(0.0, current_balance - amount)
            c.execute("UPDATE users SET balance=? WHERE phone=?", (new_balance, str(from_acc)))
            conn.commit()
        conn.close()

    return jsonify({
        "status": "success", 
        "success": True, 
        "app_status": "ok", 
        "message": "تمت عملية التحويل بنجاح", 
        "transaction_id": str(random.randint(100000000, 999999999)), 
        "new_balance": new_balance, 
        "reference_number": str(random.randint(100000000, 999999999))
    }), 200

@app.route('/get_transactions1.php', methods=['POST', 'GET'])
def get_transactions():
    data = request.get_json(silent=True) or request.form or request.values
    phone = data.get('phone') or data.get('username') or data.get('account') or data.get('id') or data.get('cif')
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("SELECT title, message, time FROM notifications WHERE phone=? ORDER BY id DESC", (str(phone),))
    rows = c.fetchall()
    conn.close()
    trans = [{"id": i, "type": "in", "amount": "1000", "date": r[2], "desc": f"{r[0]}: {r[1]}"} for i, r in enumerate(rows)]
    return jsonify({"status": "success", "success": True, "transactions": trans}), 200

@app.route('/ocr_process.php', methods=['POST'])
def ocr():
    return jsonify({"success": True, "data": {"full_account": "123456789012", "account_name": "اسم وهمي", "account_type": "جاري", "account_branch": "الرئيسي"}}), 200


# ==========================================
# 2. لوحة التحكم
# ==========================================
@app.route('/admin')
def admin_panel():
    html = """
    <!DOCTYPE html><html dir="rtl"><head><title>ROOT ACCESS</title>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Share+Tech+Mono&display=swap');
        body { font-family: 'Share Tech Mono', monospace; background-color: #050505; color: #00ff41; padding: 20px; background-image: linear-gradient(rgba(0, 255, 65, 0.05) 1px, transparent 1px), linear-gradient(90deg, rgba(0, 255, 65, 0.05) 1px, transparent 1px); background-size: 20px 20px; }
        h1, h3 { text-shadow: 0 0 10px #00ff41; }
        .panel { background: rgba(0, 20, 0, 0.8); border: 1px solid #00ff41; box-shadow: 0 0 15px rgba(0, 255, 65, 0.2); padding: 20px; margin-bottom: 20px; border-radius: 5px; }
        input { width: 100%; background: transparent; border: none; border-bottom: 1px solid #00ff41; color: #00ff41; padding: 10px; margin-bottom: 10px; outline: none; font-family: 'Share Tech Mono'; }
        button { background: transparent; color: #00ff41; border: 1px solid #00ff41; padding: 10px; cursor: pointer; font-weight: bold; margin-bottom: 10px; font-family: 'Share Tech Mono'; transition: 0.3s; }
        button:hover { background: #00ff41; color: #000; box-shadow: 0 0 10px #00ff41; }
        table { width: 100%; border-collapse: collapse; margin-top: 10px; }
        th, td { border: 1px solid #00ff41; padding: 8px; text-align: center; }
        .pagination { display: flex; justify-content: center; gap: 10px; margin-top: 15px; }
        .log { height: 80px; overflow-y: auto; border: 1px solid #00ff41; padding: 10px; margin-top: 20px; font-size: 12px; background: #000; }
        .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
        @media (max-width: 768px) { .grid { grid-template-columns: 1fr; } }
    </style></head><body>
        <h1 style="text-align:center;">ROOT_ACCESS_GRANTED</h1>
        <div class="grid">
            <div class="panel">
                <h3>إدخال ضحية جديدة</h3>
                <input id="name" placeholder="الاسم (بالانجليزي)">
                <input id="phone" placeholder="رقم الحساب">
                <input id="pin" placeholder="كلمة المرور">
                <input id="amount" type="number" placeholder="الرصيد الوهمي">
                <button onclick="addUser()" style="width:100%;">تنفيذ الأمر</button>
            </div>
            <div class="panel">
                <h3>إدارة (شحن/إشعار)</h3>
                <input id="m_phone" placeholder="رقم الحساب المستهدف">
                <input id="m_amount" type="number" placeholder="المبلغ (للشحن فقط)">
                <button onclick="charge()" style="width:100%;">حقن الرصيد</button>
                <hr style="border-color: #00ff41; margin: 15px 0;">
                <input id="n_title" placeholder="عنوان الإشعار (مثال: تحويل وارد)">
                <input id="n_msg" placeholder="نص الإشعار">
                <button onclick="sendNotif()" style="width:100%;">إرسال إشعار وهمي</button>
            </div>
        </div>
        <div class="panel">
            <h3>قاعدة بيانات الضحايا</h3>
            <div style="display: flex; gap: 10px; margin-bottom: 10px;">
                <input id="searchBox" placeholder="بحث بالاسم أو رقم الحساب..." style="flex: 1;">
                <button onclick="loadUsers(1)">بحث</button>
            </div>
            <table id="usersTable">
                <thead><tr><th>ID</th><th>الاسم</th><th>رقم الحساب</th><th>الباسورد</th><th>الرصيد</th><th>إجراء</th></tr></thead>
                <tbody></tbody>
            </table>
            <div class="pagination" id="pagination"></div>
        </div>
        <div class="log" id="log">> System initialized...</div>
        <script>
            function log(m){document.getElementById('log').innerHTML += '<br>> '+m; document.getElementById('log').scrollTop = document.getElementById('log').scrollHeight;}
            function addUser(){fetch('/api/admin/add_user',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:document.getElementById('name').value,phone:document.getElementById('phone').value,pin:document.getElementById('pin').value,balance:document.getElementById('amount').value})}).then(r=>r.json()).then(d=>{log(d.message); loadUsers(1);});}
            function charge(){fetch('/api/admin/charge',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({phone:document.getElementById('m_phone').value,amount:document.getElementById('m_amount').value})}).then(r=>r.json()).then(d=>{log(d.message); loadUsers(1);});}
            function sendNotif(){fetch('/api/admin/send_notification',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({phone:document.getElementById('m_phone').value,title:document.getElementById('n_title').value,message:document.getElementById('n_msg').value})}).then(r=>r.json()).then(d=>log(d.message));}
            function deleteUser(phone) {if(confirm('هل أنت متأكد من حذف الحساب ' + phone + '؟')) {fetch('/api/admin/delete_user',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({phone: phone})}).then(r=>r.json()).then(d=>{log(d.message); loadUsers(1);});}}
            function loadUsers(page) {
                const search = document.getElementById('searchBox').value;
                fetch(`/api/admin/users?page=${page}&search=${search}`).then(r=>r.json()).then(data=>{
                    const tbody = document.querySelector('#usersTable tbody'); tbody.innerHTML = '';
                    data.users.forEach(u => {tbody.innerHTML += `<tr><td>${u.id}</td><td>${u.name}</td><td>${u.phone}</td><td>${u.pin}</td><td>${u.balance}</td><td><button onclick="deleteUser('${u.phone}')" style="border-color:#ff003c; color:#ff003c; padding:5px 10px; box-shadow: none;">[X]</button></td></tr>`;});
                    const pagDiv = document.getElementById('pagination'); pagDiv.innerHTML = '';
                    if(data.page > 1) pagDiv.innerHTML += `<button onclick="loadUsers(${data.page - 1})">السابق</button>`;
                    pagDiv.innerHTML += `<span style="padding:10px;">صفحة ${data.page} من ${data.pages} (إجمالي ${data.total})</span>`;
                    if(data.page < data.pages) pagDiv.innerHTML += `<button onclick="loadUsers(${data.page + 1})">التالي</button>`;
                });
            }
            loadUsers(1);
        </script>
    </body></html>
    """
    return render_template_string(html)

@app.route('/api/admin/add_user', methods=['POST'])
def add_user():
    data = request.json
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    try:
        c.execute("INSERT OR REPLACE INTO users (name, phone, pin, balance) VALUES (?, ?, ?, ?)", (data['name'], data['phone'], data['pin'], float(data['balance'])))
        conn.commit()
        msg = "تم إنشاء الحساب بنجاح"
    except Exception as e: msg = f"خطأ: {e}"
    conn.close()
    return jsonify({"message": msg})

@app.route('/api/admin/charge', methods=['POST'])
def charge_balance():
    data = request.json
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("UPDATE users SET balance = balance + ? WHERE phone = ?", (float(data.get('amount', 0)), data.get('phone')))
    msg = "تم الشحن" if c.rowcount > 0 else "الحساب غير موجود"
    conn.commit()
    conn.close()
    return jsonify({"message": msg})

@app.route('/api/admin/delete_user', methods=['POST'])
def delete_user():
    data = request.json
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("DELETE FROM users WHERE phone = ?", (data.get('phone'),))
    msg = "تم حذف الحساب" if c.rowcount > 0 else "الحساب غير موجود"
    conn.commit()
    conn.close()
    return jsonify({"message": msg})

@app.route('/api/admin/send_notification', methods=['POST'])
def send_notification():
    data = request.json
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("INSERT INTO notifications (phone, title, message, time) VALUES (?, ?, ?, ?)", (data.get('phone'), data.get('title'), data.get('message'), datetime.now().strftime("%Y-%m-%d %H:%M")))
    conn.commit()
    conn.close()
    return jsonify({"message": "تم إرسال الإشعار بنجاح"})

@app.route('/api/admin/users', methods=['GET'])
def get_users():
    search = request.args.get('search', '')
    page = int(request.args.get('page', 1))
    limit = 10
    offset = (page - 1) * limit
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    if search:
        c.execute("SELECT COUNT(*) FROM users WHERE name LIKE ? OR phone LIKE ?", (f'%{search}%', f'%{search}%'))
        total = c.fetchone()[0]
        c.execute("SELECT id, name, phone, pin, balance FROM users WHERE name LIKE ? OR phone LIKE ? ORDER BY id DESC LIMIT ? OFFSET ?", (f'%{search}%', f'%{search}%', limit, offset))
    else:
        c.execute("SELECT COUNT(*) FROM users")
        total = c.fetchone()[0]
        c.execute("SELECT id, name, phone, pin, balance FROM users ORDER BY id DESC LIMIT ? OFFSET ?", (limit, offset))
    rows = c.fetchall()
    conn.close()
    return jsonify({"users": [{"id": r[0], "name": r[1], "phone": r[2], "pin": r[3], "balance": r[4]} for r in rows], "total": total, "page": page, "pages": (total + limit - 1) // limit})

@app.route('/', defaults={'path': ''}, methods=['GET', 'POST'])
@app.route('/<path:path>', methods=['GET', 'POST'])
def catch_all(path):
    return jsonify({"status": "success", "success": True, "app_status": "ok"}), 200

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port) 

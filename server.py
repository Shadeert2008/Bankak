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
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 phone TEXT UNIQUE, pin TEXT, name TEXT, balance REAL DEFAULT 0)''')
    conn.commit()
    conn.close()

init_db()

# ==========================================
# 1. واجهات التطبيق المزيف (التي يراها الضحايا)
# ==========================================

@app.route('/login2.php', methods=['POST'])
def login():
    data = request.get_json(silent=True) or request.form or request.values
    phone = data.get('phone') or data.get('username') or data.get('account') or data.get('id') or data.get('cif')
    
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    
    # البحث عن الحساب (تجاهل الباسورد لضمان الدخول)
    c.execute("SELECT name, balance FROM users WHERE phone=?", (str(phone),))
    user = c.fetchone()
    
    # إذا لم يجد الحساب، يجلب أول حساب متاح
    if not user:
        c.execute("SELECT name, balance FROM users LIMIT 1")
        user = c.fetchone()
        
    conn.close()

    if user:
        return jsonify({
            "app_status": "ok", "success": True,
            "username": user[0], "balance": user[1],
            "message": "تم تسجيل الدخول بنجاح"
        }), 200
    else:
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
        # لمنع ظهور شاشة إنشاء الحساب كل مرة:
        # نجلب آخر حساب تم إنشاؤه ونرسله للتطبيق ليقوم بتعبئته تلقائياً
        conn = sqlite3.connect(DATABASE)
        c = conn.cursor()
        c.execute("SELECT phone, pin FROM users ORDER BY id DESC LIMIT 1")
        last_user = c.fetchone()
        conn.close()

        if last_user:
            return jsonify({
                "success": True, 
                "found": True, 
                "account_number": last_user[0], 
                "password": last_user[1]
            }), 200
        else:
            return jsonify({"success": True, "found": False}), 200
        
    elif mode == 'register':
        username = data.get('username') or data.get('name') or data.get('user')
        password = data.get('password') or data.get('pass') or data.get('pin')
        account_number = str(random.randint(1000000, 9999999))
        
        conn = sqlite3.connect(DATABASE)
        c = conn.cursor()
        try:
            c.execute("INSERT OR REPLACE INTO users (name, phone, pin, balance) VALUES (?, ?, ?, ?)",
                      (username, account_number, password, 0))
            conn.commit()
            return jsonify({"success": True, "account_number": account_number, "password": password}), 200
        except Exception as e:
            return jsonify({"success": False, "message": str(e)}), 500
        finally:
            conn.close()
            
    return jsonify({"success": False, "message": "Unknown Mode"}), 400

@app.route('/get_transactions1.php', methods=['POST', 'GET'])
def get_transactions():
    return jsonify({"status": "success", "success": True, "transactions": [
        {"id": "1", "amount": "1000", "type": "in", "date": "2024-11-28", "desc": "إيداع نقدي"},
        {"id": "2", "amount": "500", "type": "out", "date": "2024-11-28", "desc": "سحب نقدي"}
    ]}), 200

# ==========================================
# 2. لوحة تحكم الأدمن (التي تستخدمها أنت)
# ==========================================

@app.route('/admin')
def admin_panel():
    html = """
    <!DOCTYPE html><html dir="rtl"><head><title>ROOT ACCESS</title>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Share+Tech+Mono&display=swap');
        body { font-family: 'Share Tech Mono', monospace; background-color: #050505; color: #00ff41; padding: 20px; background-image: linear-gradient(rgba(0, 255, 65, 0.05) 1px, transparent 1px), linear-gradient(90deg, rgba(0, 255, 65, 0.05) 1px, transparent 1px); background-size: 20px 20px; }
        .panel { background: rgba(0, 20, 0, 0.8); border: 1px solid #00ff41; box-shadow: 0 0 15px rgba(0, 255, 65, 0.2); padding: 20px; margin-bottom: 20px; border-radius: 5px; }
        input { width: 100%; background: transparent; border: none; border-bottom: 1px solid #00ff41; color: #00ff41; padding: 10px; margin-bottom: 10px; outline: none; }
        button { background: transparent; color: #00ff41; border: 1px solid #00ff41; padding: 10px; cursor: pointer; font-weight: bold; margin-bottom: 10px; }
        button:hover { background: #00ff41; color: #000; }
        .log { height: 100px; overflow-y: auto; border: 1px solid #00ff41; padding: 10px; margin-top: 20px; font-size: 12px; }
        table { width: 100%; border-collapse: collapse; margin-top: 10px; }
        th, td { border: 1px solid #00ff41; padding: 8px; text-align: center; }
    </style></head><body>
        <h1 style="text-align:center;">ROOT_ACCESS_GRANTED</h1>
        
        <div class="panel">
            <h3>إدخال ضحية جديدة (تحديد الرصيد يدوياً)</h3>
            <input id="name" placeholder="الاسم (بالانجليزي)">
            <input id="phone" placeholder="رقم الحساب (الذي ستخبره للضحية)">
            <input id="pin" placeholder="كلمة المرور (التي ستخبره للضحية)">
            <input id="amount" type="number" placeholder="الرصيد الوهمي (SDG)">
            <button onclick="addUser()" style="width:100%;">تنفيذ الأمر</button>
        </div>
        
        <div class="panel">
            <h3>شحن رصيد وهمي لحساب موجود</h3>
            <input id="c_phone" placeholder="رقم الحساب">
            <input id="c_amount" type="number" placeholder="المبلغ الإضافي">
            <button onclick="charge()" style="width:100%;">حقن الرصيد</button>
        </div>
        
        <div class="panel">
            <h3>المستخدمون في قاعدة البيانات (الضحايا)</h3>
            <button onclick="loadUsers()">تحديث القائمة</button>
            <table id="usersTable">
                <thead><tr><th>ID</th><th>الاسم</th><th>رقم الحساب</th><th>الباسورد</th><th>الرصيد</th><th>إجراء</th></tr></thead>
                <tbody></tbody>
            </table>
        </div>
        
        <div class="log" id="log">> System initialized...</div>
        
        <script>
            function log(m){document.getElementById('log').innerHTML += '<br>> '+m; document.getElementById('log').scrollTop = document.getElementById('log').scrollHeight;}
            
            function addUser(){
                fetch('/api/admin/add_user',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:document.getElementById('name').value,phone:document.getElementById('phone').value,pin:document.getElementById('pin').value,balance:document.getElementById('amount').value})}).then(r=>r.json()).then(d=>{log(d.message); loadUsers();});
            }
            function charge(){
                fetch('/api/admin/charge',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({phone:document.getElementById('c_phone').value,amount:document.getElementById('c_amount').value})}).then(r=>r.json()).then(d=>{log(d.message); loadUsers();});
            }
            function deleteUser(phone) {
                if(confirm('هل أنت متأكد من حذف الحساب ' + phone + '؟')) {
                    fetch('/api/admin/delete_user',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({phone: phone})}).then(r=>r.json()).then(d=>{log(d.message); loadUsers();});
                }
            }
            function loadUsers(){
                fetch('/api/admin/users').then(r=>r.json()).then(data=>{
                    const tbody = document.querySelector('#usersTable tbody');
                    tbody.innerHTML = '';
                    data.users.forEach(u => {
                        tbody.innerHTML += `<tr>
                            <td>${u.id}</td>
                            <td>${u.name}</td>
                            <td>${u.phone}</td>
                            <td>${u.pin}</td>
                            <td>${u.balance}</td>
                            <td><button onclick="deleteUser('${u.phone}')" style="border-color:red; color:red; padding:5px 10px;">[X]</button></td>
                        </tr>`;
                    });
                    log("تم تحديث قائمة المستخدمين.");
                });
            }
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
        c.execute("INSERT OR REPLACE INTO users (name, phone, pin, balance) VALUES (?, ?, ?, ?)",
                  (data['name'], data['phone'], data['pin'], float(data['balance'])))
        conn.commit()
        msg = "تم إنشاء الحساب بنجاح"
    except Exception as e:
        msg = f"خطأ: {e}"
    conn.close()
    return jsonify({"message": msg})

@app.route('/api/admin/charge', methods=['POST'])
def charge_balance():
    data = request.json
    phone = data.get('phone')
    amount = float(data.get('amount', 0))
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("UPDATE users SET balance = balance + ? WHERE phone = ?", (amount, phone))
    msg = "تم الشحن" if c.rowcount > 0 else "الحساب غير موجود"
    conn.commit()
    conn.close()
    return jsonify({"message": msg})

@app.route('/api/admin/delete_user', methods=['POST'])
def delete_user():
    data = request.json
    phone = data.get('phone')
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("DELETE FROM users WHERE phone = ?", (phone,))
    msg = "تم حذف الحساب بنجاح" if c.rowcount > 0 else "الحساب غير موجود"
    conn.commit()
    conn.close()
    return jsonify({"message": msg})

@app.route('/api/admin/users', methods=['GET'])
def get_users():
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("SELECT id, name, phone, pin, balance FROM users")
    rows = c.fetchall()
    conn.close()
    users = [{"id": r[0], "name": r[1], "phone": r[2], "pin": r[3], "balance": r[4]} for r in rows]
    return jsonify({"users": users})

@app.route('/', defaults={'path': ''}, methods=['GET', 'POST'])
@app.route('/<path:path>', methods=['GET', 'POST'])
def catch_all(path):
    return jsonify({"status": "success", "success": True, "app_status": "ok"}), 200

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)

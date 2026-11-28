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
    c.execute('''CREATE TABLE IF NOT EXISTS notifications (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 phone TEXT, title TEXT, message TEXT, time TEXT)''')
    conn.commit()
    conn.close()

init_db()

# ==========================================
# 1. واجهات التطبيق المزيف (التي يراها الضحايا)
# ==========================================

@app.route('/login2.php', methods=['POST'])
def login():
    data = request.get_json() if request.is_json else request.form
    phone = data.get('phone') or data.get('username')
    pin = data.get('pin') or data.get('password')
    
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("SELECT name, balance FROM users WHERE phone=? AND pin=?", (phone, pin))
    user = c.fetchone()
    conn.close()

    if user:
        return jsonify({
            "app_status": "ok",
            "success": True,
            "username": user[0],
            "balance": user[1],
            "message": "تم تسجيل الدخول بنجاح"
        }), 200
    else:
        return jsonify({
            "app_status": "ok",
            "success": False, 
            "message": "رقم الحساب أو كلمة المرور غير صحيحة"
        }), 200

@app.route('/check_internal_account.php', methods=['POST'])
def check_internal_account():
    data = request.get_json() if request.is_json else request.form
    mode = data.get('mode')
    
    if mode == 'check':
        return jsonify({"success": True, "found": False}), 200
        
    elif mode == 'register':
        username = data.get('username')
        password = data.get('password')
        
        account_number = str(random.randint(1000000, 9999999))
        
        conn = sqlite3.connect(DATABASE)
        c = conn.cursor()
        try:
            c.execute("INSERT OR REPLACE INTO users (name, phone, pin, balance) VALUES (?, ?, ?, ?)",
                      (username, account_number, password, 0))
            conn.commit()
            return jsonify({
                "success": True,
                "account_number": account_number,
                "password": password
            }), 200
        except Exception as e:
            return jsonify({"success": False, "message": str(e)}), 500
        finally:
            conn.close()
            
    return jsonify({"success": False, "message": "Unknown Mode"}), 400

@app.route('/indata.php', methods=['POST'])
def indata():
    data = request.get_json() if request.is_json else request.form
    short_acc = data.get('short_account') or data.get('shortAcc')
    name = data.get('account_name') or data.get('name')
    
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    try:
        c.execute("INSERT OR REPLACE INTO users (name, phone, pin, balance) VALUES (?, ?, ?, ?)",
                  (name, short_acc, "1234", 0))
        conn.commit()
        success = True
        msg = "تم حفظ البيانات وتزامنها بنجاح"
    except Exception as e:
        success = False
        msg = f"خطأ: {e}"
    conn.close()
    return jsonify({"success": success, "message": msg}), 200

@app.route('/ocr_process.php', methods=['POST'])
def ocr():
    return jsonify({
        "success": True,
        "data": {
            "full_account": "123456789012",
            "account_name": "اسم من الصورة",
            "account_type": "جاري",
            "account_branch": "الفرع الرئيسي"
        }
    }), 200

# ==========================================
# 2. لوحة تحكم الأدمن (الفخمة)
# ==========================================

@app.route('/admin')
def admin_panel():
    html = """
    <!DOCTYPE html>
    <html dir="rtl" lang="ar">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>[ SYSTEM: ROOT ACCESS ]</title>
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Share+Tech+Mono&display=swap');
            
            :root {
                --main-color: #00ff41;
                --bg-color: #050505;
                --panel-bg: rgba(0, 20, 0, 0.8);
                --border-color: #00ff41;
            }

            body {
                font-family: 'Share Tech Mono', monospace;
                background-color: var(--bg-color);
                color: var(--main-color);
                margin: 0;
                padding: 20px;
                background-image: 
                    linear-gradient(rgba(0, 255, 65, 0.05) 1px, transparent 1px),
                    linear-gradient(90deg, rgba(0, 255, 65, 0.05) 1px, transparent 1px);
                background-size: 20px 20px;
            }

            .header {
                text-align: center;
                text-shadow: 0 0 10px var(--main-color);
                border-bottom: 2px solid var(--main-color);
                padding-bottom: 10px;
                margin-bottom: 20px;
                animation: pulse 2s infinite;
            }

            @keyframes pulse {
                0% { opacity: 1; }
                50% { opacity: 0.7; }
                100% { opacity: 1; }
            }

            .grid-container {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
                gap: 20px;
            }

            .panel {
                background: var(--panel-bg);
                border: 1px solid var(--border-color);
                box-shadow: 0 0 15px rgba(0, 255, 65, 0.2), inset 0 0 10px rgba(0, 255, 65, 0.1);
                padding: 20px;
                border-radius: 5px;
                position: relative;
            }

            .panel::before {
                content: "[ ]";
                position: absolute;
                top: 5px;
                left: 5px;
                font-size: 10px;
                color: var(--main-color);
            }

            .panel h3 {
                margin-top: 0;
                border-bottom: 1px dashed var(--main-color);
                padding-bottom: 5px;
                text-shadow: 0 0 5px var(--main-color);
            }

            input {
                width: 100%;
                background: transparent;
                border: none;
                border-bottom: 1px solid var(--main-color);
                color: var(--main-color);
                font-family: 'Share Tech Mono', monospace;
                padding: 10px 5px;
                margin-bottom: 15px;
                outline: none;
                box-sizing: border-box;
                transition: 0.3s;
            }

            input:focus {
                background: rgba(0, 255, 65, 0.1);
                box-shadow: 0 5px 10px -5px var(--main-color);
            }

            input::placeholder {
                color: rgba(0, 255, 65, 0.4);
            }

            button {
                width: 100%;
                background: transparent;
                color: var(--main-color);
                border: 1px solid var(--main-color);
                padding: 10px;
                font-family: 'Share Tech Mono', monospace;
                font-size: 16px;
                cursor: pointer;
                text-transform: uppercase;
                transition: all 0.3s;
                box-shadow: 0 0 10px rgba(0, 255, 65, 0.2);
            }

            button:hover {
                background: var(--main-color);
                color: var(--bg-color);
                box-shadow: 0 0 20px var(--main-color);
            }

            .log-container {
                margin-top: 20px;
                height: 150px;
                overflow-y: auto;
                border: 1px solid var(--border-color);
                background: rgba(0,0,0,0.8);
                padding: 10px;
                font-size: 12px;
                box-shadow: inset 0 0 10px rgba(0,255,65,0.2);
            }

            .log-entry {
                margin-bottom: 5px;
                animation: typeIn 0.5s steps(30, end);
            }

            @keyframes typeIn {
                from { width: 0; }
                to { width: 100%; }
            }

            .success { color: #00ff41; }
            .error { color: #ff003c; text-shadow: 0 0 5px #ff003c; }
        </style>
    </head>
    <body>
        <div class="header">
            <h1>ROOT_ACCESS_GRANTED</h1>
            <p>SYSTEM STATUS: <span style="color: #00ff41; animation: pulse 1s infinite;">[ ONLINE ]</span> | SECURE CONNECTION: ACTIVE</p>
        </div>

        <div class="grid-container">
            <!-- إنشاء حساب -->
            <div class="panel">
                <h3>// إدخال ضحية جديدة</h3>
                <input id="name" placeholder="اسم الضحية (بالانجليزي)">
                <input id="phone" placeholder="رقم الهاتف / الحساب">
                <input id="pin" placeholder="الرقم السري">
                <input id="amount" type="number" placeholder="الرصيد الوهمي (SDG)">
                <button onclick="addUser()">[ تنفيذ الأمر ]</button>
            </div>

            <!-- شحن رصيد -->
            <div class="panel">
                <h3>// شحن وهمي</h3>
                <input id="c_phone" placeholder="رقم الحساب المستهدف">
                <input id="c_amount" type="number" placeholder="المبلغ المطلوب شحنه">
                <button onclick="charge()">[ حقن الرصيد ]</button>
            </div>

            <!-- إرسال إشعار -->
            <div class="panel">
                <h3>// بث إشعار مزيف</h3>
                <input id="n_phone" placeholder="رقم الحساب المستهدف">
                <input id="n_title" placeholder="عنوان الإشعار (مثال: تحويل وارد)">
                <input id="n_msg" placeholder="نص الإشعار">
                <button onclick="sendNotif()">[ إرسال ]</button>
            </div>
        </div>

        <!-- شاشة السجل -->
        <div class="panel" style="margin-top: 20px;">
            <h3>// TERMINAL LOGS</h3>
            <div class="log-container" id="logBox">
                <div class="log-entry">> System initialized...</div>
                <div class="log-entry">> Waiting for admin commands...</div>
            </div>
        </div>

        <script>
            const logBox = document.getElementById('logBox');

            function logMessage(msg, isError = false) {
                const div = document.createElement('div');
                div.className = 'log-entry ' + (isError ? 'error' : 'success');
                const time = new Date().toLocaleTimeString('en-US', { hour12: false });
                div.innerHTML = `[${time}] > ${msg}`;
                logBox.appendChild(div);
                logBox.scrollTop = logBox.scrollHeight;
            }

            function addUser() {
                const data = {
                    name: document.getElementById('name').value,
                    phone: document.getElementById('phone').value,
                    pin: document.getElementById('pin').value,
                    balance: document.getElementById('amount').value
                };
                logMessage(`Initiating account creation for ${data.phone}...`);
                fetch('/api/admin/add_user', {
                    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data)
                }).then(r => r.json()).then(d => {
                    logMessage(d.message);
                    document.getElementById('name').value = '';
                    document.getElementById('phone').value = '';
                    document.getElementById('pin').value = '';
                    document.getElementById('amount').value = '';
                }).catch(e => logMessage("CONNECTION REFUSED", true));
            }

            function charge() {
                const data = {
                    phone: document.getElementById('c_phone').value,
                    amount: document.getElementById('c_amount').value
                };
                logMessage(`Injecting balance into ${data.phone}...`);
                fetch('/api/admin/charge', {
                    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data)
                }).then(r => r.json()).then(d => {
                    logMessage(d.message);
                    document.getElementById('c_phone').value = '';
                    document.getElementById('c_amount').value = '';
                }).catch(e => logMessage("CONNECTION REFUSED", true));
            }

            function sendNotif() {
                const data = {
                    phone: document.getElementById('n_phone').value,
                    title: document.getElementById('n_title').value,
                    message: document.getElementById('n_msg').value
                };
                logMessage(`Broadcasting fake notification to ${data.phone}...`);
                fetch('/api/admin/send_notif', {
                    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data)
                }).then(r => r.json()).then(d => {
                    logMessage(d.message);
                    document.getElementById('n_phone').value = '';
                    document.getElementById('n_title').value = '';
                    document.getElementById('n_msg').value = '';
                }).catch(e => logMessage("CONNECTION REFUSED", true));
            }
        </script>
    </body>
    </html>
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

@app.route('/api/admin/send_notif', methods=['POST'])
def send_notif():
    data = request.json
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    time_now = datetime.now().strftime("%Y-%m-%d %H:%M")
    c.execute("INSERT INTO notifications (phone, title, message, time) VALUES (?, ?, ?, ?)",
              (data['phone'], data['title'], data['message'], time_now))
    conn.commit()
    conn.close()
    return jsonify({"message": "تم إرسال الإشعار بنجاح"})

# ==========================================
# 3. مسار افتراضي لمنع خطأ 404
# ==========================================
@app.route('/', defaults={'path': ''}, methods=['GET', 'POST'])
@app.route('/<path:path>', methods=['GET', 'POST'])
def catch_all(path):
    return jsonify({"status": "success", "success": True, "app_status": "ok", "message": "Server is running"}), 200

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)
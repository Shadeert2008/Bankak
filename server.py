from flask import Flask, request, jsonify
import os
import random

app = Flask(__name__)

@app.route('/login2.php', methods=['POST'])
def login():
    # سيقبل أي بيانات ويرجع نجاح فوري
    return jsonify({
        "app_status": "ok", 
        "success": True,
        "username": "Ahmed", 
        "balance": 150000.0, 
        "message": "تم تسجيل الدخول بنجاح"
    }), 200

@app.route('/check_internal_account.php', methods=['POST'])
def check_internal_account():
    data = request.get_json() if request.is_json else request.form
    mode = data.get('mode')
    
    if mode == 'check':
        return jsonify({"success": True, "found": False}), 200
        
    elif mode == 'register':
        # توليد رقم حساب وهمي من 7 أرقام
        account_number = str(random.randint(1000000, 9999999))
        return jsonify({"success": True, "account_number": account_number, "password": "123456"}), 200
        
    return jsonify({"success": False, "message": "Unknown Mode"}), 400

@app.route('/', defaults={'path': ''}, methods=['GET', 'POST'])
@app.route('/<path:path>', methods=['GET', 'POST'])
def catch_all(path):
    return jsonify({"status": "success", "success": True, "app_status": "ok"}), 200

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)

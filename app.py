from flask import Flask, jsonify, request
import aiohttp
import asyncio
import requests
import json
import os
from datetime import datetime

app = Flask(__name__)

# إعدادات التطبيق
MAX_TOKENS = 4
MAX_REQUESTS = 100  # تم تخفيض عدد الطلبات لتفادي الحظر
REQUEST_TIMEOUT = 10
JWT_API_URL = "https://zix-official-jwt.vercel.app/get"
TARGET_API_URL = "https://clientbp.ggblueshark.com/GetPlayerPersonalShow"

class TokenManager:
    @staticmethod
    def fetch_tokens():
        """جلب التوكنات من المتغيرات البيئية"""
        try:
            accounts = {
                os.getenv('4016272811'): os.getenv('7C9B67FD6A47A62C04FCD7BB68EF479168B7520A3E3F4EDA1415DCCF10F46311'),
                os.getenv('3686947614'): os.getenv('BBCB287183F61B1D6987DF3CC8F63BE5DF02497D10D61FD8A690AEA9EEC9D7C6'),
                os.getenv('3703589868'): os.getenv('D8AC9A88EC82547D2EEE5DF74A9DCA8938A6224F3135A3F79B61C4D72DC76D9F'),
                os.getenv('3230927911'): os.getenv('243D636D21A981514FA1D6660A6FF33556CEE7170E0E5F192973E4476E3D43E8')
            }
            
            valid_tokens = []
            for uid, pwd in accounts.items():
                if uid and pwd:
                    try:
                        response = requests.get(
                            f"{JWT_API_URL}?uid={uid}&password={pwd}",
                            timeout=REQUEST_TIMEOUT
                        )
                        if response.status_code == 200:
                            token = response.json().get('token')
                            if token:
                                valid_tokens.append(token)
                    except:
                        continue
            
            return valid_tokens[:MAX_TOKENS]
        except Exception as e:
            print(f"Error fetching tokens: {str(e)}")
            return []

class RequestHandler:
    @staticmethod
    async def send_single_request(session, token, uid):
        """إرسال طلب واحد"""
        try:
            headers = {
                "ReleaseVersion": "OB50",
                "X-GA": "v1 1",
                "Authorization": f"Bearer {token}",
                "User-Agent": "Mozilla/5.0"
            }
            
            # البيانات المشفرة (تعديلها حسب احتياجك)
            data = b'\x08' + uid.encode() + b'\x18\x01'
            
            async with session.post(
                TARGET_API_URL,
                headers=headers,
                data=data,
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
                ssl=False
            ) as response:
                if response.status != 200:
                    print(f"Request failed with status: {response.status}")
        except Exception as e:
            print(f"Request error: {str(e)}")

    @staticmethod
    async def send_batch_requests(tokens, uid, count):
        """إرسال مجموعة طلبات"""
        connector = aiohttp.TCPConnector(limit=20)
        async with aiohttp.ClientSession(connector=connector) as session:
            tasks = []
            for i in range(count):
                token = tokens[i % len(tokens)]
                tasks.append(RequestHandler.send_single_request(session, token, uid))
                
                # إضافة تأخير لتجنب الحظر
                if i % 20 == 0:
                    await asyncio.sleep(1)
            
            await asyncio.gather(*tasks)

@app.route('/visit')
def handle_visits():
    """معالجة طلب الزيارات"""
    try:
        uid = request.args.get('uid')
        if not uid:
            return jsonify({"error": "UID parameter is required"}), 400
        
        tokens = TokenManager.fetch_tokens()
        if not tokens:
            return jsonify({"error": "No valid tokens available"}), 500
        
        # تشغيل الطلبات في حلقة أحداث جديدة
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(
                RequestHandler.send_batch_requests(tokens, uid, MAX_REQUESTS)
            return jsonify({
                "status": "success",
                "requests_sent": MAX_REQUESTS,
                "tokens_used": len(tokens)
            }), 200
        finally:
            loop.close()
            
    except Exception as e:
        return jsonify({
            "error": "Internal server error",
            "details": str(e)
        }), 500

@app.route('/')
def home():
    """الصفحة الرئيسية"""
    return jsonify({
        "status": "running",
        "endpoints": {
            "/visit?uid=USER_ID": "Send visit requests"
        }
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
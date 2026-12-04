# web_server.py — Xxmahdi Glory API (Background Task)
import os, sys, json, asyncio, threading, time
from flask import Flask, request, jsonify
from concurrent.futures import ThreadPoolExecutor

# استيراد المحرك الأساسي
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import main3 as engine
import br_engine
import main as fast_creator

app = Flask(__name__)

# ==================== ASYNC LOOP (BACKGROUND) ====================
_loop = asyncio.new_event_loop()
asyncio.set_event_loop(_loop)

def _run_loop():
    asyncio.set_event_loop(_loop)
    _loop.run_forever()

threading.Thread(target=_run_loop, daemon=True).start()

# ==================== API ENDPOINT ====================
@app.route("/gulidglory", methods=["GET"])
def gulidglory():
    """
    رابط لإنشاء 4 حسابات ودخولهم الكلان تلقائياً.
    مثال: /gulidglory?uidclan=3105458988&server=ME
    """
    clan_id = request.args.get("uidclan")
    region = request.args.get("server", "ME").upper()

    if not clan_id:
        return jsonify({"error": "Missing 'uidclan' parameter"}), 400

    # دالة تعمل في الخلفية لتجنب تعليق المتصفح
    def _worker():
        try:
            # 1. إنشاء الحسابات
            fast_creator.VERBOSE = False
            accounts = []
            for _ in range(4):
                try:
                    res = fast_creator.create_one(region)
                    if res: accounts.append(res)
                except Exception as e:
                    print(f"[API] Create failed: {e}")
            
            if not accounts:
                print("[API] Failed to create any accounts.")
                return

            # 2. إضافة الكلان للبيانات
            for a in accounts:
                a["clan_id"] = str(clan_id)
            fast_creator.save_accounts(accounts)

            # 3. تشغيل الإعدادات (Bio, Banner, Guild Join) ثم إطلاق البوت
            async def _run():
                # إعداد البروفايلات
                print(f"[API] Setting up profiles and joining clan {clan_id}...")
                failed_join = await engine._post_create_setup(accounts, region, clan_id)
                
                # تشغيل البوتات
                for idx, a in enumerate(accounts):
                    uid, pwd = a["uid"], a["password"]
                    gid = f"api_{region}_{idx // 4 + 1}"
                    
                    engine.bot_state.account_credentials[uid] = {
                        "uid": uid, "password": pwd, "region": region,
                        "clan": clan_id, "group_id": gid,
                    }
                    engine.bot_state.register_account(
                        uid=a.get("account_id", uid), nickname=a.get("name", uid),
                        region=region, auth_uid=uid, group_id=gid, clan_id=clan_id,
                    )
                    
                    t = asyncio.create_task(br_engine.account_loop_guest(
                        uid, pwd, region_override=region, 
                        clan_override=clan_id, group_id=gid
                    ))
                    engine.bot_state.account_workers[uid] = t
                    await asyncio.sleep(0.35)
                
                print(f"[API] Successfully started {len(accounts)} bots in clan {clan_id}.")

            # إرسال المهمة إلى حلقة الأحداث
            asyncio.run_coroutine_threadsafe(_run(), _loop)

        except Exception as e:
            print(f"[API] Background worker error: {e}")

    # تشغيل الدالة في خيط منفصل فوراً
    threading.Thread(target=_worker, daemon=True).start()

    # الرد الفوري للمستخدم
    return jsonify({
        "status": "processing",
        "message": f"Creating 4 accounts for clan {clan_id} on {region} server in the background...",
        "check_logs": "Go to Render Dashboard -> Logs to see progress."
    }), 200


@app.route("/")
def index():
    return jsonify({"status": "online", "api_endpoint": "/gulidglory?uidclan=ID&server=ME"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port, threaded=True)

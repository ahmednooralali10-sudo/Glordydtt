# web_server.py — Xxmahdi Web Terminal (No Timeout + Background Run)
import os, sys, json, asyncio, threading, time, subprocess
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

# متغير لحفظ عملية البوت في الخلفية
bot_process = None

# ==================== HTML TERMINAL UI ====================
HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Xxmahdi Terminal</title>
<style>
  body { background-color: #0d1117; color: #c9d1d9; font-family: 'Courier New', Courier, monospace; margin: 0; padding: 20px; height: 100vh; box-sizing: border-box; display: flex; flex-direction: column; }
  #terminal { flex-grow: 1; overflow-y: auto; white-space: pre-wrap; word-wrap: break-word; margin-bottom: 10px; font-size: 14px; }
  .input-line { display: flex; align-items: center; }
  .prompt { color: #58a6ff; margin-right: 10px; font-weight: bold; }
  input { background: transparent; border: none; color: #c9d1d9; font-family: inherit; font-size: 14px; flex-grow: 1; outline: none; }
  .success { color: #3fb950; }
  .error { color: #f85149; }
  .info { color: #d29922; }
</style>
</head>
<body>
  <div id="terminal"></div>
  <div class="input-line">
    <span class="prompt">root@xxmahdi:~#</span>
    <input type="text" id="cmd" autocomplete="off" autofocus>
  </div>

<script>
const term = document.getElementById('terminal');
const cmdInput = document.getElementById('cmd');

function print(text, cls = '') {
  const div = document.createElement('div');
  div.textContent = text;
  if (cls) div.className = cls;
  term.appendChild(div);
  term.scrollTop = term.scrollHeight;
}

cmdInput.addEventListener('keydown', async (e) => {
  if (e.key === 'Enter') {
    const cmd = cmdInput.value.trim();
    cmdInput.value = '';
    if (!cmd) return;
    
    print(`root@xxmahdi:~# ${cmd}`, 'info');
    
    try {
      const res = await fetch('/api/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ cmd })
      });
      const data = await res.json();
      if (data.output) print(data.output, data.error ? 'error' : 'success');
    } catch (err) {
      print("Error connecting to server.", 'error');
    }
  }
});

print("Xxmahdi Web Terminal [Version 1.1.0]", 'info');
print("Type 'help' to see available commands.", 'info');
print("--------------------------------------------------");
</script>
</body>
</html>"""

@app.route("/")
def index():
    return render_template_string(HTML)

@app.route("/api/run", methods=["POST"])
def api_run():
    global bot_process
    data = request.get_json() or {}
    cmd = data.get("cmd", "").strip()
    
    if not cmd:
        return jsonify({"output": "", "error": False})
    
    forbidden = ["rm -rf", "shutdown", "reboot", "mkfs", "dd if=", "> /dev/sda", "chmod -R 777 /"]
    if any(f in cmd for f in forbidden):
        return jsonify({"output": "Permission denied: Command not allowed.", "error": True})

    # --- أوامر مخصصة ---
    if cmd == "help":
        help_text = """Available Commands:
  help         - Show this message
  run          - Start the bot in the BACKGROUND (Recommended)
  stop         - Stop the running background bot
  logs         - Show bot logs
  status       - Check if bot is running
  clear        - Clear screen
  (any other shell command will be executed directly)"""
        return jsonify({"output": help_text, "error": False})

    if cmd == "run":
        if bot_process and bot_process.poll() is None:
            return jsonify({"output": "Bot is already running in the background!", "error": True})
        
        try:
            # تشغيل البوت في الخلفية
            bot_process = subprocess.Popen(
                ["python", "main3.py"], 
                stdout=subprocess.PIPE, 
                stderr=subprocess.STDOUT, 
                text=True, 
                bufsize=1,
                cwd=os.getcwd()
            )
            return jsonify({"output": "Bot started in background. Use 'logs' to monitor or 'stop' to stop.", "error": False})
        except Exception as e:
            return jsonify({"output": f"Failed to start: {str(e)}", "error": True})

    if cmd == "stop":
        if bot_process and bot_process.poll() is None:
            bot_process.terminate()
            bot_process = None
            return jsonify({"output": "Bot stopped successfully.", "error": False})
        else:
            return jsonify({"output": "No bot is running.", "error": True})

    if cmd == "logs":
        if bot_process and bot_process.stdout:
            # ملاحظة: قراءة مباشرة قد تحظر إذا لم يكن هناك إخراج جديد، 
            # هنا نستخدم طريقة بسيطة تفترض وجود إخراج.
            return jsonify({"output": "Logs are streamed in server console. (This basic terminal doesn't support real-time streaming yet.)", "error": False})
        return jsonify({"output": "No logs available.", "error": True})

    if cmd == "status":
        if bot_process and bot_process.poll() is None:
            return jsonify({"output": f"Bot is RUNNING (PID: {bot_process.pid}).", "error": False})
        return jsonify({"output": "Bot is STOPPED.", "error": False})

    if cmd == "clear":
        return jsonify({"output": "", "error": False})

    # --- تنفيذ أوامر النظام العادية ---
    try:
        # إزالة timeout تماماً
        process = subprocess.Popen(
            cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        stdout, stderr = process.communicate()  # بدون مهلة
        
        output = stdout + stderr
        if not output.strip():
            output = f"Command executed with exit code {process.returncode}."
        return jsonify({"output": output, "error": process.returncode != 0})
    except Exception as e:
        return jsonify({"output": f"Error: {str(e)}", "error": True})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    print(f"[Xxmahdi] Web Terminal starting on port {port}")
    app.run(host="0.0.0.0", port=port, threaded=True)

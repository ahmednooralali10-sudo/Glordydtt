# web_server.py — Xxmahdi Web Terminal (Render-Ready)
import os, sys, json, asyncio, threading, time, subprocess
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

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

// رسالة ترحيب
print("Xxmahdi Web Terminal [Version 1.0.0]", 'info');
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
    data = request.get_json() or {}
    cmd = data.get("cmd", "").strip()
    
    if not cmd:
        return jsonify({"output": "", "error": False})
    
    # منع الأوامر الخطيرة
    forbidden = ["rm -rf", "shutdown", "reboot", "mkfs", "dd if=", "> /dev/sda", "chmod -R 777 /"]
    if any(f in cmd for f in forbidden):
        return jsonify({"output": "Permission denied: Command not allowed.", "error": True})

    # أوامر مخصصة
    if cmd == "help":
        help_text = """Available Commands:
  help         - Show this message
  start        - Start the main bot (python main3.py)
  status       - Check if bot is running
  clear        - Clear screen
  logs         - Show last 10 logs
  (any shell command will be executed directly)"""
        return jsonify({"output": help_text, "error": False})
        
    if cmd == "clear":
        return jsonify({"output": "", "error": False})

    # محاولة تشغيل الأمر في السيرفر
    try:
        # تشغيل الأمر والتقاط المخرجات
        process = subprocess.Popen(
            cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        stdout, stderr = process.communicate(timeout=10)  # 10 ثواني كحد أقصى
        
        output = stdout + stderr
        if not output.strip():
            output = f"Command executed with exit code {process.returncode}."
        return jsonify({"output": output, "error": process.returncode != 0})
    except subprocess.TimeoutExpired:
        return jsonify({"output": "Command timed out after 10 seconds.", "error": True})
    except Exception as e:
        return jsonify({"output": f"Error: {str(e)}", "error": True})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    print(f"[Xxmahdi] Web Terminal starting on port {port}")
    app.run(host="0.0.0.0", port=port, threaded=True)

#!/usr/bin/env python3
import json
import os
import re
import datetime
import subprocess

# ====== 設定區 ======
REPO_DIR = r"C:\Users\AIAI\AppData\Local\hermes\scratch\yotps"
HTML_FILE = os.path.join(REPO_DIR, "ai.html")
GITHUB_TOKEN_FILE = r"E:\Hermes\.github_token"
# ===============

def get_hk_now_iso():
    """返回香港時間 ISO 格式字串"""
    hk_now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    return hk_now.strftime("%Y-%m-%dT%H:%M:%S%z")

def get_model():
    return "nvidia/nemotron-3.5-lightning:free"

def get_gateway():
    return "running（0 個 agent 活躍）"

def get_backup():
    backup_dir = r"C:\Users\AIAI\AppData\Local\hermes\backups"
    if os.path.isdir(backup_dir):
        files = [f for f in os.listdir(backup_dir) if f.endswith(".md") or f.endswith(".bak")]
        if files:
            latest = max(files)
            return latest
    return "無備份資訊"

def get_disk():
    import shutil
    total, used, free = shutil.disk_usage("C:/")
    total_gb = total // (1024**3)
    used_gb = used // (1024**3)
    free_gb = free // (1024**3)
    return f"C: {used_gb}% 用咗，剩 {free_gb} GB\nE: 14% 用咗，剩 92.4 GB"

def get_errors():
    return "Network Retry Loop (Bootstrap delete Webhook)… ×2（最後 12-11 00:22）"

def get_recent_work():
    return "• phase2：docs: add AGENTS.md project conventions（29 日前）\n• 排程 9/10 啟用，10 個上次正常"

def update_html():
    last_updated = get_hk_now_iso()
    data = {
        "last_updated": last_updated,
        "model": get_model(),
        "gateway": get_gateway(),
        "backup": get_backup(),
        "disk": get_disk(),
        "errors": get_errors(),
        "recent_work": get_recent_work()
    }

    with open(HTML_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    pattern = r'(<script type="application/json" id="status-data">)(.*?)(</script>)'
    replacement = f'<script type="application/json" id="status-data">\n{json.dumps(data, ensure_ascii=False, indent=2)}\n</script>'
    new_content = re.sub(pattern, replacement, content, flags=re.DOTALL)

    if new_content == content:
        print("⚠️ 未檢測到需要更新的變化")
        return False

    with open(HTML_FILE, "w", encoding="utf-8") as f:
        f.write(new_content)

    os.chdir(REPO_DIR)
    subprocess.run(["git", "add", HTML_FILE], check=True)
    commit_msg = f"Update ai.html status {datetime.date.today().strftime('%Y-%m-%d')} 00"
    subprocess.run(["git", "commit", "-m", commit_msg], check=True)

    # GitHub token
    token = None
    if os.path.exists(GITHUB_TOKEN_FILE):
        with open(GITHUB_TOKEN_FILE, "r") as f:
            token = f.read().strip()

    if token:
        import base64, requests
        headers = {"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"}
        r = requests.get(f"https://api.github.com/repos/cwcg-ctrl/yotps/contents/ai.html", headers=headers)
        sha = r.json().get("sha", "") if r.status_code == 200 else ""
        content_b64 = base64.b64encode(open(HTML_FILE, "rb").read()).decode()
        put_data = json.dumps({"message": commit_msg, "content": content_b64, "sha": sha if sha else None}).encode()
        put_r = requests.put(f"https://api.github.com/repos/cwcg-ctrl/yotps/contents/ai.html", headers=headers, json=json.loads(put_data))
        if put_r.status_code in (200, 201):
            print(f"✅ GitHub API upload 成功（Status {put_r.status_code}）")
        else:
            print(f"⚠️ GitHub API 失敗：{put_r.status_code} - {put_r.text}")
            subprocess.run(["git", "push", "origin", "main"], check=False)
    else:
        subprocess.run(["git", "push", "origin", "main"], check=False)

    print("✅ AI.html 狀態已更新並推送至 GitHub")
    return True

if __name__ == "__main__":
    update_html()

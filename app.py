# FILE APP.PY
# DI BUAT 95% OLEH KECERDASAN BUATAN

from flask import Flask, request, render_template, redirect, url_for, session, flash, jsonify, Response, stream_with_context, send_from_directory
from flask_session import Session
from werkzeug.utils import secure_filename
from flask_sqlalchemy import SQLAlchemy
from dateutil.parser import parse
from datetime import datetime, timedelta, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from random import randint
import random
import base64
from uuid import uuid4
import logging
import requests
import sqlite3
import string
import math
from functools import wraps
from flask_apscheduler import APScheduler
from apscheduler.schedulers.background import BackgroundScheduler
from concurrent.futures import ThreadPoolExecutor, as_completed
import zipfile
import subprocess
from bs4 import BeautifulSoup

import difflib
from sqlalchemy import or_
import uuid
from collections import defaultdict
from sqlalchemy import func
from flask_caching import Cache
from hashlib import sha256
import qrcode
import time
import io

from authlib.integrations.flask_client import OAuth
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'static/konfigurasi'))

from config import EMAIL_API_TOKEN, G_CLIENT_ID, G_CLIENT_SECRET, admin_mail
from pterodactyl import create_user, create_server, PTERODACTYL_API_KEY, PTERODACTYL_URL, get_all_nodes, hapus_user_tanpa_server, get_node_stats, fetch_node_server_counts, get_all_servers, get_all_users, fetch_power_state, fetch_egg_list, delete_server
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'Kocheng'

# Konfigurasi SQLite
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///data_user.db"  # Database utama untuk User
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_BINDS"] = {
    'data_panel': 'sqlite:///data_panel.db',
    'data_refferal_user': 'sqlite:///data_refferal_user.db',
    'data_global_server': 'sqlite:///data_global_server.db',
    'data_global_limit_node': 'sqlite:///data_global_limit_node.db'
}

class Config:
    SCHEDULER_API_ENABLED = True

app.config.from_object(Config())
scheduler = APScheduler()
scheduler.init_app(app)
scheduler.start()

DEFAULT_NODES = [
    {"id": 1, "name": "Node 1", "limit_server": 35},
    {"id": 2, "name": "Node 2", "limit_server": 35},
    {"id": 3, "name": "Node 3", "limit_server": 35},
    {"id": 4, "name": "Node 4", "limit_server": 35},
    {"id": 5, "name": "Node 5", "limit_server": 35},
    {"id": 6, "name": "Node 6", "limit_server": 20},
    {"id": 7, "name": "Node 7", "limit_server": 35},
]

db = SQLAlchemy(app)
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nama = db.Column(db.String(100))
    bio = db.Column(db.String(100))
    email = db.Column(db.String(100), unique=True)
    password_hash = db.Column(db.String(128))
    is_verified = db.Column(db.Boolean, default=False)
    login_google = db.Column(db.Boolean, default=False)
    photo_url = db.Column(db.String(255))
    server = db.Column(db.Integer, default=0)
    cpu = db.Column(db.Integer, default=0)
    ram = db.Column(db.Integer, default=0)
    disk = db.Column(db.Integer, default=0)
    last_boost = db.Column(db.DateTime, nullable=True)
    last_boost_used = db.Column(db.DateTime, nullable=True)
    coin = db.Column(db.Integer, default=0)
    ram_upgrade_start = db.Column(db.DateTime, nullable=True)
    ram_upgrade_end = db.Column(db.DateTime, nullable=True)
    harian_coin = db.Column(db.Integer, default=0)
    harian_coin_tanggal = db.Column(db.Date, default=datetime.utcnow().date)
    last_login = db.Column(db.DateTime, default=datetime.utcnow)
    token = db.Column(db.String(64), unique=True, nullable=True) 
    timestamp = db.Column(db.Integer, nullable=True)
    iklan = db.Column(db.Integer, default=0)
    iklan_expiry = db.Column(db.DateTime, nullable=True)
    boostserver = db.Column(db.Integer, default=0)
    referral_code = db.Column(db.String(20), unique=True)
    referred_by = db.Column(db.String(20), nullable=True)
    milestone_3 = db.Column(db.Boolean, default=False)
    milestone_5 = db.Column(db.Boolean, default=False)
    milestone_10 = db.Column(db.Boolean, default=False)
    milestone_15 = db.Column(db.Boolean, default=False)
    milestone_20 = db.Column(db.Boolean, default=False)
    milestone_25 = db.Column(db.Boolean, default=False)
    milestone_30 = db.Column(db.Boolean, default=False)
    device_id = db.Column(db.String(255), nullable=True)
    ip_address = db.Column(db.String(50), nullable=True)
    daily_claim_day = db.Column(db.Integer, default=0)           
    daily_claim_last = db.Column(db.Date, nullable=True)         
    afk_total_coin_bulanan = db.Column(db.Integer, default=0)    
    afk_bonus_bulan = db.Column(db.String(7), nullable=True)     
    afk_bonus_50 = db.Column(db.Boolean, default=False)          
    afk_bonus_100 = db.Column(db.Boolean, default=False)         
    afk_bonus_200 = db.Column(db.Boolean, default=False)
    created_server_before = db.Column(db.Boolean, default=False)
    create_mission_rewarded = db.Column(db.Boolean, default=False)
    fingerprint = db.Column(db.String(64))
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.Text)
    is_moderator = db.Column(db.Boolean, default=False)
    is_banned = db.Column(db.Boolean, default=False)
    is_backup_mega = db.Column(db.Boolean, default=False)
    last_filename = db.Column(db.String(255))
    auto_backup_enabled = db.Column(db.Boolean, default=False)
    last_backup = db.Column(db.DateTime)
    next_backup = db.Column(db.DateTime)
    photo_google = db.Column(db.String(255), nullable=True)
    
class ServerSpec(db.Model):
    __bind_key__ = 'data_global_server'
    
    id = db.Column(db.Integer, primary_key=True)
    ram = db.Column(db.Integer, default=1000)
    cpu = db.Column(db.Integer, default=100)
    disk = db.Column(db.Integer, default=3024)

class Node(db.Model):
    __bind_key__ = 'data_global_limit_node'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50))
    limit_server = db.Column(db.Integer, default=35)

class Server(db.Model):
    __bind_key__ = 'data_panel'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    uuid = db.Column(db.String(36), unique=True, nullable=False)
    user_id = db.Column(db.Integer, nullable=False)
    server = db.Column(db.Integer, default=0)
    cpu = db.Column(db.Integer, default=0)
    ram = db.Column(db.Integer, default=0)
    disk = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    allocation_id = db.Column(db.Integer, nullable=True)
    
class ReferralActivity(db.Model):
    __bind_key__ = 'data_refferal_user'

    id = db.Column(db.Integer, primary_key=True)
    inviter_id = db.Column(db.Integer)
    invited_id = db.Column(db.Integer)
    action = db.Column(db.String(50))
    reward = db.Column(db.Integer, default=0)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
 
update_queue = []
update_logs = []
update_status = "idle"

def add_log(msg: str):
    from datetime import datetime
    global update_logs
    timestamp = datetime.now().strftime("%H:%M:%S")
    line = f"[{timestamp}] {msg}"
    update_logs.append(line)
    if len(update_logs) > 200:
        update_logs.pop(0)
    print(line)
    
def init_nodes():
    if Node.query.count() == 0:
        for n in DEFAULT_NODES:
            node = Node(id=n["id"], name=n["name"], limit_server=n["limit_server"])
            db.session.add(node)
        db.session.commit()
        print("Node default berhasil ditambahkan!")
        
def init_server_spec():
    if not ServerSpec.query.first():
        default_server = ServerSpec(ram=1000, cpu=100, disk=3024)
        db.session.add(default_server)
        db.session.commit()
        print("[INIT] ServerSpec default berhasil ditambahkan")
    else:
        print("[INIT] ServerSpec sudah ada, tidak perlu ditambahkan")
        
with app.app_context():
    db.create_all()
    init_nodes()
    init_server_spec()

# Setup logging
logging.basicConfig(level=logging.INFO)

# Konfigurasi get device & ip
def get_client_ip():
    forwarded = request.headers.get("X-Forwarded-For")
    return forwarded.split(",")[0].strip() if forwarded else request.remote_addr

def get_user_agent():
    return request.headers.get("User-Agent", "Unknown")

# Konfigurasi ambil server tidak aktif  & hapus server 
# Konfigurasi cache
_cached_node_data = None
_cached_node_time = 0
CACHE_TTL = 86400
jumlahrender = 20

def get_node_data_cached(force_refresh=False):
    global _cached_node_data, _cached_node_time

    now = time.time()
    if (not force_refresh
        and _cached_node_data is not None
        and (now - _cached_node_time < CACHE_TTL)):
        return _cached_node_data

    print(f"[CACHE] Refreshing node data @ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    _, inactive_summary = get_server_tidak_aktif(
        threshold_days=7,
        max_to_check=jumlahrender
    )

    totals = {}
    try:
        servers = get_all_servers()  # fungsi existing
        for srv in servers:
            node_id = str(srv["attributes"]["node"])
            totals[node_id] = totals.get(node_id, 0) + 1
    except Exception as e:
        print("[ERROR] Gagal ambil total server:", e)

    node_data = []
    for node_id, total in totals.items():
        inactive_info = inactive_summary.get(node_id, {})
        node_data.append({
            "id": int(node_id),
            "name": inactive_info.get("name", f"Node {node_id}"),
            "total": total,
            "inactive": inactive_info.get("inactive", 0)
        })

    for node_id, data in inactive_summary.items():
        if node_id not in totals:
            node_data.append({
                "id": int(node_id),
                "name": data["name"],
                "total": 0,
                "inactive": data["inactive"]
            })

    _cached_node_data = node_data
    _cached_node_time = now
    return node_data
    
headers_client = {
    "Authorization": f"Bearer ptlc_J4J5V9bM9eYe8bVNndNw9h59VsZkk2wgSdOuZz4vFkN",
    "Accept": "application/json"
}
HEADERS = {
    "Authorization": f"Bearer {PTERODACTYL_API_KEY}",
    "Content-Type": "application/json",
    "Accept": "application/json",
}

def update_server_build(server_id: int, allocation: int, ram: int, disk: int, cpu: int):
    """Update spesifikasi server Pterodactyl"""
    url = f"{PTERODACTYL_URL}/api/application/servers/{server_id}/build"
    payload = {
        "allocation": allocation,
        "memory": ram,
        "swap": 0,
        "disk": disk,
        "io": 500,
        "cpu": cpu,
        "threads": None,
        "feature_limits": {"databases": 5, "allocations": 5, "backups": 5}
    }
    r = requests.patch(url, headers=HEADERS, json=payload)
    return r.status_code == 200

def enqueue_spec_update(ram: int, disk: int, cpu: int, excluded_node: int = 6):
    """
    Masukkan semua server yang eligible ke dalam queue.
    Diproses bertahap oleh scheduler (10 per menit).
    """
    global update_queue, update_status
    update_queue.clear()
    update_status = "running"
    add_log("🚀 Mulai enqueue server untuk update spesifikasi...")

    url = f"{PTERODACTYL_URL}/api/application/servers"
    page = 1
    while True:
        r = requests.get(f"{url}?page={page}", headers=HEADERS)
        if r.status_code != 200:
            add_log("❌ Gagal mengambil data server dari panel")
            break

        data = r.json()
        for s in data["data"]:
            attrs = s["attributes"]
            server_id = attrs["id"]
            node_id = attrs["node"]
            allocation = attrs["allocation"]

            if node_id == excluded_node:
                continue

            server_db = Server.query.filter_by(id=server_id).first()
            if not server_db:
                continue

            user = User.query.filter_by(id=server_db.user_id).first()
            if not user:
                continue

            # Skip kalau user masih ada upgrade aktif / last_boost
            if user.ram_upgrade_start is not None or user.last_boost is not None:
                continue

            update_queue.append({
                "id": server_id,
                "allocation": allocation,
                "ram": ram,
                "disk": disk,
                "cpu": cpu
            })
            
            user.cpu = cpu
            user.ram = ram
            user.disk = disk
            db.session.commit()

        if data["meta"]["pagination"]["current_page"] >= data["meta"]["pagination"]["total_pages"]:
            break
        page += 1

    add_log(f"📌 Total {len(update_queue)} server masuk ke queue untuk diproses batch")
 
@scheduler.task("interval", minutes=1)
def process_update_queue():
    global update_queue, update_status
    if not update_queue:
        if update_status == "running":
            update_status = "done"
            add_log("🎉 Semua server selesai diproses")
        return

    batch = update_queue[:10]
    update_queue = update_queue[10:]
    add_log(f"🔄 Proses {len(batch)} server (sisa {len(update_queue)} di queue)")

    for srv in batch:
        try:
            ok = update_server_build(
                srv["id"], srv["allocation"], srv["ram"], srv["disk"], srv["cpu"]
            )
            if ok:
                add_log(f"✅ Berhasil update server {srv['id']}")
            else:
                add_log(f"❌ Gagal update server {srv['id']}")
        except Exception as e:
            add_log(f"❌ Error server {srv['id']}: {e}")
            
def get_server_status(identifier):
    url = f"{PTERODACTYL_URL}/api/client/servers/{identifier}/resources"
    res = requests.get(url, headers=headers_client)
    if res.status_code != 200:
        return None
    return res.json()["attributes"]["current_state"]

def get_server_activity(identifier, max_logs=10000):
    logs = []
    page = 1
    per_page = 50

    while len(logs) < max_logs:
        url = f"{PTERODACTYL_URL}/api/client/servers/{identifier}/activity?page={page}&per_page={per_page}"
        try:
            res = requests.get(url, headers=headers_client, timeout=10)
        except requests.exceptions.Timeout:
            print(f"[TIMEOUT] Server {identifier}")
            break

        if res.status_code != 200:
            print(f"[ERROR {res.status_code}] Server {identifier}")
            break

        data = res.json().get("data", [])
        if not data:
            break

        logs.extend(data)
        if len(data) < per_page:
            break  # Tidak ada halaman berikutnya

        page += 1

    return logs[:max_logs]  # Return hanya sampai max_logs

def get_server_tidak_aktif(threshold_days=7, max_to_check=jumlahrender):
    threshold = datetime.now(timezone.utc) - timedelta(days=threshold_days)

    try:
        servers = get_all_servers()
        users = get_all_users()
        raw_nodes = get_all_nodes()
    except Exception as e:
        print("[ERROR] Gagal ambil data panel:", e)
        return [], {}

    nodes = {str(k): v for k, v in raw_nodes.items()}
    user_map = {u["attributes"]["id"]: u["attributes"]["username"] for u in users}

    daftar = []
    node_summary = {}

    count = 0
    for srv in servers:
        try:
            attr = srv["attributes"]
            server_id = attr["id"]
            uuid = attr["uuid"]
            identifier = uuid[:8]
            server_name = attr["name"]
            user_id = attr["user"]
            node_id = str(attr["node"])

            node_name = nodes.get(node_id, f"Node {node_id}")
            username = user_map.get(user_id, f"User {user_id}")

            # Inisialisasi summary
            if node_id not in node_summary:
                node_summary[node_id] = {
                    "name": node_name,
                    "total": 0,
                    "inactive": 0
                }
            node_summary[node_id]["total"] += 1

            status = get_server_status(identifier)
            if status in ["running", "starting"]:
                continue  # Lewati server yang sedang aktif

            # Cek aktivitas log
            logs = get_server_activity(identifier)
            print(f"[DEBUG] server_name='{server_name}' logs count={len(logs)}")

            if not logs:
                updated_at = "-"
            else:
                # Ambil waktu log terakhir
                logs.sort(key=lambda l: l["attributes"]["timestamp"], reverse=True)
                last_time = parse(logs[0]["attributes"]["timestamp"])
                updated_at = last_time.strftime("%d %B %Y %H:%M:%S")
                print(f"[DEBUG]   >> latest={last_time.isoformat()}, threshold={threshold.isoformat()}")

                if last_time >= threshold:
                    print(f"[DEBUG]   >> ada aktivitas dalam 7 hari, skip {server_name}")
                    continue  # Masih aktif, jangan masuk daftar

            # Masukkan ke daftar tidak aktif
            daftar.append({
                "id": server_id,
                "uuid": identifier,
                "server_name": server_name,
                "username": username,
                "updated_at": updated_at,
                "node_ip": "-",
                "state": status,
                "node_id": node_id,
                "node_name": node_name
            })
            node_summary[node_id]["inactive"] += 1
            count += 1

            if count >= max_to_check:
                break

        except Exception as e:
            print(f"[ERROR PER SERVER] {e}")
            continue

    daftar.sort(
        key=lambda s: parse(s['updated_at']) if s['updated_at'] != "-" else datetime.min,
        reverse=True
    )

    return daftar, node_summary
    
def hapus_server_tidak_aktif(threshold_days=7, dry_run=False, selected_node_ids=None):
    output = []
    total_dihapus = 0

    inactive_servers, summary = get_server_tidak_aktif(threshold_days=threshold_days, max_to_check=jumlahrender)

    if selected_node_ids:
        selected_node_ids = set(map(str, selected_node_ids))
        inactive_servers = [s for s in inactive_servers if str(s["node_id"]) in selected_node_ids]

    processed_servers = []

    for server in inactive_servers:
        updated_at_str = server["updated_at"]
        
        if updated_at_str == "-":
            processed_servers.append({
                "server_id": server["id"],
                "server_name": server["server_name"],
                "username": server["username"],
                "node_name": server["node_name"],
                "updated_at": None
            })
            continue

        try:
            updated_at = parse(updated_at_str)
        except Exception:
            output.append(f"Gagal parsing waktu untuk server '{server['server_name']}', dilewati.")
            continue

        processed_servers.append({
            "server_id": server["id"],
            "server_name": server["server_name"],
            "username": server["username"],
            "node_name": server["node_name"],
            "updated_at": updated_at
        })

    processed_servers.sort(key=lambda s: s["updated_at"] or datetime.min)

    for server in processed_servers:
        if server["updated_at"] is None:
            output.append(f"Server '{server['server_name']}' milik {server['username']} tidak memiliki log aktivitas.")
        else:
            output.append(
                f"Server '{server['server_name']}' milik {server['username']} di {server['node_name']}, "
                f"terakhir aktif {server['updated_at'].strftime('%d %B %Y %H:%M:%S')}."
            )

        if dry_run:
            output.append("  [DRY RUN] Tidak dihapus.")
        else:
            if delete_server(server["server_id"]):
                output.append(f"  Server '{server['server_name']}' berhasil dihapus.")
                total_dihapus += 1
            else:
                output.append(f"  Gagal menghapus server '{server['server_name']}'.")

    output.append("\nRingkasan:")
    output.append(f"  Total server tidak aktif ditemukan: {len(processed_servers)}")
    output.append(f"  Total server dihapus: {total_dihapus}")
    output.append(f"  Total server tersisa: {len(processed_servers) - total_dihapus}")
    return output

# Konfigurasi clear data server user
def hapus_server_tidak_valid(simulasi=True):
    import requests
    output = []

    PANEL_URL = PTERODACTYL_URL
    headers = {
        "Authorization": f"Bearer {PTERODACTYL_API_KEY}",
        "Accept": "Application/vnd.pterodactyl.v1+json"
    }

    def ambil_id_server_dari_pterodactyl():
        semua_id = set()
        page = 1
        while True:
            res = requests.get(f"{PANEL_URL}/api/application/servers?page={page}", headers=headers)
            if res.status_code != 200:
                break
            data = res.json()
            for srv in data.get("data", []):
                semua_id.add(srv["attributes"]["id"])
            if not data.get("meta", {}).get("pagination", {}).get("links", {}).get("next"):
                break
            page += 1
        return semua_id

    # Ambil semua ID server valid dari Pterodactyl
    id_valid = ambil_id_server_dari_pterodactyl()
    servers = Server.query.all()
    total_dihapus = 0
    total_dilewatkan = 0

    for srv in servers:
        server_id = srv.id
        server_name = srv.name
        user_id = srv.user_id
        cpu, ram, disk = srv.cpu, srv.ram, srv.disk

        user = User.query.get(user_id)
        user_email = user.email if user else f"User {user_id}"

        # Skip server admin
        if user_email == admin_mail:
            output.append(f"Server '{server_name}' milik '{user_email}' dilewatkan karena merupakan admin.")
            total_dilewatkan += 1
            continue

        if server_id not in id_valid:
            output.append(f"Server '{server_name}' milik '{user_email}' (ID: {server_id}) tidak ditemukan di Pterodactyl.")

            if simulasi:
                output.append("  [DRY RUN] Tidak dihapus.")
            else:
                if user:
                    user.server = max(0, user.server - 1)
                    user.cpu = max(0, user.cpu - cpu)
                    user.ram = max(0, user.ram - ram)
                    user.disk = max(0, user.disk - disk)
                db.session.delete(srv)
                total_dihapus += 1
                output.append("Server berhasil dihapus.")
        else:
            total_dilewatkan += 1

    if not simulasi:
        db.session.commit()

    output.append("")
    output.append("Ringkasan:")
    output.append(f"  - Total server dicek: {len(servers)}")
    output.append(f"  - Server tidak valid & dihapus: {total_dihapus}")
    output.append(f"  - Server valid & dilewatkan: {total_dilewatkan}")
    return output
    
# Konfigurasi captcha
def verify_hcaptcha(token):
    secret_key = "ES_15f1b4711e9546d88d0a4371971da199"  # Ganti dengan Secret Key dari hCaptcha
    response = requests.post("https://hcaptcha.com/siteverify", data={
        'secret': secret_key,
        'response': token
    })
    result = response.json()
    return result.get("success", False)
    
# Fungsi referral code
def check_invite_milestone(user, inviter):
    total = User.query.filter_by(referred_by=inviter.referral_code).count()

    milestones = [
        (3, 20, "milestone_3"),
        (5, 50, "milestone_5"),
        (10, 100, "milestone_10"),
        (15, 150, "milestone_15"),
        (20, 210, "milestone_20"),
        (25, 300, "milestone_25"),
        (30, 500, "milestone_30"),
    ]

    for jumlah, reward, attr in milestones:
        if total >= jumlah and not getattr(inviter, attr):
            setattr(inviter, attr, True)
            inviter.coin += reward
            activity = ReferralActivity(
                inviter_id=inviter.id,
                invited_id=user.id,
                action=attr,
                reward=reward
            )
            db.session.add(inviter)
            db.session.add(activity)
            db.session.commit()
    
def log_referral_activity(user, action):
    if not user.referred_by:
        return

    inviter = User.query.filter_by(referral_code=user.referred_by).first()
    if not inviter:
        return

    existing = ReferralActivity.query.filter_by(invited_id=user.id, action=action).first()
    if existing:
        return

    reward = 0
    if action == "create_server":
        reward = 15
    elif action == "input_code":
        reward = 5
    elif action == "get_50_coin":
        reward = 20
    elif action == "get_100_coin":
        reward = 50
    elif action == "get_200_coin":
        reward = 100

    inviter.coin += reward
    db.session.add(inviter)

    activity = ReferralActivity(
        inviter_id=inviter.id,
        invited_id=user.id,
        action=action,
        reward=reward
    )
    db.session.add(activity)
    db.session.commit()

    check_invite_milestone(user, inviter)    
    
# Konfigurasi OAuth Google
oauth = OAuth(app)
google = oauth.register(
    name='google',
    client_id= G_CLIENT_ID,
    client_secret= G_CLIENT_SECRET,
    access_token_url='https://oauth2.googleapis.com/token',
    authorize_url='https://accounts.google.com/o/oauth2/v2/auth',
    api_base_url='https://www.googleapis.com/oauth2/v1/',
    client_kwargs={
        'scope': 'openid email profile',
    },
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration'
)
app.config['SESSION_TYPE'] = 'filesystem'
Session(app)

# Tentukan folder upload dan extension yang diizinkan
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
# Fungsi untuk memeriksa apakah file yang diupload valid (hanya gambar)
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
    
def get_profile_photo(user):
    if user.photo_url:
        return url_for('static', filename=user.photo_url)
    else:
        inisial = user.nama[0].upper()
        return f"https://ui-avatars.com/api/?name={inisial}&background=random&color=fff"

def send_verification_email(email_penerima, kode):
    RESEND_API_KEY = EMAIL_API_TOKEN  # Ganti dengan API Key kamu
    url = "https://api.resend.com/emails"
    headers = {
        "Authorization": f"Bearer {RESEND_API_KEY}",
        "Content-Type": "application/json"
    }

    data = {
        "from": "Kocheng App <noreply@kocheng.biz.id>",
        "to": email_penerima,  # Ganti dengan target email
        "subject": "Kode untuk proses verifikasi",
        "text": f"Kode verifikasi Anda adalah: {kode}"
    }

    response = requests.post(url, headers=headers, json=data)

    print("Status:", response.status_code)
    print("Respon:", response.text)
    

@scheduler.task('interval', id='reset_ram_task', minutes=5)
def reset_ram_task():
    print("[INFO] Running reset_ram_task")

    with app.app_context():
        users = User.query.filter(User.last_boost != None).all()
        now = datetime.utcnow()
        print(f"[INFO] Ditemukan {len(users)} user dengan boost aktif")

        for user in users:
            if not user.last_boost:
                print(f"[SKIP] User {user.email} tidak punya last_boost")
                continue

            selisih = now - user.last_boost
            print(f"[DEBUG] Cek user: {user.email} | last_boost: {user.last_boost} | selisih: {selisih}")

            if selisih > timedelta(hours=1):
                try:
                    server_data = Server.query.filter_by(user_id=user.id).first()
                    if not server_data:
                        print(f"[ERROR] Server milik {user.email} tidak ditemukan.")
                        continue

                    # Ambil allocation jika belum ada
                    if not server_data.allocation_id:
                        print(f"[INFO] Allocation belum ada untuk server {server_data.id}, ambil dari API...")
                        allocation_id = get_allocation_from_api(server_data.id)
                        if allocation_id:
                            server_data.allocation_id = allocation_id
                            db.session.commit()
                        else:
                            print(f"[ERROR] Gagal ambil allocation_id dari API untuk server {server_data.id}")
                            continue

                    print(f"[INFO] Mengembalikan RAM ke normal untuk {user.email}")
                    user.boostserver = 0
                    db.session.commit()
                    revert_ram(user, server_data, 1000)

                    user.last_boost = None
                    db.session.commit()
                    print(f"[SUCCESS] RAM berhasil di-reset dan last_boost dihapus untuk {user.email}")

                except Exception as e:
                    print(f"[ERROR] Gagal reset RAM untuk {user.email}: {e}")
            else:
                print(f"[WAIT] User {user.email} belum lewat 1 jam (baru {selisih.total_seconds() // 60} menit)")

def revert_ram(user, server_data, ramasli):
    headers = {
        "Authorization": f"Bearer {PTERODACTYL_API_KEY}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    url = f"{PTERODACTYL_URL}/api/application/servers/{server_data.id}/build"

    payload = {
        "allocation": server_data.allocation_id,
        "memory": ramasli,
        "swap": 0,
        "disk": user.disk,
        "io": 500,
        "cpu": user.cpu,
        "threads": None,
        "feature_limits": {
            "databases": 1,
            "backups": 1,
            "allocations": 1
        }
    }

    try:
        r = requests.patch(url, headers=headers, json=payload)
        r.raise_for_status()
        print(f"[INFO] PATCH sukses untuk {user.email} - server_id {server_data.id}")
        return True  # ✅ Tambahkan ini!
    except Exception as e:
        print(f"[ERROR] PATCH gagal untuk {user.email} - Status: {r.status_code} - Response: {r.text}")
        return False  # ✅ Tangani error dengan return False

def get_allocation_from_api(server_id):
    headers = {
        "Authorization": f"Bearer {PTERODACTYL_API_KEY}",
        "Accept": "application/json",
    }

    url = f"{PTERODACTYL_URL}/api/application/servers/{server_id}"

    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        data = response.json()

        # Ambil allocation pertama yang aktif
        return data["attributes"]["allocation"]
    except Exception as e:
        print(f"[ERROR] Gagal ambil allocation dari API: {e}")
        return None
        
 # Scheduler untuk reset ram upgrade ram via coin
@scheduler.task('interval', id='reset_ram_task_upgrade_ram', minutes=5)
def reset_ram_task_upgrade_ram():
    print("[INFO] Menjalankan reset_ram_task_upgrade_ram...")

    with app.app_context():
        now = datetime.utcnow()
        users = User.query.filter(User.ram_upgrade_end != None).all()
        print(f"[INFO] Ditemukan {len(users)} user yang pernah upgrade RAM")

        for user in users:
            if not user.ram_upgrade_end:
                print(f"[SKIP] User {user.email} tidak punya ram_upgrade_end")
                continue

            if now >= user.ram_upgrade_end:
                print(f"[INFO] Upgrade RAM user {user.email} sudah kadaluarsa")

                server = Server.query.filter_by(user_id=user.id).first()
                if not server:
                    print(f"[ERROR] Server milik {user.email} tidak ditemukan.")
                    continue

                if not server.allocation_id:
                    print(f"[INFO] Allocation belum ada, ambil dari API untuk server {server.id}")
                    allocation_id = get_allocation_from_api(server.id)
                    if allocation_id:
                        server.allocation_id = allocation_id
                        db.session.commit()
                    else:
                        print(f"[ERROR] Gagal ambil allocation_id untuk server {server.id}")
                        continue

                if revert_ram(user, server, 500):
                    user.ram = 500
                    user.ram_upgrade_start = None
                    user.ram_upgrade_end = None
                    db.session.commit()
                    print(f"[DONE] RAM direset dan info upgrade dibersihkan untuk {user.email}")
            else:
                sisa = user.ram_upgrade_end - now
                print(f"[WAIT] Upgrade RAM {user.email} masih aktif ({sisa})")
                
# Scheduler untuk mematikan server user yang tidak login website selama 5 hari
@scheduler.task('interval', id='shutdown_inactive_servers', hours=24)
def shutdown_inactive_servers():
    print("[INFO] Menjalankan shutdown_inactive_servers...")

    with app.app_context():
        batas = datetime.utcnow() - timedelta(days=5)
        users = User.query.filter(User.last_login != None, User.last_login < batas).all()
        print(f"[INFO] Ditemukan {len(users)} user tidak aktif > 5 hari")

        for user in users:
            servers = Server.query.filter_by(user_id=user.id).all()
            if not servers:
                print(f"[SKIP] {user.email} tidak punya server")
                continue

            for server in servers:
                try:
                    response = requests.post(
                        f"{PTERODACTYL_URL}/api/application/servers/{server.id}/power",
                        headers={
                            "Authorization": f"Bearer {PTERODACTYL_API_KEY}",
                            "Content-Type": "application/json",
                            "Accept": "application/json"
                        },
                        json={"signal": "stop"}
                    )

                    if response.status_code == 204:
                        print(f"[✓] Server {server.id} milik {user.email} dimatikan")
                    else:
                        print(f"[✗] Gagal matikan {server.id}: {response.status_code} - {response.text}")
                except Exception as e:
                    print(f"[ERROR] Gagal shutdown server {server.id} - {str(e)}")

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Pastikan user sudah login
        if 'user_id' not in session:
            return redirect(url_for('login'))
        
        # Ambil data user dari database
        user = User.query.get(session['user_id'])
        if not user:
            return redirect(url_for('login'))
        
        # Cek apakah user adalah admin atau moderator
        admin_emails = admin_mail
        
        if user.email == admin_emails:
            return f(*args, **kwargs)
        else:
            flash('Akses ditolak. Anda tidak memiliki izin untuk mengakses halaman ini.', 'error')
            return redirect(url_for('dashboard'))
    
    return decorated_function
    
def moderator_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Pastikan user sudah login
        if 'user_id' not in session:
            return redirect(url_for('login'))
        
        # Ambil data user dari database
        user = User.query.get(session['user_id'])
        if not user:
            return redirect(url_for('login'))
        
        if user.is_moderator == True:
            return f(*args, **kwargs)
        else:
            flash('Akses ditolak. Anda tidak memiliki izin untuk mengakses halaman ini.', 'error')
            return redirect(url_for('dashboard'))
    
    return decorated_function
    
    
#------ SISTEM BACKUP ------#
app_headers = {
    "Authorization": f"Bearer {PTERODACTYL_API_KEY}",
    "Accept": "application/json"
}

BACKUP_FOLDER = "backups"
os.makedirs(BACKUP_FOLDER, exist_ok=True)

def upload_to_mega(local_file, remote_folder="/Kocheng_backup/"):
    return subprocess.run(
        ["mega-put", local_file, remote_folder],
        capture_output=True, text=True
    )

def download_from_mega(remote_file, local_path):
    return subprocess.run(
        ["mega-get", remote_file, local_path],
        capture_output=True, text=True
    )
    
def get_ptero_user(email):
    url = f"{PTERODACTYL_URL}/api/application/users?filter[email]={email}"
    res = requests.get(url, headers=app_headers).json()
    if "data" not in res or res["meta"]["pagination"]["total"] == 0:
        return None
    return res["data"][0]["attributes"]

def get_servers_by_userid(user_id):
    url = f"{PTERODACTYL_URL}/api/application/users/{user_id}?include=servers"
    res = requests.get(url, headers=app_headers).json()
    if "relationships" not in res["attributes"]:
        return []
    return res["attributes"]["relationships"]["servers"]["data"]

def list_files(uuid, directory="/"):
    url = f"{PTERODACTYL_URL}/api/client/servers/{uuid}/files/list?directory={directory}"
    res = requests.get(url, headers=headers_client).json()
    return res

def ptero_download_file(uuid, path):
    url = f"{PTERODACTYL_URL}/api/client/servers/{uuid}/files/contents?file={path}"
    res = requests.get(url, headers=headers_client)
    if res.status_code == 200:
        return res.content
    return None

def add_to_zip(zipf, uuid, base_dir="/"):
    files = list_files(uuid, base_dir)
    for f in files["data"]:
        name = f["attributes"]["name"]
        is_file = f["attributes"]["is_file"]
        size = f["attributes"]["size"]
        rel_path = os.path.join(base_dir, name).replace("//", "/")

        if name == "node_modules":
            continue
        if is_file and size > 50 * 1024 * 1024:
            continue

        if is_file:
            content = ptero_download_file(uuid, rel_path)
            if content:
                zipf.writestr(rel_path.lstrip("/"), content)
        else:
            add_to_zip(zipf, uuid, rel_path)
           
def cleanup_old_backups():
    """Hapus backup yang lebih tua dari 1 hari"""
    now = time.time()
    for f in os.listdir(BACKUP_FOLDER):
        path = os.path.join(BACKUP_FOLDER, f)
        if os.path.isfile(path):
            file_age = now - os.path.getmtime(path)
            if file_age > 24 * 3600:  # lebih dari 1 hari
                os.remove(path)
                        
def backup_and_upload(user):
    p_user = get_ptero_user(user.email)
    if not p_user:
        print(f"[ERROR] User {user.email} tidak ditemukan di Pterodactyl")
        return False

    servers = get_servers_by_userid(p_user["id"])
    if not servers:
        print(f"[INFO] User {user.email} tidak punya server")
        return False

    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    backup_name = f"backup_{user.email}_{p_user['id']}.zip"
    backup_path = os.path.join(BACKUP_FOLDER, backup_name)

    with zipfile.ZipFile(backup_path, "w", zipfile.ZIP_DEFLATED) as zipf:
        for srv in servers:
            uuid = srv["attributes"]["uuid"]
            add_to_zip(zipf, uuid, "/")

    result = upload_to_mega(backup_path)
    if result.returncode == 0:
        print(f"[OK] Backup {backup_name} berhasil diupload ke Mega")

        # Update database
        user.last_backup = datetime.utcnow()
        user.next_backup = user.last_backup + timedelta(weeks=1)
        user.auto_backup_enabled = True
        db.session.commit()
    else:
        print(f"[FAILED] Upload gagal: {result.stderr}")

    cleanup_old_backups()
    return True
    
def weekly_backup():
    with app.app_context():   # ✅ Tambahkan context Flask
        users = User.query.filter_by(auto_backup_enabled=True).all()
        for user in users:
            print(f"[INFO] Cek auto backup untuk {user.email}")

            try:
                p_user = get_ptero_user(user.email)
                if not p_user:
                    print(f"[SKIP] {user.email} tidak ada di Pterodactyl. Auto backup dimatikan.")
                    user.auto_backup_enabled = False
                    db.session.commit()
                    continue

                servers = get_servers_by_userid(p_user["id"])
                if not servers:
                    print(f"[SKIP] {user.email} tidak punya server. Auto backup dimatikan.")
                    user.auto_backup_enabled = False
                    db.session.commit()
                    continue

                has_files = False
                for srv in servers:
                    uuid = srv["attributes"]["uuid"]
                    files = list_files(uuid, "/")

                    if files and files.get("data"):
                        has_files = True
                        break

                if not has_files:
                    print(f"[SKIP] Server {user.email} kosong. Auto backup dimatikan.")
                    user.auto_backup_enabled = False
                    db.session.commit()
                    continue

                # ✅ Jalankan backup
                print(f"[INFO] Backup otomatis dijalankan untuk {user.email}")
                backup_and_upload(user)

                user.last_backup = datetime.utcnow()
                user.next_backup = user.last_backup + timedelta(weeks=1)
                db.session.commit()

            except Exception as e:
                print(f"[ERROR] Gagal backup {user.email}: {e}")
                user.auto_backup_enabled = False
                db.session.commit()

            time.sleep(60)

scheduler_auto_backup = BackgroundScheduler()

# Jalan tiap minggu (Minggu jam 03:00 pagi)
scheduler_auto_backup.add_job(weekly_backup, "cron", day_of_week="sun", hour=3, minute=0)
scheduler_auto_backup.start()

#------ SISITEM ARTICLE ------#
# Path to article templates
ARTICLE_DIR = os.path.join(app.template_folder, "Main-Article")

def get_articles():
    """Scan articles and extract metadata (title + description + category + date)."""
    articles = {}
    for file in os.listdir(ARTICLE_DIR):
        if file.endswith(".html"):
            slug = file.replace(".html", "")
            file_path = os.path.join(ARTICLE_DIR, file)

            # Baca dengan ignore error biar aman
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                soup = BeautifulSoup(f, "html.parser")

                # Title
                title = soup.title.string if soup.title else slug.replace("-", " ").title()

                # Description
                description_tag = soup.find("meta", attrs={"name": "description"})
                description = description_tag["content"] if description_tag else "No description available."

                # Category
                category_tag = soup.find("meta", attrs={"name": "category"})
                categories = category_tag["content"].lower() if category_tag else "general"

                # Date
                date_tag = soup.find("meta", attrs={"name": "date"})
                if date_tag:
                    try:
                        date = datetime.strptime(date_tag["content"], "%Y-%m-%d")
                    except ValueError:
                        date = datetime.min
                else:
                    date = datetime.min

            articles[slug] = {
                "file": file,
                "title": title.strip(),
                "description": description.strip(),
                "categories": categories.strip(),
                "date": date
            }

    # Sort by date (newest first)
    articles = dict(sorted(articles.items(), key=lambda x: x[1]["date"], reverse=True))
    return articles
    
#------ SISTEM UPDATE LAST LOGIN ------#
@app.before_request
def update_last_login():
    user_email = session.get("email")
    if not user_email:
        return

    user = User.query.filter_by(email=user_email).first()
    if user:
        user.last_login = datetime.utcnow()
        db.session.commit()
#------ IKLAN ------#
def aktifkan_iklan(user):
    user.iklan = 1
    user.iklan_expiry = datetime.utcnow() + timedelta(hours=1)
    db.session.commit()
    
def cek_iklan_kedaluwarsa(user):
    if user.iklan == 1 and user.iklan_expiry:
        if datetime.utcnow() > user.iklan_expiry:
            user.iklan = 0
            user.iklan_expiry = None
            db.session.commit()
            
@app.route("/iklan-selesai")
def iklan_selesai():
    if not session.get("user_id"):
        flash("Please login first to complete the ad.", "error")
        return redirect("/login")

    if request.args.get("done") != "yes":
        flash("The ad is not finished yet.", "error")
        return redirect("/dashboard")

    user = User.query.get(session["user_id"])
    if not user:
        flash("User not found.", "error")
        return redirect("/login")

    email = user.email
    ts = int(datetime.utcnow().timestamp())
    secret = "ganti_secretmu"
    raw = f"{email}:{secret}:{ts}"
    token = sha256(raw.encode()).hexdigest()

    aktifkan_iklan(user)
    session["sudah_buka_create"] = True
    return redirect(f"/panel/create?email={email}&token={token}&ts={ts}")
#------ HALAMAN DASHBOARD UTAMA------#
@app.route("/")
def awal():
    if 'user_id' in session:
        return redirect('/dashboard')
    server = ServerSpec.query.get(1)  
    return render_template('Main-Page/landing-page.html', panel_cpu=server.cpu, panel_ram=server.ram, panel_disk=server.disk)
    
@app.route("/login")
def halaman_login():
    return render_template('Main-Page/login-page.html')
    
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect('/')
     
    user = User.query.get(session['user_id'])
         
    if user.is_banned == True:
            return redirect('/login/email?banned=success')
   
    now = datetime.utcnow()
    last_login = user.last_login or now
    batas_shutdown = last_login + timedelta(days=5)
    sisa_hari = (batas_shutdown - now).days

    cek_iklan_kedaluwarsa(user)

    try:
        # Ambil fingerprint dari cookie (kalau ada)
        fingerprint = request.cookies.get("fingerprint")
        ip = get_client_ip()
        agent = get_user_agent()

        # Simpan fingerprint kalau belum pernah disimpan
        if fingerprint and not user.fingerprint:
            user.fingerprint = fingerprint

        # Simpan IP dan User-Agent kalau belum pernah disimpan
        if not user.ip_address:
            user.ip_address = ip
        if not user.user_agent:
            user.user_agent = agent

        db.session.commit()

        # Cek apakah kombinasi fingerprint/IP + UA sudah pernah digunakan oleh user lain yang sudah punya server
        blokir_create = False
        if fingerprint:
            blokir_create = User.query.filter(
                User.id != user.id,
                User.fingerprint == fingerprint,
                User.server == 1
            ).first() is not None
        else:
            blokir_create = User.query.filter(
                User.id != user.id,
                User.ip_address == ip,
                User.user_agent == agent,
                User.server == 1
            ).first() is not None

        photo = get_profile_photo(user)
        server = ServerSpec.query.get(1)  
        return render_template(
            'Main-Page/dashboard.html',
            user=user,
            photo=photo,
            admin_mail=admin_mail,
            panel_cpu=server.cpu,
            panel_ram=server.ram,
            panel_disk=server.disk,
            last_login=last_login,
            sisa_login_hari=sisa_hari,
            blokir_create=blokir_create
        )
    except Exception as e:
        logging.error(f"Error bg: {str(e)}")
        session.pop('user_id', None)
        return redirect('/')
#------ PROFILE AREA ------#

@app.route('/profil')
def profil():
    user_id = session.get('user_id')
    if not user_id:
        return redirect('/')

    user = User.query.get(user_id)
    if not user:
        return "User tidak ditemukan", 404

    photo = get_profile_photo(user)
    return render_template('Main-Page/profile.html', user=user, photo=photo)

@app.route('/profil/edit-profil', methods=['GET', 'POST'])
def edit_profil():
    user_id = session.get('user_id')
    if not user_id:
        return redirect('/')

    user = User.query.get(user_id)
    if not user:
        return "User not found", 404

    message = None

    if request.method == 'POST':
        nama = request.form.get('nama', '').strip()
        bio = request.form.get('bio', '').strip()
        password = request.form.get('password_hash', '').strip()
        password_ip_page = request.form.get('password_ip_page', '').strip()
        new_email = request.form.get('email', '').strip()

        if not nama or not bio or not new_email:
            message = "Name, bio, and email are required.."
            return render_template('Main-Page/edit_profile.html', user=user, message=message)

        # Proses jika email berbeda
        if new_email != user.email:
            existing_user = User.query.filter(User.email == new_email, User.id != user.id).first()
            if existing_user:
                message = "This email is already in use by another account!"
                return render_template('Main-Page/edit_profile.html', user=user, message=message)

            if not user.login_google:
                otp_kode = str(randint(100000, 999999))
                pending = {
                    'nama': nama,
                    'bio': bio,
                    'password_hash': password,
                    'password_ip_page': password_ip_page,
                    'new_email': new_email,
                    'otp': otp_kode
                }

                if 'photo' in request.files:
                    file = request.files['photo']
                    if file and allowed_file(file.filename):
                        filename = secure_filename(file.filename)
                        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                        file.save(file_path)
                        pending['photo_url'] = f'uploads/{filename}'

                session['pending_update'] = pending
                session['terakhir_kirim_kode_mail'] = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
                send_verification_email(new_email, otp_kode)

                flash('The OTP code has been sent to your new email..')
                return redirect(url_for('verifikasi_edit_email'))

        # Jika tidak mengubah email atau user Google
        user.nama = nama
        user.bio = bio

        if not user.login_google and new_email == user.email:
            user.email = new_email

        if password:
            user.password_hash = generate_password_hash(password)

        if password_ip_page:
            user.password_ip_page = password_ip_page

        if 'photo' in request.files:
            file = request.files['photo']
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(file_path)
                user.photo_url = f'uploads/{filename}'

        db.session.commit()
        return redirect('/profil?ubah=success')

    return render_template('Main-Page/edit_profile.html', user=user, message=message)
        
@app.route('/profil/verifikasi/new-email', methods=['GET', 'POST'])
def verifikasi_edit_email():
    user_id = session.get('user_id')
    if not user_id:
        return redirect('/')

    pending = session.get('pending_update')
    if not pending:
        return redirect('/profil/edit-profil')

    if request.method == 'POST':
        input_kode = request.form.get('kode', '').strip()
        if input_kode == pending.get('otp'):
            user = User.query.get(user_id)
            if not user:
                return "User tidak ditemukan", 404

            user.nama = pending.get('nama', '')
            user.bio = pending.get('bio', '')
            user.email = pending.get('new_email', '')

            pw = pending.get('password_hash', '')
            if pw:
                user.password_hash = generate_password_hash(pw)

            if 'photo_url' in pending:
                user.photo_url = pending['photo_url']

            db.session.commit()
            session.pop('pending_update', None)
            return redirect('/profil?ubahmail=success')
        else:
            flash("Incorrect verification code. Please try again.", "warning")

    return render_template('Login-Daftar-Page/verifikasi-ubah-mail.html')

@app.route('/profil/verifikasi/new-code', methods=['POST'])
def kirim_ulang_mail_code():
    pending = session.get('pending_update')
    if not pending or 'new_email' not in pending:
        return redirect('/profil/edit-profil')

    now = datetime.utcnow()
    terakhir_kirim_new = session.get('terakhir_kirim_kode_mail')

    if terakhir_kirim_new:
        terakhir_kirim_dt = datetime.strptime(terakhir_kirim_new, "%Y-%m-%d %H:%M:%S")
        if now < terakhir_kirim_dt + timedelta(seconds=60):
            flash("Please wait a moment before resending the code.")
            return redirect('/profil/verifikasi/new-email')

    # Kirim ulang kode
    kode_baru = str(randint(100000, 999999))
    pending['otp'] = kode_baru
    session['pending_update'] = pending
    session['terakhir_kirim_kode_mail'] = now.strftime("%Y-%m-%d %H:%M:%S")
    send_verification_email(pending['new_email'], kode_baru)

    flash("A new verification code has been sent.")
    return redirect('/profil/verifikasi/new-email')

    
#------ REGISTRASI AREA ------#
@app.route('/daftar/email', methods=['GET', 'POST'])
def register():
    referral_arg = request.args.get('referral', '').strip().upper() 

    if request.method == 'POST':
        nama = request.form['nama']
        email = request.form['email']
        password = request.form['password']
        referral_code = request.form.get('referral_code', '').strip().upper()
        device_id = request.form.get('device_id', '').strip()
        ip_address = request.remote_addr

        if User.query.filter_by(email=email).first():
            return render_template("Login-Daftar-Page/register.html", message="Email is already registered!", referral_code=referral_code)

        if referral_code:
            inviter = User.query.filter_by(referral_code=referral_code).first()
            if not inviter:
                return render_template("Login-Daftar-Page/register.html", message="Referral code not found!", referral_code=referral_code)

            if inviter.email == email:
                return render_template("Login-Daftar-Page/register.html", message="Can't use own referral!", referral_code=referral_code)

            existing = User.query.filter(
                (User.ip_address == ip_address) | (User.device_id == device_id),
                User.referred_by.isnot(None)
            ).first()

            if existing:
                return render_template("Login-Daftar-Page/register.html", message="Referral from this IP/device is already in use!", referral_code=referral_code)

            session['pending_referral'] = referral_code

        session['pending_nama'] = nama
        session['pending_email'] = email
        session['pending_password'] = generate_password_hash(password)
        session['pending_device_id'] = device_id
        session['pending_ip'] = ip_address

        kode = str(randint(100000, 999999))
        session['kode_verifikasi'] = kode
        session['email_verifikasi'] = email

        send_verification_email(email, kode)
        return redirect('/daftar/email/verifikasi')

    return render_template('Login-Daftar-Page/register.html', referral_code=referral_arg)

@app.route('/login/email', methods=['GET', 'POST'])
def login2():
    message = None

    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = User.query.filter_by(email=email).first()

        if user:
            if user.password_hash:
                if check_password_hash(user.password_hash, password):
                    session['user_id'] = user.id

                    if not user.is_verified:
                        # Kirim kode verifikasi
                        kode = str(randint(100000, 999999))
                        session['kode_verifikasi'] = kode
                        session['email_verifikasi'] = email
                        send_verification_email(email, kode)

                        return redirect('/daftar/email/verifikasi')
                    else:
                        return redirect('/dashboard?login=success')
                else:
                    message = "Wrong password!"
            else:
                message = "This account is registered through Google. Please log in using Google.."
        else:
            message = "Email not found!"

    return render_template("Login-Daftar-Page/login-email.html", message=message)

@app.route('/daftar/email/verifikasi', methods=['GET', 'POST'])
def verifikasi():
    if request.method == 'POST':
        input_kode = request.form['kode']
        if input_kode == session.get('kode_verifikasi'):
            nama = session.get('pending_nama')
            email = session.get('pending_email')
            password_hash = session.get('pending_password')
            referred_by = session.get('pending_referral')
            device_id = session.get('pending_device_id')
            ip_address = session.get('pending_ip')

            if not User.query.filter_by(email=email).first():
                referral_code = uuid.uuid4().hex[:8].upper()
                new_user = User(
                    nama=nama,
                    email=email,
                    password_hash=password_hash,
                    is_verified=True,
                    referral_code=referral_code,
                    referred_by=referred_by if referred_by else None,
                    device_id=device_id,
                    ip_address=ip_address,
                    coin=20 if referred_by else 0  # bonus koin 20 kalau referral
                )
                db.session.add(new_user)
                db.session.commit()

                session['user_id'] = new_user.id

                if referred_by:
                    log_referral_activity(new_user, "input_code")

            for key in [
                'pending_nama', 'pending_email', 'pending_password',
                'pending_referral', 'pending_device_id', 'pending_ip',
                'kode_verifikasi', 'email_verifikasi'
            ]:
                session.pop(key, None)

            return redirect('/dashboard?daftar=success')
        else:
            flash("Incorrect verification code. Please try again.", "warning")
            return redirect('/daftar/email/verifikasi')

    return render_template("Login-Daftar-Page/verifikasi.html")    
    
@app.route('/daftar/email/verifikasi/new-code', methods=['POST'])
def kirim_ulang():
    email = session.get('email_verifikasi')
    if not email:
        return redirect('/login/email')

    # Cek cooldown 60 detik
    now = datetime.utcnow()
    terakhir_kirim = session.get('terakhir_kirim_kode')  # timestamp string

    if terakhir_kirim:
        terakhir_kirim_dt = datetime.strptime(terakhir_kirim, "%Y-%m-%d %H:%M:%S")
        if now < terakhir_kirim_dt + timedelta(seconds=60):
            flash("Please wait a moment before resending the code.")
            return redirect('/daftar/email/verifikasi')

    # Lanjutkan pengiriman ulang
    kode = str(randint(100000, 999999))
    session['kode_verifikasi'] = kode
    session['terakhir_kirim_kode'] = now.strftime("%Y-%m-%d %H:%M:%S")
    send_verification_email(email, kode)

    flash("A new verification code has been sent.")
    return redirect('/daftar/email/verifikasi')
    
@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect('/login/email?logout=success')
    
@app.route('/login/google')
def login_google():
    redirect_uri = url_for('authorize_google', _external=True)
    return google.authorize_redirect(redirect_uri)

@app.route('/auth/google')
def authorize_google():
    if 'error' in request.args:
        error_description = request.args.get('error_description', 'Authorization failed or was cancelled.')
        logging.error(f"Google OAuth error: {error_description}")
        return redirect('/')

    try:
        token = google.authorize_access_token()
    except Exception as e:
        logging.error(f"Exception during Google OAuth: {str(e)}")
        return redirect(url_for('awal'))

    user_info = google.get('userinfo').json()

    email = user_info['email']
    nama = user_info.get('name', '')
    photo_google = user_info["picture"]
    referral_code = uuid.uuid4().hex[:8].upper()

    existing_user = db.session.query(User).filter_by(email=email).first()

    if not existing_user:
        new_user = User(email=email, nama=nama, photo_google=photo_google, login_google=True, referral_code=referral_code)
        db.session.add(new_user)
        db.session.commit()
        user = new_user
    else:
        user = existing_user

    session['user_id'] = user.id
    session['email'] = user.email
    session['nama'] = user.nama

    return redirect('/dashboard?login=success')
    
#------ ARTICLE AREA ------#
@app.route("/blog")
def blog():
    articles = get_articles()
    return render_template("Main-Page/blog.html", articles=articles)
    
@app.route("/privacy")
def privacy():
    return render_template("Main-Page/privacy.html")
    
@app.route("/tos")
def tos():
    return render_template("Main-Page/tos.html")
    
@app.route("/advertisingagreement")
def advertisingagreement():
    return render_template("Main-Page/ads.html")

@app.route("/blog/<slug>")
def blog_article(slug):
    articles = get_articles()
    article = articles.get(slug)
    if not article:
        abort(404)

    file_path = os.path.join(ARTICLE_DIR, article["file"])

    # Cek isi file biar tidak error decode
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            f.read()
    except Exception:
        return "File artikel rusak atau tidak bisa dibaca", 500

    # Render aman
    return render_template(f"Main-Article/{article['file']}", article=article)

#------ GET COIN AREA ------#
@app.route("/getcoin/afk")
def afk_coin_page():
    if "email" not in session:
        return redirect('/login')

    user_email = session["email"]
    user = User.query.filter_by(email=user_email).first()
    if not user:
        return redirect('/login')

    return render_template("Main-Page/afk-page.html", user=user)
    
@app.route('/getcoin/afk/earn', methods=['POST'])
def afk_earn():
    data = request.get_json()
    earned_coin = int(data.get('coin', 0))

    user_email = session.get("email")
    if not user_email:
        return jsonify({"success": False, "message": "Not logged in yet"}), 401

    user = User.query.filter_by(email=user_email).first()
    if not user:
        return jsonify({"success": False, "message": "Email not found"}), 404

    MAX_HARIAN = 200
    MAX_TOTAL = 1000
    today = datetime.utcnow().date()
    bulan_ini = datetime.utcnow().strftime("%Y-%m")

    if user.harian_coin_tanggal != today:
        user.harian_coin = 0
        user.harian_coin_tanggal = today

    if user.harian_coin >= MAX_HARIAN:
        return jsonify({"success": False, "message": "Daily limit of 200 coins has been reached"}), 403

    coin_boleh = min(earned_coin, MAX_HARIAN - user.harian_coin)
    user.coin = min(user.coin + coin_boleh, MAX_TOTAL)
    user.harian_coin += coin_boleh

    if user.afk_bonus_bulan != bulan_ini:
        user.afk_bonus_bulan = bulan_ini
        user.afk_total_coin_bulanan = 0
        user.afk_bonus_50 = False
        user.afk_bonus_100 = False
        user.afk_bonus_200 = False

    user.afk_total_coin_bulanan += coin_boleh
    bonus = 0
    bonus_text = ""

    if user.afk_total_coin_bulanan >= 200 and not user.afk_bonus_200:
        bonus = 70
        user.coin += bonus
        user.afk_bonus_200 = True
        bonus_text = "+70 bonus (AFK 200)"
    elif user.afk_total_coin_bulanan >= 100 and not user.afk_bonus_100:
        bonus = 50
        user.coin += bonus
        user.afk_bonus_100 = True
        bonus_text = "+50 bonus (AFK 100)"
    elif user.afk_total_coin_bulanan >= 50 and not user.afk_bonus_50:
        bonus = 20
        user.coin += bonus
        user.afk_bonus_50 = True
        bonus_text = "+20 bonus (AFK 50)"

    db.session.commit()

    return jsonify({
        "success": True,
        "coin_now": user.coin,
        "harian_now": user.harian_coin,
        "bulanan_afk": user.afk_total_coin_bulanan,
        "bonus": bonus,
        "bonus_text": bonus_text
    })

@app.route('/getcoin/afk/status')
def afk_status():

    email = session.get("email")
    if not email:
        return jsonify({"success": False, "message": "Not logged in yet."}), 401

    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({"success": False, "message": "User not found."}), 404

    today = datetime.utcnow().date()
    harian_coin = 0 if user.harian_coin_tanggal != today else user.harian_coin

    return jsonify({
        "success": True,
        "harian_now": harian_coin,
        "coin_now": user.coin
    })
    
@app.route("/getcoin/referral", methods=["GET", "POST"])
def referral():
    if not session.get("user_id"):
        return redirect("/login")

    user = User.query.get(session["user_id"])
    if not user:
        return redirect("/login")

    if request.method == "POST":
        if user.referred_by:
            flash("You have already entered the referral code.", "message")
            return redirect("/getcoin/referral")

        referral_code = request.form.get("referral_code", "").strip().upper()
        device_id = request.form.get("device_id")
        inviter = User.query.filter_by(referral_code=referral_code).first()

        if not inviter:
            flash("Referral code not found.", "error")
            return redirect("/getcoin/referral")

        if inviter.id == user.id:
            flash("You cannot enter your own referral code.", "error")
            return redirect("/getcoin/referral")

        user_ip = request.remote_addr
        existing = User.query.filter(
            or_(
                User.ip_address == user_ip,
                User.device_id == device_id
            ),
            User.referred_by.isnot(None),
            User.id != user.id
        ).first()

        if existing:
            flash("Referral from this IP or device is already in use.", "error")
            return redirect("/getcoin/referral")

        # ✅ Simpan ke user
        user.referred_by = referral_code
        user.ip_address = user_ip
        user.device_id = device_id
        user.coin += 20

        db.session.add(user)
        db.session.commit()

        # ✅ Catat aktivitas
        log_referral_activity(user, "input_code")

        flash("Success! You got 20 coins from referral.", "success")
        return redirect("/getcoin/referral")

    # ===================== GET ======================

    inviter = None
    if user.referred_by:
        inviter = User.query.filter_by(referral_code=user.referred_by).first()

    total_referred = ReferralActivity.query.filter_by(
        inviter_id=user.id,
        action="input_code"
    ).count()

    total_coin = db.session.query(func.sum(ReferralActivity.reward)).filter(
        ReferralActivity.inviter_id == user.id
    ).scalar() or 0

    # Ambil aktivitas referral log
    logs = ReferralActivity.query.filter_by(inviter_id=user.id).order_by(ReferralActivity.timestamp.desc()).all()
    invited_ids = list(set([log.invited_id for log in logs if log.invited_id]))
    invited_users = User.query.filter(User.id.in_(invited_ids)).all()
    invited_map = {u.id: u.nama for u in invited_users}

    # ✅ Label aksi
    action_labels = {
        "input_code": "Memasukkan kode kamu",
        "create_server": "Membuat server",
        "get_50_coin": "AFK mendapatkan 50 koin",
        "get_100_coin": "AFK mendapatkan 100 koin",
        "get_200_coin": "AFK mendapatkan 200 koin",
        "milestone_3": "Mengundang teman 3 orang",
        "milestone_5": "Mengundang teman 5 orang",
        "milestone_10": "Mengundang teman 10 orang",
        "milestone_15": "Mengundang teman 15 orang",
        "milestone_20": "Mengundang teman 20 orang",
        "milestone_25": "Mengundang teman 25 orang",
        "milestone_30": "Mengundang teman 30 orang"
    }

    # ✅ Pagination
    page = request.args.get("page", 1, type=int)
    per_page = 5

    full_activity_log = []
    for log in logs:
        full_activity_log.append({
            "username": invited_map.get(log.invited_id, "Tidak diketahui") if log.invited_id else "Sistem",
            "action": action_labels.get(log.action, log.action.replace("_", " ")),
            "reward": log.reward
        })

    total_logs = len(full_activity_log)
    total_pages = (total_logs + per_page - 1) // per_page

    start = (page - 1) * per_page
    end = start + per_page
    activity_log = full_activity_log[start:end]

    # ✅ Leaderboard fix: semua reward dihitung (bukan cuma input_code)
    referral_activities = ReferralActivity.query.all()
    summary = defaultdict(lambda: {"jumlah": 0, "coin": 0})
    for act in referral_activities:
        if act.action == "input_code":
            summary[act.inviter_id]["jumlah"] += 1  # hitung undangan
        summary[act.inviter_id]["coin"] += act.reward  # hitung total koin (termasuk milestone, dll)

    user_ids = list(summary.keys())
    users = User.query.filter(User.id.in_(user_ids)).all()
    user_map = {u.id: u for u in users}

    leaderboard = []
    for uid, data in summary.items():
        userx = user_map.get(uid)
        if userx:
            leaderboard.append({
                "nama": userx.nama,
                "email": userx.email,
                "total_undangan": data["jumlah"],
                "total_koin": data["coin"]
            })

    leaderboard = sorted(leaderboard, key=lambda x: x["total_undangan"], reverse=True)[:5]

    return render_template("Main-Page/input-refferal.html",
                           user=user,
                           inviter=inviter,
                           total_referred=total_referred,
                           total_referral_coin=total_coin,
                           leaderboard=leaderboard,
                           activity_log=activity_log,
                           total_pages=total_pages,
                           current_page=page)
                           
@app.route("/validate/referral")
def validate_referral():
    referral_code = request.args.get("code", "").strip().upper()
    device_id = request.args.get("device_id", "").strip()
    user_ip = request.remote_addr

    inviter = User.query.filter_by(referral_code=referral_code).first()
    if not inviter:
        return jsonify({"valid": False, "message": "Referral code not found."})

    # Cek apakah pengguna mencoba memasukkan kode referral miliknya sendiri
    if session.get("user_id") and session["user_id"] == inviter.id:
        return jsonify({"valid": False, "message": "You cannot enter your own referral code.."})

    # Deteksi apakah IP atau device_id sudah pernah dipakai (oleh user lain)
    existing = User.query.filter(
        (User.ip_address == user_ip) | (User.device_id == device_id),
        User.referred_by.isnot(None),
        User.id != inviter.id  # penting: pengecualian untuk user yang input kode referral sendiri
    ).first()

    if existing:
        return jsonify({"valid": False, "message": "Referral from this IP or device is already in use."})

    return jsonify({"valid": True})
    
@app.route("/getcoin/daily", methods=["POST"])
def klaim_harian():
    if not session.get("email"):
        return jsonify({"success": False, "message": "Not logged in yet"}), 401

    user = User.query.filter_by(email=session["email"]).first()
    if not user:
        return jsonify({"success": False, "message": "User not found"}), 404

    today = datetime.utcnow().date()

    if user.daily_claim_last == today:
        return jsonify({"success": False, "message": "You have claimed today."}), 400

    hari_ke = user.daily_claim_day + 1
    if hari_ke > 30:
        hari_ke = 1

    # Weighted random: 1–5 (sering), 6–10 (sedang), 11–20 (susah)
    coin_options = list(range(1, 21))
    weights = [10]*5 + [5]*5 + [1]*10
    reward = random.choices(coin_options, weights=weights)[0]

    user.coin += reward
    user.daily_claim_day = hari_ke
    user.daily_claim_last = today

    db.session.commit()

    return jsonify({
        "success": True,
        "message": f"Successful claim +{reward} coin!",
        "reward": reward
    })
    
@app.route("/getcoin/misi")
def misi():
    if not session.get("user_id"):
        return redirect("/login")
    user = User.query.get(session["user_id"])
    
    return render_template("Main-Page/misi-page.html", user=user, now=datetime.utcnow())
#------ ADMIN AREA ------#
@app.route("/admin/users/delete/<int:user_id>", methods=["POST"])
@moderator_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    flash("User berhasil dihapus.", "success")
    return redirect('/admin/list/user?delete=success')

@app.route('/admin/list/user')
@moderator_required
def admin_users():
    page        = request.args.get('page', 1, type=int)
    email_query = request.args.get('email', '').strip()

    query = User.query
    if email_query:
        query = query.filter(User.email.ilike(f"%{email_query}%"))

    users = query.order_by(User.id.desc()).paginate(page=page, per_page=10)

    return render_template(
        'Main-Page/admin-listuser.html',
        users=users,
        email_query=email_query
    )
    
@app.route('/admin/list/server')
@moderator_required
def admin_servers():
    page        = request.args.get('page', 1, type=int)
    email_query = request.args.get('email', '').strip()
    user_ids = []
    if email_query:
        user_ids = [
            u.id for u in User.query
                .filter(User.email.ilike(f"%{email_query}%"))
                .all()
        ]
        if not user_ids:
            servers = Server.query.filter(False).paginate(page=page, per_page=10)
            return render_template(
                'Main-Page/admin-listserver.html',
                servers=servers,
                panel_url=PTERODACTYL_URL,
                email_query=email_query
            )
    query = Server.query
    if user_ids:
        query = query.filter(Server.user_id.in_(user_ids))

    servers = query.order_by(Server.created_at.desc()).paginate(page=page, per_page=10)

    return render_template(
        'Main-Page/admin-listserver.html',
        servers=servers,
        panel_url=PTERODACTYL_URL,
        email_query=email_query
    )
    
@app.route('/admin/server/delete/<int:server_id>', methods=['POST'])
@moderator_required
def delete_server_web(server_id):
    server = Server.query.get_or_404(server_id)
    user = User.query.get(server.user_id)

    try:
        db.session.delete(server)
        user.server = 0
        user.cpu = 0
        user.ram = 0
        user.disk = 0
        db.session.commit()
        flash('Server berhasil dihapus.', 'success')
    except SQLAlchemyError:
        db.session.rollback()
        flash('Gagal menghapus server.', 'error')

    return redirect('/admin/list/server?delete=success')
    
@app.route('/admin/server/clear-stream')
@admin_required
def clear_stream():
    action = request.args.get("action", "hapus_server")
    dry_run = request.args.get("dry_run") == "true"
    selected_node = request.args.get("selected_node")

    def generate():
        yield f"data: 🔄 Memulai aksi: {action} (Node: {selected_node})\n\n"

        if action == "hapus_server":
            hasil = hapus_server_tidak_aktif(
                threshold_days=7,
                dry_run=dry_run,
                selected_node_ids=[selected_node] if selected_node else []
            )
            for line in hasil:
                yield f"data: {line}\n\n"

        elif action == "hapus_user":
            hasil = hapus_user_tanpa_server(dry_run)
            for line in hasil:
                yield f"data: {line}\n\n"

        elif action == "cek_server_invalid":
            hasil = hapus_server_tidak_valid(simulasi=dry_run)
            for line in hasil:
                yield f"data: {line}\n\n"

        else:
            yield "data: ⚠️ Aksi tidak dikenal.\n\n"

        yield "data: 🟢 Proses selesai.\n\n"

    return Response(stream_with_context(generate()), mimetype="text/event-stream")
    
@app.route("/admin/server/clear", methods=["GET"])
@admin_required
def page_clear():
    return render_template("Panel-Page/clean_server.html")

@app.route('/admin/get-node')
@admin_required
def get_node():
    refresh = request.args.get("refresh", "false").lower() == "true"
    query = request.args.get("q", "").strip().lower()

    data = get_node_data_cached(force_refresh=refresh)

    if query:
        # Cocokkan nama dan ID
        names = [node["name"].lower() for node in data]
        ids = [str(node["id"]).lower() for node in data]

        # Cari yang mirip dengan nama
        matches = difflib.get_close_matches(query, names, n=5, cutoff=0.3)

        # Filter data yang cocok baik dengan nama maupun ID
        data = [
            node for node in data
            if query in str(node["id"]).lower()
            or query in node["name"].lower()
            or node["name"].lower() in matches
        ]

    return jsonify(data)
    
@app.route('/admin/coin/control', methods=['GET', 'POST'])
@moderator_required
def kelola_koin():
    if request.method == 'POST':
        email = request.form.get('email')
        jumlah = int(request.form.get('jumlah', 0))
        aksi = request.form.get('aksi')

        user = User.query.filter_by(email=email).first()
        if not user:
            flash(f"User dengan email {email} tidak ditemukan.", "error")
        else:
            if aksi == 'tambah':
                user.coin += jumlah
            elif aksi == 'kurangi':
                user.coin = max(0, user.coin - jumlah)
            else:
                flash("Aksi tidak valid.", "error")
                return redirect(url_for('kelola_koin'))

            db.session.commit()
            flash(f"Koin berhasil di{'tambah' if aksi == 'tambah' else 'kurangi'} untuk {email}.", "success")

    # Query user dengan filter pencarian dan min coin
    search = request.args.get('search')
    filter_min_100 = request.args.get('filter_min_100')

    query = User.query

    if search:
        query = query.filter(User.email.ilike(f"%{search}%"))

    if filter_min_100:
        query = query.filter(User.coin >= 100)
    else:
        query = query.filter(User.coin > 0)

    users = query.order_by(User.coin.desc()).all()

    return render_template("Main-Page/coin-data.html", users=users)

@app.route("/admin/update_logs")
@admin_required
def get_update_logs():
    """API untuk mengambil log dan status update spesifikasi server"""
    return jsonify({
        "logs": update_logs,
        "status": update_status,
        "queue_length": len(update_queue)
    })

    
@app.route("/admin/setting", methods=["GET", "POST"])
@admin_required
def admin_panel():
    search_query = request.args.get("q", "")
    page = int(request.args.get("page", 1))
    per_page = 10

    query = User.query
    if search_query:
        query = query.filter(User.email.ilike(f"%{search_query}%"))

    users = query.order_by(User.id.desc()).paginate(page=page, per_page=per_page)
    server_spec = ServerSpec.query.first()
    nodes = Node.query.all()

    if request.method == "POST":
        action = request.form.get("action")
        user_id = request.form.get("user_id")
        node_id = request.form.get("node_id")

        if action == "toggle_moderator" and user_id:
            user = User.query.get(user_id)
            if user:
                user.is_moderator = not user.is_moderator
                db.session.commit()

        if action == "toggle_banned" and user_id:
            user = User.query.get(user_id)
            if user:
                user.is_banned = not user.is_banned
                db.session.commit()

        if action == "update_spec":
            ram = int(request.form.get("ram"))
            cpu = int(request.form.get("cpu"))
            disk = int(request.form.get("disk"))
            if server_spec:
                server_spec.ram = ram
                server_spec.cpu = cpu
                server_spec.disk = disk
                db.session.commit()
            # Masukkan ke queue, biar scheduler yang proses bertahap
            enqueue_spec_update(ram=ram, disk=disk, cpu=cpu, excluded_node=6)

        if action == "update_node" and node_id:
            limit = request.form.get("limit_server")
            node = Node.query.get(node_id)
            if node:
                node.limit_server = int(limit)
                db.session.commit()

        flash("Update berhasil!", "success")
        return redirect(url_for("admin_panel", q=search_query, page=page))

    return render_template("Main-Page/admin-setting.html",
                           users=users,
                           server_spec=server_spec,
                           nodes=nodes,
                           search_query=search_query)
#------ CREATE PANEL PTERODACTYL OTOMATIS AREA ------#
@app.route('/get-eggs')
def get_eggs():
    result = fetch_egg_list()
    if result is not None:
        return jsonify(result)
    else:
        return jsonify({"error": "Gagal mengambil data dari API Pterodactyl"}), 500
        
@app.route('/get-node-server-counts')
def get_node_server_counts():
    # Ambil jumlah server tiap node dari API Pterodactyl
    result = fetch_node_server_counts()  # { "1": {"name": "...", "count": 10}, ... }
    if result is None:
        return jsonify({"error": "Gagal mengambil data dari API Pterodactyl"}), 500

    # Ambil limit terbaru dari DB
    nodes = Node.query.all()
    node_limits = {str(node.id): node.limit_server for node in nodes}

    # Gabungkan result dengan limit dari DB dan tandai node 6 untuk dilewati
    for node_id, info in result.items():
        info["limit"] = node_limits.get(str(node_id), 35)  # default 35

    return jsonify(result)

 
@app.route("/panel/detail")
def detail_akun():
    email = request.args.get("email")
    username = request.args.get("username")

    if not email or not username:
        flash("Invalid account data.", "error")
        return redirect("/dashboard")

    user = User.query.filter_by(email=email).first()
    if not user:
        flash("User not found.", "error")
        return redirect("/dashboard")

    account = {
        "email": user.email,
        "username": username,
        "panel_url": f"{PTERODACTYL_URL}"
    }

    now = datetime.utcnow()

    # ======= BOOST STATUS =======
    boost_used = False                   # Untuk info 1/1
    remaining_time = 0                  # Sisa RAM aktif (1 jam)
    remaining_daily_seconds = 0         # Sisa limit harian boost

    # Cek durasi boost RAM aktif (1 jam)
    if user.last_boost and (now - user.last_boost) < timedelta(hours=1):
        remaining_time = int((user.last_boost + timedelta(hours=1) - now).total_seconds())

    # Cek limit harian (1x per 24 jam)
    if user.last_boost_used and (now - user.last_boost_used) < timedelta(hours=24):
        boost_used = True
        remaining_daily_seconds = int((user.last_boost_used + timedelta(hours=24) - now).total_seconds())
        
        # Hitung slot boost aktif saat ini
    now = datetime.utcnow()
    active_boost_count = User.query.filter(
    User.last_boost != None,
    (now - User.last_boost) < timedelta(hours=1)
     ).count()

    slot_sisa = max(0, 5 - active_boost_count)

    # Simpan email untuk dipakai saat POST boost
    session["email"] = user.email
    
    ram_upgrade_active = (
        user.ram_upgrade_start is not None and
        user.ram_upgrade_end   is not None and
        user.ram_upgrade_end > datetime.utcnow()
    )

    return render_template(
    "Panel-Page/account_details.html",
    account=account,
    boost_used=boost_used,
    remaining_time=remaining_time,
    remaining_daily_seconds=remaining_daily_seconds,
    slot_sisa=slot_sisa,
    ram_upgrade_active=ram_upgrade_active
)

@app.route("/panel/detail/noads")
def detail_akun_noads():
    email = request.args.get("email")
    username = request.args.get("username")

    if not email or not username:
        flash("Invalid account data.", "error")
        return redirect("/dashboard")

    user = User.query.filter_by(email=email).first()
    if not user:
        flash("User not found.", "error")
        return redirect("/dashboard")

    account = {
        "email": user.email,
        "username": username,
        "panel_url": f"{PTERODACTYL_URL}"
    }

    now = datetime.utcnow()

    # ======= BOOST STATUS =======
    boost_used = False                   # Untuk info 1/1
    remaining_time = 0                  # Sisa RAM aktif (1 jam)
    remaining_daily_seconds = 0         # Sisa limit harian boost

    # Cek durasi boost RAM aktif (1 jam)
    if user.last_boost and (now - user.last_boost) < timedelta(hours=1):
        remaining_time = int((user.last_boost + timedelta(hours=1) - now).total_seconds())

    # Cek limit harian (1x per 24 jam)
    if user.last_boost_used and (now - user.last_boost_used) < timedelta(hours=24):
        boost_used = True
        remaining_daily_seconds = int((user.last_boost_used + timedelta(hours=24) - now).total_seconds())
        
        # Hitung slot boost aktif saat ini
    now = datetime.utcnow()
    active_boost_count = User.query.filter(
    User.last_boost != None,
    (now - User.last_boost) < timedelta(hours=1)
     ).count()

    slot_sisa = max(0, 5 - active_boost_count)

    # Simpan email untuk dipakai saat POST boost
    session["email"] = user.email
    
    ram_upgrade_active = (
        user.ram_upgrade_start is not None and
        user.ram_upgrade_end   is not None and
        user.ram_upgrade_end > datetime.utcnow()
    )

    return render_template(
    "Panel-Page/account_details_noads.html",
    account=account,
    boost_used=boost_used,
    remaining_time=remaining_time,
    remaining_daily_seconds=remaining_daily_seconds,
    slot_sisa=slot_sisa,
    ram_upgrade_active=ram_upgrade_active
)
    
@app.route("/boost-ram", methods=["POST"])
def boost_ram():
    user_email = session.get("email")
    if not user_email:
        return jsonify({"success": False, "message": "User is not logged in."})

    user = User.query.filter_by(email=user_email).first()
    if not user:
        return jsonify({"success": False, "message": "User not found."})

    now = datetime.utcnow()

    # Cek sudah boost hari ini
    if user.last_boost_used and (now - user.last_boost_used) < timedelta(hours=24):
        return jsonify({"success": False, "message": "The boost limit is only one time per 24 hours. Please try again tomorrow.."})

    # Cek apakah sudah ada 5 user aktif boosting
    active_boosts = User.query.filter(
        User.last_boost != None,
        (now - User.last_boost) < timedelta(hours=1)
    ).count()

    if active_boosts >= 5:
        return jsonify({"success": False, "message": "Boost slot is full (5/5). Please try again later.."})

    server_data = Server.query.filter_by(user_id=user.id).first()
    if not server_data:
        return jsonify({"success": False, "message": "Server not found."})

    # Ambil allocation_id jika belum ada
    if not hasattr(server_data, "allocation_id") or not server_data.allocation_id:
        get_url = f"{PTERODACTYL_URL}/api/application/servers/{server_data.id}"
        headers_get = {
            "Authorization": f"Bearer {PTERODACTYL_API_KEY}",
            "Accept": "application/json"
        }

        try:
            res = requests.get(get_url, headers=headers_get)
            res.raise_for_status()
            allocation_id = res.json()['attributes']['allocation']
            server_data.allocation_id = allocation_id
            db.session.commit()
        except Exception as e:
            return jsonify({"success": False, "message": f"Failed to retrieve allocation_id: {e}"})

    # PATCH RAM
    patch_url = f"{PTERODACTYL_URL}/api/application/servers/{server_data.id}/build"
    headers = {
        "Authorization": f"Bearer {PTERODACTYL_API_KEY}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    payload = {
        "allocation": server_data.allocation_id,
        "memory": 1500,
        "swap": 0,
        "disk": user.disk,
        "io": 500,
        "cpu": user.cpu,
        "threads": None,
        "feature_limits": {
            "databases": 1,
            "backups": 1,
            "allocations": 1
        }
    }

    try:
        response = requests.patch(patch_url, headers=headers, json=payload)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        return jsonify({"success": False, "message": f"⚠️ RAM boost failed: {response.status_code} - {response.text}"})

    user.last_boost = now
    user.last_boost_used = now
    user.boostserver = 1
    db.session.commit()

    return jsonify({"success": True, "message": "✅ RAM successfully upgraded to 1.5 GB within 1 hour!"})

@app.route("/panel/upgrade/ram", methods=["GET"])
def upgrade_ram_page():
    user_email = session.get("email")
    if not user_email:
        return redirect("/login")

    user = User.query.filter_by(email=user_email).first()
    if not user:
        return redirect("/login")

    if user.server < 1:
        return redirect("/dashboard?noserver=success")

    ram_boost_active = user.boostserver == 1

    return render_template(
        "Panel-Page/upgrade_ram.html",
        coin=user.coin,
        ram_boost_active=ram_boost_active,
        ram_upgrade_end=user.ram_upgrade_end
    )

@app.route("/panel/upgrade/ram/start", methods=["POST"])
def upgrade_ram():
    if "email" not in session:
        return jsonify({"success": False, "message": "User is not logged in."}), 401

    user = User.query.filter_by(email=session["email"]).first()
    if not user:
        return jsonify({"success": False, "message": "User not found."}), 404

    # Cek apakah user masih dalam masa aktif upgrade RAM
    if user.ram_upgrade_end and user.ram_upgrade_end > datetime.utcnow():
        return jsonify({
            "success": False,
            "message": "You've upgraded your RAM. Wait until the previous upgrade expires.."
        }), 403

    data = request.get_json()
    ram = int(data.get("ram"))
    durasi = int(data.get("durasi"))

    if ram not in [1, 2, 3, 4, 5] or durasi not in [3, 5, 7]:
        return jsonify({"success": False, "message": "Invalid selection."}), 400

    harga_coin = {
        3: {1: 25, 2: 35, 3: 55, 4: 75, 5: 95},
        5: {1: 30, 2: 45, 3: 65, 4: 85, 5: 105},
        7: {1: 40, 2: 55, 3: 75, 4: 95, 5: 115}
    }
    harga = harga_coin[durasi][ram]

    if user.coin < harga:
        return jsonify({"success": False, "message": "Not enough coins."}), 403

    server = Server.query.filter_by(user_id=user.id).first()
    if not server:
        return jsonify({"success": False, "message": "Server not found."}), 404

    if not server.allocation_id:
        try:
            res = requests.get(
                f"{PTERODACTYL_URL}/api/application/servers/{server.id}",
                headers={"Authorization": f"Bearer {PTERODACTYL_API_KEY}", "Accept": "application/json"}
            )
            res.raise_for_status()
            server.allocation_id = res.json()['attributes']['allocation']
            db.session.commit()
        except Exception as e:
            return jsonify({"success": False, "message": f"Failed to retrieve allocation_id: {e}"}), 500

    headers = {
        "Authorization": f"Bearer {PTERODACTYL_API_KEY}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    }

    payload = {
        "allocation": server.allocation_id,
        "memory": ram * 1024,
        "swap": 0,
        "disk": user.disk,
        "io": 500,
        "cpu": user.cpu,
        "threads": None,
        "feature_limits": {
            "databases": 1,
            "backups": 1,
            "allocations": 1
        }
    }

    try:
        res = requests.patch(f"{PTERODACTYL_URL}/api/application/servers/{server.id}/build", headers=headers, json=payload)
        res.raise_for_status()
    except:
        return jsonify({"success": False, "message": "Failed to upgrade RAM to panel."})

    user.ram = ram * 1024
    user.coin -= harga
    user.ram_upgrade_start = datetime.utcnow()
    user.ram_upgrade_end = datetime.utcnow() + timedelta(days=durasi)
    db.session.commit()

    return jsonify({
    "success": True,
    "message": "Successfully upgraded RAM!",
    "coin_now": user.coin,
    "redirect_url": "/dashboard?upram=success"
})
# Route halaman form
@app.route("/panel/cek-fingerprint")
def cek_fingerprint():
    if not session.get("user_id"):
        return "", 401

    fingerprint = request.args.get("fp")
    if not fingerprint:
        return "", 400

    user = User.query.get(session["user_id"])
    if not user:
        return "", 403

    # Cek fingerprint sama, tapi digunakan oleh user lain yang sudah punya server
    existing = User.query.filter(
        User.fingerprint == fingerprint,
        User.id != user.id,
        User.server == 1
    ).first()

    if existing:
        return "PERANGKAT INI SUDAH DIGUNAKAN!", 409

    # Simpan fingerprint jika kosong
    if not user.fingerprint:
        user.fingerprint = fingerprint
        db.session.commit()

    return "", 204
    
@app.route("/panel/create", methods=["GET"])
def panel_create_get():
    if not session.get("user_id"):
        flash("Login first!", "error")
        return redirect("/login")

    user = User.query.get(session["user_id"])
    if not user:
        flash("User not found.", "error")
        return redirect("/login")

    # 🔒 Deteksi IP + user-agent
    ip = get_client_ip()
    agent = get_user_agent()

    # 🔒 Cegah jika fingerprint user saat ini cocok dengan user lain yang sudah buat server
    if user.fingerprint:
        duplikat_user = User.query.filter(
            User.id != user.id,
            User.fingerprint == user.fingerprint,
            User.server == 1
        ).first()
        if duplikat_user:
            flash("This device has already been used to create a server by another account.!", "error")
            return redirect("/dashboard")

    # 🔒 Simpan IP dan User-Agent jika belum pernah disimpan
    if not user.ip_address:
        user.ip_address = ip
    if not user.user_agent:
        user.user_agent = agent
    db.session.commit()

    if user.server == 1:
        username = user.email.split("@")[0]
        flash("You already have a server!", "has_server")
        return redirect(f"/panel/detail?email={user.email}&username={username}")

    if user.iklan == 1:
        if not user.iklan_expiry or datetime.utcnow() <= user.iklan_expiry:
            session["sudah_buka_create"] = True
            return render_template("Panel-Page/pterodactyl.html")            
        user.iklan = 0
        user.iklan_expiry = None
        db.session.commit()
 
    email = request.args.get("email")
    token = request.args.get("token")
    ts = request.args.get("ts")

    if not all([email, token, ts]):
        flash("Incomplete token link.", "error")
        return redirect("/dashboard")

    try:
        ts_int = int(ts)
    except:
        flash("Invalid timestamp.", "error")
        return redirect("/dashboard")

    secret = "ganti_secretmu"
    expected = sha256(f"{email}:{secret}:{ts}".encode()).hexdigest()
    now = int(datetime.utcnow().timestamp())

    if token != expected or abs(now - ts_int) > 60:
        flash("Token is invalid or expired.", "error")
        return redirect("/dashboard")

    session["sudah_buka_create"] = True
    return render_template("Panel-Page/pterodactyl.html")
    
@app.route("/panel/create", methods=["POST"])
def panel_create_post():
    if not session.get("user_id"):
        flash("Login First !", "error")
        return redirect("/login")

    if not session.get("sudah_buka_create"):
        flash("Invalid form access. Retry from dashboard..", "error")
        return redirect("/dashboard")

    session.pop("sudah_buka_create", None)

    user = User.query.get(session["user_id"])
    if not user:
        flash("User not found.", "error")
        return redirect("/login")

    # Sudah pernah buat server sebelumnya? Langsung redirect
    if user.server == 1:
        username = user.email.split("@")[0]
        return redirect(f"/panel/detail?email={user.email}&username={username}")

    # Verifikasi hCaptcha
    captcha_token = request.form.get("h-captcha-response")
    if not captcha_token or not verify_hcaptcha(captcha_token):
        flash("Captcha verification failed.", "error")
        return redirect("/panel/create")

    # Ambil input form
    server_name = request.form.get("server_name")
    egg_id = request.form.get("egg")
    node_id = request.form.get("node")

    if not all([server_name, egg_id, node_id]):
        flash("Incomplete data", "error")
        return redirect("/panel/create")

    # Buat user Pterodactyl
    username = user.email.split("@")[0]
    ptero_user = create_user(user.email, username)
    if not ptero_user or "id" not in ptero_user:
        flash("Failed to create user Pterodactyl.", "error")
        return redirect("/panel/create")

    # Buat server
    server = ServerSpec.query.get(1)  
    success = create_server(
        user_id=ptero_user["id"],
        name=server_name,
        egg_id=int(egg_id),
        node_id=int(node_id),
        cpu=server.cpu,
        ram=server.ram,
        disk=server.disk
    )

    if not success or "attributes" not in success:
        flash("Failed to create server.", "error")
        return redirect("/panel/create")

    # Simpan ke database
    data = success["attributes"]
    new_server = Server(
        id=data["id"],
        name=server_name,
        uuid=data["uuid"],
        user_id=user.id,
        server=1,
        cpu=server.cpu,
        ram=server.ram,
        disk=server.disk
    )
    db.session.add(new_server)

    # Update data user
    user.server = 1
    user.cpu = server.cpu
    user.ram = server.ram
    user.disk = server.disk
    user.iklan = 0
    user.iklan_expiry = None

    # Tambahkan reward misi buat server (1x seumur hidup)
    if not user.create_mission_rewarded:
        user.coin += 20
        user.create_mission_rewarded = True

    # Log referral kalau ada
    if user.referred_by:
        log_referral_activity(user, "create_server")

    db.session.commit()

    flash("Server created successfully!", "server_created")
    return redirect(f"/panel/detail?email={user.email}&username={username}")
    
@app.route("/api/getdata/<email>", methods=["GET"])
def get_data(email):
    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({"error": "User not found"}), 404

    servers = Server.query.filter_by(user_id=user.id).all()
    server_list = [{
        "uuid": s.uuid,
        "name": s.name,
        "cpu": s.cpu,
        "ram": s.ram,
        "disk": s.disk,
        "created_at": s.created_at.strftime("%Y-%m-%d %H:%M") if s.created_at else None
    } for s in servers]

    # Ambil data server pertama (jika ada)
    first_server = servers[0] if servers else None
    cpu = first_server.cpu if first_server else 0
    ram = first_server.ram if first_server else 0
    disk = first_server.disk if first_server else 0

    return jsonify({
        "id": user.id,
        "username": user.nama,
        "is_banned": user.is_banned,
        "email": user.email,
        "coins": user.coin,
        "server": user.server,
        "cpu": cpu,
        "ram": ram,
        "disk": disk,
        "servers": server_list
    }), 200
    
@app.route("/api/create_server", methods=["POST"])
def api_create_server():
    data = request.json
    email = data.get("email")
    server_name = data.get("server_name")
    egg_id = data.get("egg_id")
    node_id = data.get("node_id")

    if not all([email, server_name, egg_id, node_id]):
        return jsonify({"error": "Incomplete data"}), 400

    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({"error": "User not found"}), 404

    # kalau sudah punya server → tolak
    if user.server == 1:
        return jsonify({"error": "User already has a server"}), 400

    # Ambil spesifikasi default dari database
    server_spec = ServerSpec.query.first()
    if not server_spec:
        return jsonify({"error": "Server spec not configured"}), 500

    # Tentukan resource berdasarkan node
    node_id = int(node_id)
    if node_id == 7:
        # Free Premium (khusus node 7)
        panel_ram_ser = 3072
        panel_disk_ser = 10120
        panel_cpu_ser = 100
    elif node_id in [1, 2, 3, 4, 5, 6]:
        # Node biasa → pakai default spec
        panel_ram_ser = server_spec.ram
        panel_disk_ser = server_spec.disk
        panel_cpu_ser = server_spec.cpu
    else:
        return jsonify({"error": "Invalid node selected"}), 400

    # Buat user Pterodactyl
    username = email.split("@")[0]
    ptero_user = create_user(email, username)
    if not ptero_user or "id" not in ptero_user:
        return jsonify({"error": "Gagal membuat user di panel"}), 500

    # Buat server di Pterodactyl
    success = create_server(
        user_id=ptero_user["id"],
        name=server_name,
        egg_id=int(egg_id),
        node_id=node_id,
        cpu=panel_cpu_ser,
        ram=panel_ram_ser,
        disk=panel_disk_ser
    )
    if not success or "attributes" not in success:
        return jsonify({"error": "Failed to create server"}), 500

    # Simpan ke database
    data_srv = success["attributes"]
    new_server = Server(
        id=data_srv["id"],
        name=server_name,
        uuid=data_srv["uuid"],
        user_id=user.id,
        server=1,
        cpu=panel_cpu_ser,
        ram=panel_ram_ser,
        disk=panel_disk_ser,
    )
    db.session.add(new_server)

    # Update user
    user.server = 1
    user.cpu = panel_cpu_ser
    user.ram = panel_ram_ser
    user.disk = panel_disk_ser

    db.session.commit()

    return jsonify({
        "status": "success",
        "uuid": data_srv["uuid"],
        "server_name": server_name,
    })

    
@app.route("/miniapp")
def miniapp():
    email = request.args.get("email")
    if not email:
        return "❌ Email tidak diberikan.", 400

    # cek user berdasarkan email
    user = User.query.filter_by(email=email).first()
    if not user:
        return "❌ Email tidak ditemukan. Silakan daftar dulu di website.", 404

    return render_template("Main-Page/miniapp.html", user=user)
    
@app.route("/main/miniapp")
def miniapp_main():
    email = request.args.get("email")
    if not email:
        return "❌ Email tidak diberikan.", 400

    # cek user berdasarkan email
    user = User.query.filter_by(email=email).first()
    if not user:
        return "❌ Email tidak ditemukan. Silakan daftar dulu di website.", 404

    return render_template("Main-Page/main-miniapp.html", user=user)
    
@app.route("/panel/backup")
def backup_page():
    if "user_id" not in session:
        return redirect("/login")

    user = User.query.get(session["user_id"])
    p_user = get_ptero_user(user.email)

    db.session.refresh(user)

    # default tidak ada file
    has_files = False
    if user.server == 1:
        servers = get_servers_by_userid(p_user["id"])
        if servers:
            uuid = servers[0]["attributes"]["uuid"]
            files = list_files(uuid, "/")
            if files.get("data"):  # ada file
                has_files = True

    user_data = {
        "email": user.email,
        "server": user.server
    }

    return render_template(
        "Panel-Page/backup_server.html",
        user_email=user.email,
        user=user_data,
        last_backup=user.last_backup,
        next_backup=user.next_backup,
        has_files=has_files,
        auto_backup_enabled=user.auto_backup_enabled
    )


@app.route("/list-files")
def list_files_route():
    email = request.args.get("email")
    if not email:
        return jsonify({"error": "Email tidak ditemukan"}), 400

    p_user = get_ptero_user(email)
    if not p_user:
        return jsonify({"error": "User tidak ditemukan"}), 404

    servers = get_servers_by_userid(p_user["id"])
    if not servers:
        return jsonify({"warning": "Server kosong, tidak ada file yang bisa dibackup."}), 200

    uuid = servers[0]["attributes"]["uuid"]
    files = list_files(uuid, "/")

    if not files.get("data"):
        return jsonify({"warning": "Server kosong, tidak ada file yang bisa dibackup."}), 200

    file_list = []
    for f in files["data"]:
        file_list.append({
            "name": f["attributes"]["name"],
            "type": "File" if f["attributes"]["is_file"] else "Folder",
            "size": f["attributes"]["size"]
        })

    return jsonify(file_list)

@app.route("/backup", methods=["POST"])
def backup():
    data = request.get_json()
    email = data.get("email")
    if not email:
        return jsonify({"error": "Email tidak ditemukan"}), 400

    p_user = get_ptero_user(email)
    cleanup_old_backups()
    if not p_user:
        return jsonify({"error": "User tidak ditemukan"}), 404
    servers = get_servers_by_userid(p_user["id"])
    if not servers:
        return jsonify({"error": "Server tidak ditemukan"}), 404

    uuid = servers[0]["attributes"]["uuid"]
    # 1 user 1 file → nama file fix, tidak pakai timestamp
    filename = f"backup_{email}_{p_user['id']}.zip"
    filepath = os.path.join(BACKUP_FOLDER, filename)

    with zipfile.ZipFile(filepath, "w", zipfile.ZIP_DEFLATED) as zipf:
        add_to_zip(zipf, uuid, "/")

    return jsonify({
        "message": "Backup selesai (lokal)",
        "local_url": f"/download-backup/{filename}",
        "filename": filename
    })

@app.route("/download-backup/<path:filename>")
def download_backup(filename):
    return send_from_directory(BACKUP_FOLDER, filename, as_attachment=True)
        
@app.route("/upload-mega", methods=["POST"])
def upload_mega():
    data = request.get_json() or {}
    filename = data.get("filename")
    email = data.get("email")  # kita butuh email buat update user

    if not filename or not email:
        return jsonify({"error": "Filename dan Email wajib"}), 400

    filepath = os.path.join(BACKUP_FOLDER, filename)
    if not os.path.exists(filepath):
        return jsonify({"error": "File tidak ditemukan di server", "detail": filepath}), 404

    result = upload_to_mega(filepath)

    # log hasil agar mudah debugging
    app.logger.info("mega-put rc=%s stdout=%s stderr=%s", result.returncode, result.stdout, result.stderr)

    if result.returncode != 0:
        detail = result.stderr or result.stdout or ""
        # update DB: kalau gagal set false
        user = User.query.filter_by(email=email).first()
        if user:
            user.is_backup_mega = False
            db.session.commit()
        return jsonify({
            "error": "Gagal upload ke Mega",
            "detail": detail,
            "returncode": result.returncode
        }), 500

    # kalau sukses update DB
    user = User.query.filter_by(email=email).first()
    if user:
        user.is_backup_mega = True
        user.last_filename = filename
        db.session.commit()

    return jsonify({
        "message": "Upload to cloud storage successful ",
        "filename": filename,
        "stdout": result.stdout
    }), 200

@app.route("/restore-mega", methods=["POST"])
def restore_mega():
    data = request.get_json() or {}
    email = data.get("email")
    filename_from_client = data.get("filename")  # optional: client bisa kirim filename langsung

    if not email and not filename_from_client:
        return jsonify({"error": "Email atau filename wajib"}), 400

    # jika client mengirim filename, gunakan itu; kalau tidak gunakan pola dari email
    if filename_from_client:
        safe_filename = filename_from_client
    else:
        safe_email = email.replace("@", "_").replace(".", "_")
        safe_filename = f"{safe_email}.zip"

    local_file = os.path.join(BACKUP_FOLDER, safe_filename)
    remote_file = f"/Kocheng_backup/{safe_filename}"

    os.makedirs(BACKUP_FOLDER, exist_ok=True)

    result = download_from_mega(remote_file, local_file)

    # log supaya kita bisa lihat stdout/stderr di console
    app.logger.info("mega-get rc=%s stdout=%s stderr=%s", result.returncode, result.stdout, result.stderr)

    # jika perintah gagal (non-zero)
    if result.returncode != 0:
        detail = result.stderr or result.stdout or ""
        return jsonify({
            "error": "Gagal download dari Mega",
            "detail": detail,
            "returncode": result.returncode
        }), 500

    # cek apakah file benar-benar dibuat
    if not os.path.exists(local_file):
        return jsonify({
            "error": "mega-get selesai tanpa menulis file",
            "detail": result.stdout or result.stderr or "",
            "returncode": result.returncode
        }), 500

    return jsonify({
        "message": "Restore dari Mega berhasil",
        "download_url": f"/download/{safe_filename}"
    }), 200
    
@app.route("/check-mega")
def check_mega():
    email = request.args.get("email")
    if not email:
        return jsonify({"has_backup": False, "error": "Email wajib diisi"}), 400

    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({"has_backup": False, "error": "User tidak ditemukan"}), 404

    # 🔹 Ambil data user dari Pterodactyl
    p_user = get_ptero_user(email)
    if not p_user:   # ✅ Cegah NoneType
        return jsonify({"has_backup": False, "error": f"User {email} tidak ditemukan di Pterodactyl"}), 404

    # Nama file di Mega
    filename = f"backup_{email}_{p_user['id']}.zip"
    remote_path = f"/Kocheng_backup/{filename}"

    try:
        # Jalankan mega-ls untuk cek apakah file ada
        result = subprocess.run(
            ["mega-ls", remote_path],
            capture_output=True,
            text=True
        )

        if result.returncode == 0 and filename in result.stdout:
            # ✅ update database
            user.is_backup_mega = True
            user.last_filename = filename
            db.session.commit()

            return jsonify({
                "has_backup": True,
                "filename": filename
            })
        else:
            # ❌ File tidak ada → update database
            user.is_backup_mega = False
            db.session.commit()
            return jsonify({"has_backup": False})

    except Exception as e:
        return jsonify({"has_backup": False, "error": str(e)}), 500        

@app.route("/download/<path:filename>")
def download_file(filename):
    return send_from_directory(BACKUP_FOLDER, filename, as_attachment=True)
    
@app.route("/toggle-auto-backup", methods=["POST"])
def toggle_auto_backup():
    if "user_id" not in session:
        return "Unauthorized", 401

    user = User.query.get(session["user_id"])
    enabled = request.json.get("enabled", False)
    user.auto_backup_enabled = enabled
    db.session.commit()

    if enabled:
        # Jalankan backup langsung sekali
        backup_and_upload(user)

    return jsonify({"status": "ok", "enabled": enabled})
    
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
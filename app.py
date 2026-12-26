from flask import Flask, request, render_template, redirect, url_for, flash, session
from supabase import create_client
import cloudinary
import cloudinary.uploader
import os
from dotenv import load_dotenv
import requests
from datetime import datetime, timezone
from functools import wraps
import hmac
import secrets
from urllib.parse import urlparse

load_dotenv()

app = Flask(__name__)
app.secret_key = "supersecretkey"

# 🔥 Cloudinary Config
cloudinary.config(
     cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
     api_key=os.getenv("CLOUDINARY_API_KEY"),
     api_secret=os.getenv("CLOUDINARY_API_SECRET")
)

# 🔥 Supabase Config
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
SUPABASE_SERVICE_ROLE_KEY = (os.getenv("SUPABASE_SERVICE_ROLE_KEY") or "").strip()

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
# Server-only privileged client used for RLS-protected admin tables such as
# `submission_settings`. Never expose SUPABASE_SERVICE_ROLE_KEY to clients.
supabase_admin = (
    create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
    if SUPABASE_SERVICE_ROLE_KEY
    else None
)

# Default task-list links used ONLY as a non-destructive fallback when the
# `task_lists` table has not been migrated yet (or cannot be reached).
DEFAULT_TASK_LISTS = [
    {
        "id": None,
        "domain": "Python Development",
        "url": "https://drive.google.com/file/d/1hjhXHFTyx58QIkS2GotG0uQT-xfRaKML/view?usp=sharing",
        "sort_order": 10,
    },
    {
        "id": None,
        "domain": "Front-End Development",
        "url": "https://drive.google.com/file/d/1rOtoHBL-oZW-I8buTX_cECNCgyl81HWM/view?usp=sharing",
        "sort_order": 20,
    },
    {
        "id": None,
        "domain": "Back-End Development",
        "url": "https://drive.google.com/file/d/1glv5WHm1Qh3vqdZPN-mEyJeISoZY60Mw/view?usp=sharing",
        "sort_order": 30,
    },
    {
        "id": None,
        "domain": "Basic Web Development",
        "url": "https://drive.google.com/file/d/1LfO0YIQQaQ6F3B9bwEMMcCwYs9x8g0Tl/view?usp=sharing",
        "sort_order": 40,
    },
    {
        "id": None,
        "domain": "AI / ML",
        "url": "https://drive.google.com/file/d/1RSY7Xc9WHRi61Fn4-UHPUOCGBoSnQHX_/view?usp=sharing",
        "sort_order": 50,
    },
    {
        "id": None,
        "domain": "Java Development",
        "url": "https://drive.google.com/file/d/1Jgma9tPz_mFtfHuE_61hr-zgMYexTEkC/view?usp=sharing",
        "sort_order": 60,
    },
    {
        "id": None,
        "domain": "Full Stack Development",
        "url": "https://drive.google.com/file/d/19PbmfGCJ12MjKyo4miW0pA-Qw-xNTg5h/view?usp=sharing",
        "sort_order": 70,
    },
    {
        "id": None,
        "domain": "Data Science",
        "url": "https://drive.google.com/file/d/1nLRKQQXSrRZDjkQmu-8u93-Dv_nrTqsY/view?usp=sharing",
        "sort_order": 80,
    },
]

SUGGESTED_TASK_DOMAINS = [
    "Python Development",
    "Front-End Development",
    "Back-End Development",
    "Basic Web Development",
    "AI / ML",
    "Java Development",
    "Full Stack Development",
    "Data Science",
    "Graphic & UI/UX Design",
]

TASK_THEME_PALETTE = [
    {
        "hover_border": "hover:border-sky-500/40",
        "hover_bg": "hover:bg-sky-500/5",
        "icon_bg": "bg-sky-500/10",
        "icon_text": "text-sky-400",
        "arrow_hover": "group-hover:text-sky-400",
        "icon_d": "M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5",
    },
    {
        "hover_border": "hover:border-purple-500/40",
        "hover_bg": "hover:bg-purple-500/5",
        "icon_bg": "bg-purple-500/10",
        "icon_text": "text-purple-400",
        "arrow_hover": "group-hover:text-purple-400",
        "icon_d": "M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4",
    },
    {
        "hover_border": "hover:border-emerald-500/40",
        "hover_bg": "hover:bg-emerald-500/5",
        "icon_bg": "bg-emerald-500/10",
        "icon_text": "text-emerald-400",
        "arrow_hover": "group-hover:text-emerald-400",
        "icon_d": "M5 12h14M5 12l4-4m-4 4l4 4",
    },
    {
        "hover_border": "hover:border-orange-500/40",
        "hover_bg": "hover:bg-orange-500/5",
        "icon_bg": "bg-orange-500/10",
        "icon_text": "text-orange-400",
        "arrow_hover": "group-hover:text-orange-400",
        "icon_d": "M21 12a9 9 0 01-9 9m9-9a9 9 0 00-9-9m9 9H3m9 9a9 9 0 01-9-9m9 9c1.657 0 3-4.03 3-9s-1.343-9-3-9m0 18c-1.657 0-3-4.03-3-9s1.343-9 3-9m-9 9a9 9 0 019-9",
    },
    {
        "hover_border": "hover:border-rose-500/40",
        "hover_bg": "hover:bg-rose-500/5",
        "icon_bg": "bg-rose-500/10",
        "icon_text": "text-rose-400",
        "arrow_hover": "group-hover:text-rose-400",
        "icon_d": "M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z",
    },
    {
        "hover_border": "hover:border-yellow-500/40",
        "hover_bg": "hover:bg-yellow-500/5",
        "icon_bg": "bg-yellow-500/10",
        "icon_text": "text-yellow-400",
        "arrow_hover": "group-hover:text-yellow-400",
        "icon_d": "M8 17h8M7 21h10M12 3c0 2-3 2-3 4s3 2 3 4M16 7c0 2-2 2-2 4s2 2 2 4",
    },
    {
        "hover_border": "hover:border-cyan-500/40",
        "hover_bg": "hover:bg-cyan-500/5",
        "icon_bg": "bg-cyan-500/10",
        "icon_text": "text-cyan-400",
        "arrow_hover": "group-hover:text-cyan-400",
        "icon_d": "M4 5h16v10H4zM8 21h8M12 15v6M8 9h2m4 0h2",
    },
    {
        "hover_border": "hover:border-indigo-500/40",
        "hover_bg": "hover:bg-indigo-500/5",
        "icon_bg": "bg-indigo-500/10",
        "icon_text": "text-indigo-400",
        "arrow_hover": "group-hover:text-indigo-400",
        "icon_d": "M4 19V5m0 14h16M7 15l3-4 3 2 4-6",
    },
    {
        "hover_border": "hover:border-pink-500/40",
        "hover_bg": "hover:bg-pink-500/5",
        "icon_bg": "bg-pink-500/10",
        "icon_text": "text-pink-400",
        "arrow_hover": "group-hover:text-pink-400",
        "icon_d": "M12 3a9 9 0 100 18 3 3 0 003-3c0-1.1-.9-2-2-2h-1a2 2 0 01-2-2 2 2 0 012-2h2a5 5 0 005-5 9 9 0 00-7-4zM7 12h.01M9 8h.01M15 7h.01M17 11h.01",
    },
]

TASK_THEME_BY_DOMAIN = {
    domain.lower(): theme
    for domain, theme in zip(SUGGESTED_TASK_DOMAINS, TASK_THEME_PALETTE)
}
TASK_THEME_BY_DOMAIN["ai/ml"] = TASK_THEME_BY_DOMAIN["ai / ml"]
TASK_THEME_BY_DOMAIN["graphic and ui/ux design"] = TASK_THEME_BY_DOMAIN["graphic & ui/ux design"]


def get_csrf_token():
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


def verify_csrf_token():
    session_token = session.get("csrf_token")
    form_token = request.form.get("csrf_token")
    if not session_token or not form_token:
        return False
    return hmac.compare_digest(session_token, form_token)


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin"))
        return view(*args, **kwargs)
    return wrapped


def validate_task_url(raw_url):
    url = (raw_url or "").strip()
    if not url:
        return None, "Task-list URL is required."
    if len(url) > 2048:
        return None, "Task-list URL must be 2048 characters or fewer."
    if any(ch.isspace() or ord(ch) < 32 for ch in url):
        return None, "Task-list URL cannot contain spaces or control characters."

    try:
        parsed = urlparse(url)
        _ = parsed.port
    except ValueError:
        return None, "Task-list URL is malformed."

    if parsed.scheme.lower() != "https":
        return None, "Task-list URL must start with https://."
    if parsed.username or parsed.password:
        return None, "Task-list URL cannot contain embedded credentials."

    hostname = (parsed.hostname or "").lower()
    if (
        not hostname
        or "." not in hostname
        or ".." in hostname
        or hostname.startswith((".", "-"))
        or hostname.endswith((".", "-"))
    ):
        return None, "Task-list URL must include a valid domain name."

    return url, None


def validate_task_domain(raw_domain):
    domain = " ".join((raw_domain or "").split())
    if not domain:
        return None, "Domain name is required."
    if len(domain) < 2 or len(domain) > 100:
        return None, "Domain name must be between 2 and 100 characters."
    return domain, None


def parse_sort_order(raw_value, default=0):
    text = (raw_value or "").strip()
    if not text:
        return default, None
    try:
        value = int(text)
    except ValueError:
        return None, "Display order must be a whole number."
    if value < -10000 or value > 10000:
        return None, "Display order must be between -10000 and 10000."
    return value, None


def _decorate_task_list(row, index):
    domain = (row.get("domain") or "").strip()
    url = (row.get("url") or "").strip()
    theme = TASK_THEME_BY_DOMAIN.get(domain.lower()) or TASK_THEME_PALETTE[index % len(TASK_THEME_PALETTE)]
    valid_url, _ = validate_task_url(url)
    return {
        "id": row.get("id"),
        "domain": domain,
        "url": url,
        "sort_order": row.get("sort_order", 0),
        "url_valid": bool(valid_url),
        "theme": theme,
    }


def load_task_lists(include_invalid=False):
    """Return (task_lists, using_fallback).

    Falls back to DEFAULT_TASK_LISTS only if querying Supabase fails (for example,
    before migrations/001_create_task_lists.sql has been applied). An existing
    but empty `task_lists` table returns ([], False) so removals take effect.
    """
    try:
        res = (
            supabase.table("task_lists")
            .select("id, domain, url, sort_order")
            .order("sort_order")
            .order("id")
            .execute()
        )
        rows = res.data or []
        decorated = [_decorate_task_list(row, idx) for idx, row in enumerate(rows)]
        if not include_invalid:
            decorated = [item for item in decorated if item["url_valid"]]
        return decorated, False
    except Exception as e:
        print("Task list load error:", e)
        decorated = [_decorate_task_list(row, idx) for idx, row in enumerate(DEFAULT_TASK_LISTS)]
        return decorated, True


def _find_domain_conflict(domain, exclude_id=None):
    res = supabase.table("task_lists").select("id, domain").execute()
    target = domain.lower()
    for row in res.data or []:
        row_domain = (row.get("domain") or "").strip().lower()
        if row_domain == target and row.get("id") != exclude_id:
            return row
    return None


def _is_unique_violation(exc):
    msg = str(exc).lower()
    return "duplicate key" in msg or "unique" in msg or "23505" in msg


DEFAULT_SUBMISSION_SETTINGS = {
    "is_open": False,
    "github_form_url": "",
    "zip_form_url": "",
    "github_ready": False,
    "zip_ready": False,
    "using_fallback": True,
    "fallback_reason": "error",
}


def get_submission_client():
    """Prefer the server-side service-role client for RLS-protected settings."""
    return supabase_admin if supabase_admin is not None else supabase


def _classify_supabase_error(exc):
    code = str(getattr(exc, "code", "") or "").upper()
    msg = str(exc).lower()
    if (
        code in ("PGRST205", "42P01")
        or "pgrst205" in msg
        or "does not exist" in msg
        or "schema cache" in msg
    ):
        return "missing_table"
    if (
        code == "42501"
        or "42501" in msg
        or "permission denied" in msg
        or "row-level security" in msg
    ):
        return "permission_denied"
    return "error"


def validate_google_form_url(raw_url, field_label="Google Form URL", required=False):
    url = (raw_url or "").strip()
    if not url:
        if required:
            return None, f"{field_label} is required."
        return None, None

    cleaned, err = validate_task_url(url)
    if err:
        return None, f"{field_label}: {err}"

    parsed = urlparse(cleaned)
    hostname = (parsed.hostname or "").lower()
    path = parsed.path or ""

    is_docs_form = hostname == "docs.google.com" and (path == "/forms" or path.startswith("/forms/"))
    short_code = path.strip("/")
    is_short_form = hostname == "forms.gle" and bool(short_code) and "/" not in short_code

    if not (is_docs_form or is_short_form):
        return None, (
            f"{field_label} must be a valid Google Form link "
            "(https://docs.google.com/forms/... or https://forms.gle/...)."
        )

    return cleaned, None


def load_submission_settings():
    """Return task submission settings dict.

    Fails closed when the `submission_settings` table has not been migrated yet
    or cannot be queried.
    """
    try:
        res = (
            get_submission_client()
            .table("submission_settings")
            .select("id, is_open, github_form_url, zip_form_url")
            .eq("id", 1)
            .limit(1)
            .execute()
        )
        row = res.data[0] if res.data else {}
        is_open = bool(row.get("is_open", False))
        raw_github = (row.get("github_form_url") or "").strip()
        raw_zip = (row.get("zip_form_url") or "").strip()
        valid_github, _ = validate_google_form_url(raw_github, required=False)
        valid_zip, _ = validate_google_form_url(raw_zip, required=False)

        return {
            "is_open": is_open,
            "github_form_url": raw_github,
            "zip_form_url": raw_zip,
            "github_url_valid": bool(valid_github),
            "zip_url_valid": bool(valid_zip),
            "github_ready": is_open and bool(valid_github),
            "zip_ready": is_open and bool(valid_zip),
            "using_fallback": False,
            "fallback_reason": None,
        }
    except Exception as e:
        reason = _classify_supabase_error(e)
        print(f"Submission settings load error ({reason}):", e)
        return dict(
            DEFAULT_SUBMISSION_SETTINGS,
            github_url_valid=False,
            zip_url_valid=False,
            fallback_reason=reason,
        )

def get_user_ip():
    if request.headers.get('X-Forwarded-For'):
        return request.headers.get('X-Forwarded-For').split(',')[0]
    return request.remote_addr


def get_location(ip):
    try:
        res = requests.get(f"http://ip-api.com/json/{ip}").json()
        return res.get('city', 'Unknown'), res.get('country', 'Unknown')
    except:
        return "Unknown", "Unknown"
    
def track_visitor():
    if session.get('tracked'):
        return
    
    session['tracked'] = True

    ip = get_user_ip()
    city, country = get_location(ip)

    now = datetime.now()

    try:
        existing = supabase.table("visitors") \
            .select("*") \
            .eq("ip", ip) \
            .limit(1) \
            .execute()

        if not existing.data:
            supabase.table("visitors").insert({
                "ip": ip,
                "city": city,
                "country": country,
                "date": now.strftime("%Y-%m-%d"),
                "time": now.strftime("%H:%M:%S")
            }).execute()

    except Exception as e:
        print("Visitor tracking error:", e)


# 🔐 LOGIN ROUTE
@app.route('/', methods=['GET', 'POST'])
def login():

    track_visitor()

    if 'email' in session:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email')

        if not email:
            flash("Email is required")
            return redirect(url_for('login'))

        try:
            response = supabase.table("student") \
                .select("*") \
                .eq("email", email) \
                .execute()

            data = response.data

            if not data:
                flash("User not found")
                return redirect(url_for('login'))

            # 🔥 Save session
            session['email'] = email
            session['just_logged_in'] = True

            return redirect(url_for('dashboard'))

        except Exception as e:
            print(e)
            flash("Server error, try again")
            return redirect(url_for('login'))

    return render_template('login.html')


# 🔥 DASHBOARD ROUTE
@app.route('/dashboard')
def dashboard():
    email = session.get('email')

    if not email:
        return redirect(url_for('login'))

    try:
        response = supabase.table("student") \
            .select("*") \
            .eq("email", email) \
            .execute()

        data = response.data

        if not data:
            flash("User not found")
            return redirect(url_for('login'))

        img = data[0].get('img', None)
        name = data[0]['name']

        domains = [d['domain'] for d in data][:5]
        ids = [d['id'] for d in data][:5]
        offer = [d['offer'] for d in data][:5]
        joinnings = [d.get('joinning') for d in data][:5]

        student_data = list(zip(domains, ids, joinnings))
        active_offers_dict = dict(zip(domains, offer))
        active_joinning_dict = dict(zip(domains, joinnings))

        res = supabase.table("announcement").select("*").limit(1).execute()

        if res.data:
            announcement = res.data[0]['text']
            version = res.data[0]['version']
        else:
            announcement = "No announcement yet"
            version = 1

        # 🔥 NOTIFICATION LOGIC
        last_seen = session.get('announcement_seen', 0)

        if version > last_seen:
            show_notification = True
            session['announcement_seen'] = version
        else:
            show_notification = False

        task_lists, _ = load_task_lists(include_invalid=False)
        submission_settings = load_submission_settings()
        show_submission_closed = request.args.get("submission_closed") == "1"

        return render_template(
            'dashboard.html',
            name=name,
            img=img,
            email=email,
            student_data=student_data,
            active_domains=domains,
            active_offers=active_offers_dict,
            active_joinnings=active_joinning_dict,
            show_notification=show_notification,
            announcement=announcement,
            task_lists=task_lists,
            submission_settings=submission_settings,
            show_submission_closed=show_submission_closed
        )

    except Exception as e:
        print(e)
        flash("Server error")
        return redirect(url_for('login'))


@app.route('/submit/<kind>')
def submit_task(kind):
    if not session.get('email'):
        return redirect(url_for('login'))

    if kind not in ("github", "zip"):
        return redirect(url_for('dashboard'))

    settings = load_submission_settings()
    if not settings["is_open"]:
        return redirect(url_for('dashboard', submission_closed=1))

    raw_url = settings["github_form_url"] if kind == "github" else settings["zip_form_url"]
    valid_url, _ = validate_google_form_url(raw_url, required=True)
    if not valid_url:
        return redirect(url_for('dashboard', submission_closed=1))

    return redirect(valid_url)


# 🚪 LOGOUT
@app.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return redirect(url_for('login'))


# 📸 UPLOAD PHOTO
@app.route('/upload-photo', methods=['POST'])
def upload_photo():
    file = request.files.get('photo')
    email = session.get('email')

    if not file or not email:
        flash("Missing file or email")
        return redirect(url_for('dashboard'))

    try:
        folder_name = f"students/{email}"

        result = cloudinary.uploader.upload(
            file,
            folder=folder_name,
            public_id="profile",
            overwrite=True
        )

        image_url = result['secure_url']

        # 🔥 Update Supabase
        supabase.table("student") \
            .update({"img": image_url}) \
            .eq("email", email) \
            .execute()

        flash("Photo updated successfully")

    except Exception as e:
        print(e)
        flash("Upload failed")

    return redirect(url_for('dashboard'))

@app.route('/remove-photo', methods=['POST'])
def remove_photo():
    email = request.form.get('email')

    try:
        response = supabase.table("student") \
            .update({"img": None}) \
            .eq("email", email.strip().lower()) \
            .execute()

        print(response)
        flash("Photo removed successfully!")
        return redirect(url_for('dashboard'))

    except Exception as e:
        print(e)
        flash("Error removing photo")
        return redirect(url_for('dashboard'))
    
@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if request.method == 'POST':
        username = request.form.get('username') or ""
        password = request.form.get('password') or ""
        admin_user = os.getenv("ADMIN") or ""
        admin_pass = os.getenv("PASSWORD") or ""

        if (
            admin_user
            and admin_pass
            and hmac.compare_digest(username, admin_user)
            and hmac.compare_digest(password, admin_pass)
        ):
            session['admin'] = True
            get_csrf_token()
            return redirect(url_for('admin_panel'))
        else:
            flash("Invalid credentials", "error")
            return redirect(url_for('admin'))

    if session.get('admin'):
        return redirect(url_for('admin_panel'))

    return render_template('admin_login.html')


@app.route('/admin-logout', methods=['POST'])
@admin_required
def admin_logout():
    if not verify_csrf_token():
        flash("Invalid request token. Please try again.", "error")
        return redirect(url_for('admin_panel'))

    session.pop('admin', None)
    flash("Signed out of admin panel.", "success")
    return redirect(url_for('admin'))


@app.route('/admin-panel', methods=['GET', 'POST'])
@admin_required
def admin_panel():
    # 🔥 HANDLE POST (update announcement)
    if request.method == 'POST':
        if not verify_csrf_token():
            flash("Invalid request token. Please refresh and try again.", "error")
            return redirect(url_for('admin_panel'))

        announcement = request.form.get('announcement')

        if announcement:
            try:
                # 🔥 Get current announcement
                res = supabase.table("announcement").select("*").limit(1).execute()

                if res.data:
                    current = res.data[0]
                    new_version = current['version'] + 1

                    # 🔥 Update existing row
                    supabase.table("announcement") \
                        .update({
                            "text": announcement,
                            "version": new_version
                        }) \
                        .eq("id", current['id']) \
                        .execute()
                else:
                    # 🔥 Insert first row
                    supabase.table("announcement").insert({
                        "text": announcement,
                        "version": 1
                    }).execute()

                flash("Announcement Updated ✅", "success")

            except Exception as e:
                print(e)
                flash("Error updating announcement", "error")

        return redirect(url_for('admin_panel'))

    # 🔥 LOAD CURRENT ANNOUNCEMENT
    try:
        res = supabase.table("announcement").select("*").limit(1).execute()

        if res.data:
            current_announcement = res.data[0]['text']
        else:
            current_announcement = ""

    except Exception as e:
        print(e)
        current_announcement = ""

    task_lists, task_lists_fallback = load_task_lists(include_invalid=True)
    submission_settings = load_submission_settings()

    return render_template(
        'admin_panel.html',
        announcement=current_announcement,
        task_lists=task_lists,
        task_lists_fallback=task_lists_fallback,
        submission_settings=submission_settings,
        suggested_domains=SUGGESTED_TASK_DOMAINS,
        csrf_token=get_csrf_token(),
    )


@app.route('/admin-panel/submissions', methods=['POST'])
@admin_required
def update_submission_settings():
    if not verify_csrf_token():
        flash("Invalid request token. Please refresh and try again.", "error")
        return redirect(url_for('admin_panel'))

    status_value = (request.form.get("submission_status") or "closed").strip().lower()
    if status_value not in ("open", "closed"):
        flash("Invalid submission status.", "error")
        return redirect(url_for('admin_panel'))
    is_open = status_value == "open"

    github_url, github_err = validate_google_form_url(
        request.form.get("github_form_url"),
        field_label="GitHub submission form URL",
        required=False,
    )
    zip_url, zip_err = validate_google_form_url(
        request.form.get("zip_form_url"),
        field_label="Zip submission form URL",
        required=False,
    )

    if github_err or zip_err:
        flash(github_err or zip_err, "error")
        return redirect(url_for('admin_panel'))

    if is_open and not (github_url or zip_url):
        flash(
            "Configure at least one valid Google Form URL before opening submissions.",
            "error",
        )
        return redirect(url_for('admin_panel'))

    try:
        now_iso = datetime.now(timezone.utc).isoformat()
        payload = {
            "is_open": is_open,
            "github_form_url": github_url,
            "zip_form_url": zip_url,
            "updated_at": now_iso,
        }
        client = get_submission_client()
        existing = (
            client.table("submission_settings")
            .select("id")
            .eq("id", 1)
            .limit(1)
            .execute()
        )
        if existing.data:
            client.table("submission_settings").update(payload).eq("id", 1).execute()
        else:
            payload["id"] = 1
            client.table("submission_settings").insert(payload).execute()

        state_label = "OPEN" if is_open else "CLOSED"
        flash(f"Submission settings saved (status: {state_label}).", "success")
    except Exception as e:
        reason = _classify_supabase_error(e)
        print(f"Update submission settings error ({reason}):", e)
        if reason == "missing_table":
            flash(
                "public.submission_settings is missing (PGRST205). Run migrations/002_create_submission_settings.sql in Supabase SQL Editor and restart.",
                "error",
            )
        elif reason == "permission_denied":
            flash(
                "Database permissions/RLS blocked saving submission settings. Set SUPABASE_SERVICE_ROLE_KEY in your server environment (.env) and restart.",
                "error",
            )
        else:
            flash(
                "Could not save submission settings. Check server logs and Supabase connectivity.",
                "error",
            )

    return redirect(url_for('admin_panel'))


@app.route('/admin-panel/task-lists', methods=['POST'])
@admin_required
def add_task_list():
    if not verify_csrf_token():
        flash("Invalid request token. Please refresh and try again.", "error")
        return redirect(url_for('admin_panel'))

    domain, domain_err = validate_task_domain(request.form.get("domain"))
    url, url_err = validate_task_url(request.form.get("url"))
    sort_order, sort_err = parse_sort_order(request.form.get("sort_order"), default=0)

    if domain_err or url_err or sort_err:
        flash(domain_err or url_err or sort_err, "error")
        return redirect(url_for('admin_panel'))

    try:
        if _find_domain_conflict(domain):
            flash(f"A task list for '{domain}' already exists. Edit it below instead.", "error")
            return redirect(url_for('admin_panel'))

        now_iso = datetime.now(timezone.utc).isoformat()
        supabase.table("task_lists").insert({
            "domain": domain,
            "url": url,
            "sort_order": sort_order,
            "created_at": now_iso,
            "updated_at": now_iso,
        }).execute()
        flash(f"Added task list for '{domain}'.", "success")
    except Exception as e:
        print("Add task list error:", e)
        if _is_unique_violation(e):
            flash(f"A task list for '{domain}' already exists. Edit it below instead.", "error")
        else:
            flash("Could not save task list. Confirm the task_lists migration has been run.", "error")

    return redirect(url_for('admin_panel'))


@app.route('/admin-panel/task-lists/<int:task_id>/edit', methods=['POST'])
@admin_required
def edit_task_list(task_id):
    if not verify_csrf_token():
        flash("Invalid request token. Please refresh and try again.", "error")
        return redirect(url_for('admin_panel'))

    domain, domain_err = validate_task_domain(request.form.get("domain"))
    url, url_err = validate_task_url(request.form.get("url"))
    sort_order, sort_err = parse_sort_order(request.form.get("sort_order"), default=0)

    if domain_err or url_err or sort_err:
        flash(domain_err or url_err or sort_err, "error")
        return redirect(url_for('admin_panel'))

    try:
        existing = supabase.table("task_lists").select("id").eq("id", task_id).limit(1).execute()
        if not existing.data:
            flash("Task list entry not found.", "error")
            return redirect(url_for('admin_panel'))

        if _find_domain_conflict(domain, exclude_id=task_id):
            flash(f"Another task list already uses the domain '{domain}'.", "error")
            return redirect(url_for('admin_panel'))

        now_iso = datetime.now(timezone.utc).isoformat()
        supabase.table("task_lists").update({
            "domain": domain,
            "url": url,
            "sort_order": sort_order,
            "updated_at": now_iso,
        }).eq("id", task_id).execute()
        flash(f"Updated task list for '{domain}'.", "success")
    except Exception as e:
        print("Edit task list error:", e)
        if _is_unique_violation(e):
            flash(f"Another task list already uses the domain '{domain}'.", "error")
        else:
            flash("Could not update task list. Confirm the task_lists migration has been run.", "error")

    return redirect(url_for('admin_panel'))


@app.route('/admin-panel/task-lists/<int:task_id>/delete', methods=['POST'])
@admin_required
def delete_task_list(task_id):
    if not verify_csrf_token():
        flash("Invalid request token. Please refresh and try again.", "error")
        return redirect(url_for('admin_panel'))

    try:
        existing = (
            supabase.table("task_lists")
            .select("id, domain")
            .eq("id", task_id)
            .limit(1)
            .execute()
        )
        if not existing.data:
            flash("Task list entry not found.", "error")
            return redirect(url_for('admin_panel'))

        removed_domain = existing.data[0].get("domain") or "task list"
        supabase.table("task_lists").delete().eq("id", task_id).execute()
        flash(f"Removed task list for '{removed_domain}'.", "success")
    except Exception as e:
        print("Delete task list error:", e)
        flash("Could not remove task list. Confirm the task_lists migration has been run.", "error")

    return redirect(url_for('admin_panel'))


# 🔥 RUN APP
if __name__ == '__main__':
    app.run(debug=True, use_reloader=False)
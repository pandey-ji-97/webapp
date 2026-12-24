"""ABC Electrical Contractors, Mumbai — Streamlined Corporate Streamlit Website.

Single-file architecture designed for simplicity, reliability, and low-cost hosting
for 10–15 builder/developer enquiries per month, saved directly to Google Sheets.
"""

from __future__ import annotations

import base64
import html
import io
import json
import logging
import os
import re
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import quote

import gspread
import streamlit as st
from google.oauth2.service_account import Credentials
from PIL import Image

# ---------------------------------------------------------------------------
# Logging & Paths
# ---------------------------------------------------------------------------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("abc_electrical")

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
IST = timezone(timedelta(hours=5, minutes=30), name="IST")


def _load_local_env() -> None:
    """Load simple KEY=VALUE pairs from a local .env file without extra dependencies."""
    env_path = BASE_DIR / ".env"
    if not env_path.is_file():
        return
    try:
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val
    except OSError:
        logger.warning("Could not read local .env file.")


_load_local_env()


def _get_setting(key: str, default: str = "") -> str:
    """Read config from environment variables first, then Streamlit secrets."""
    env_val = os.getenv(key, "").strip()
    if env_val:
        return env_val
    try:
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    return default


# ---------------------------------------------------------------------------
# Corporate Profile & Content (update placeholders before live launch)
# ---------------------------------------------------------------------------
COMPANY = {
    "name": "ABC Electrical Contractors",
    "tagline": "Licensed HT/LT Turnkey Electrical Engineering & Contracting for Mumbai's Developments",
    "city": "Mumbai, Maharashtra",
    "address": "Unit 402, Pinnacle Trade Centre, Andheri-Kurla Road, Andheri (East), Mumbai – 400059",
    "hours": "Mon – Sat: 9:30 AM – 7:00 PM IST",
    "phone": _get_setting("BUSINESS_PHONE", "+91 98200 00000"),
    "whatsapp": re.sub(r"\D", "", _get_setting("WHATSAPP_NUMBER", "919820000000")) or "919820000000",
    "email": _get_setting("BUSINESS_EMAIL", "enquiries@abcelectricalmumbai.in"),
    "established": "2008",
    # Replace sample statutory identifiers below with verified official numbers.
    "gstin": "27AABCA1234F1Z5",
    "pan": "AABCA1234F",
    "state_code": "27 — Maharashtra",
    "license": "PWD-MH/EL/CL-A/0000 (Class 'A' — Sample)",
    "msme": "UDYAM-MH-19-0000000",
    "iso": "ISO 9001:2015 & ISO 45001:2018",
}

SERVICES = [
    {
        "icon": "⚡",
        "sac": "SAC 995461",
        "title": "HT & LT Turnkey Electrification",
        "desc": "Complete power distribution up to 33 kV for residential high-rises, corporate towers, and industrial sites across MMR.",
        "points": [
            "RMU, VCB & transformer erection",
            "Armoured cabling & hi-pot testing",
            "Adani, Tata Power, BEST & MSEDCL liaison",
        ],
    },
    {
        "icon": "🛠️",
        "sac": "SAC 995461",
        "title": "PCC, MCC, APFC & AMF Panels",
        "desc": "Custom CPRI-approved switchgear panels built for reliable load distribution, safety, and power-factor savings.",
        "points": [
            "Main LT PCC, MCC, PDB & LDB panels",
            "APFC banks for power-factor rebates",
            "DG synchronization & AMF panels",
        ],
    },
    {
        "icon": "🏢",
        "sac": "SAC 995461",
        "title": "High-Rise Wiring & Busbar Risers",
        "desc": "Clean, fire-rated vertical rising mains, cable trays, and concealed FRLS/ZHFR wiring for Mumbai towers.",
        "points": [
            "Sandwich busbar trunking & tap-offs",
            "GI perforated cable tray systems",
            "Firestop sealing & smart sub-metering",
        ],
    },
    {
        "icon": "🛡️",
        "sac": "SAC 995469",
        "title": "Earthing, Lightning & Fire Safety",
        "desc": "NBC 2016 and IS-compliant protection engineered for coastal Mumbai conditions and statutory inspections.",
        "points": [
            "Copper-bonded chemical earthing grids",
            "Lightning arresters & surge protection",
            "Fire alarm & emergency egress lighting",
        ],
    },
    {
        "icon": "✨",
        "sac": "SAC 995461",
        "title": "Architectural Lighting & EV Bays",
        "desc": "Energy-efficient LED lobby and facade illumination alongside future-ready basement EV charging feeders.",
        "points": [
            "Lobby linear LED & facade lighting",
            "DALI & motion-sensor automation",
            "EV charging infrastructure & load balancing",
        ],
    },
    {
        "icon": "📋",
        "sac": "SAC 998719",
        "title": "Annual Maintenance (AMC) & Audits",
        "desc": "Preventive maintenance, thermography scans, and responsive electrical engineering support post-handover.",
        "points": [
            "Thermal imaging & power-quality audits",
            "Scheduled DG & switchgear testing",
            "Prompt Mumbai breakdown response",
        ],
    },
]

# ---------------------------------------------------------------------------
# Retail Client References (replace with your verified client list before launch)
# Optional: drop official PNG/JPG logos into assets/ matching `logo_file` below.
# ---------------------------------------------------------------------------
RETAIL_BRANDS = [
    {
        "name": "Max Fashion",
        "logo_file": "logo_max.png",
        "tag": "Apparel Retail",
        "scope": "Showroom HT/LT & Track Lighting",
        "svg": (
            '<svg viewBox="0 0 180 54" width="144" height="44" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Max Fashion">'
            '<rect x="6" y="6" width="168" height="42" rx="7" fill="#FFFFFF" stroke="#E2E8F0" stroke-width="1"/>'
            '<text x="90" y="34" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="28" font-weight="900" letter-spacing="1" fill="#1D4ED8">max</text>'
            '<rect x="52" y="39" width="76" height="4" rx="2" fill="#E11D48"/>'
            '</svg>'
        ),
    },
    {
        "name": "Zudio",
        "logo_file": "logo_zudio.png",
        "tag": "Fast Fashion",
        "scope": "Turnkey Store Electrification",
        "svg": (
            '<svg viewBox="0 0 180 54" width="144" height="44" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Zudio">'
            '<rect x="6" y="6" width="168" height="42" rx="7" fill="#111111"/>'
            '<text x="90" y="34" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="22" font-weight="800" letter-spacing="5" fill="#FFFFFF">ZUDIO</text>'
            '</svg>'
        ),
    },
    {
        "name": "Pantaloons",
        "logo_file": "logo_pantaloons.png",
        "tag": "Department Store",
        "scope": "Multi-Floor Power & Panels",
        "svg": (
            '<svg viewBox="0 0 180 54" width="144" height="44" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Pantaloons">'
            '<rect x="6" y="6" width="168" height="42" rx="7" fill="#00838F"/>'
            '<text x="90" y="33" text-anchor="middle" font-family="Georgia, serif" font-size="20" font-weight="700" letter-spacing="0.4" fill="#FFFFFF">pantaloons</text>'
            '<circle cx="151" cy="18" r="4.5" fill="#AEEA00"/>'
            '</svg>'
        ),
    },
    {
        "name": "Westside",
        "logo_file": "logo_westside.png",
        "tag": "Lifestyle Retail",
        "scope": "Architectural LED & DB Works",
        "svg": (
            '<svg viewBox="0 0 180 54" width="144" height="44" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Westside">'
            '<rect x="6" y="6" width="168" height="42" rx="7" fill="#1E293B"/>'
            '<text x="90" y="33" text-anchor="middle" font-family="Georgia, Times New Roman, serif" font-size="18" font-weight="700" letter-spacing="3.5" fill="#FFFFFF">WESTSIDE</text>'
            '<line x1="34" y1="39" x2="146" y2="39" stroke="#C9A227" stroke-width="1.5"/>'
            '</svg>'
        ),
    },
    {
        "name": "Reliance Trends",
        "logo_file": "logo_trends.png",
        "tag": "Apparel Chain",
        "scope": "Rapid Fit-Out & UPS Power",
        "svg": (
            '<svg viewBox="0 0 180 54" width="144" height="44" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Reliance Trends">'
            '<rect x="6" y="6" width="168" height="42" rx="7" fill="#FFFFFF" stroke="#E2E8F0" stroke-width="1"/>'
            '<text x="90" y="31" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="22" font-weight="900" letter-spacing="2.2" fill="#0B2D6C">TRENDS</text>'
            '<path d="M40 37 H140" stroke="#DC2626" stroke-width="3" stroke-linecap="round"/>'
            '</svg>'
        ),
    },
    {
        "name": "Shoppers Stop",
        "logo_file": "logo_shoppers_stop.png",
        "tag": "Luxury Retail",
        "scope": "Switchgear, Metering & Safety",
        "svg": (
            '<svg viewBox="0 0 180 54" width="144" height="44" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Shoppers Stop">'
            '<rect x="6" y="6" width="168" height="42" rx="7" fill="#0F172A"/>'
            '<text x="90" y="25" text-anchor="middle" font-family="Georgia, serif" font-size="11.5" font-weight="700" letter-spacing="2.5" fill="#E6C761">SHOPPERS</text>'
            '<text x="90" y="40" text-anchor="middle" font-family="Georgia, serif" font-size="13" font-weight="700" letter-spacing="3.5" fill="#FFFFFF">STOP</text>'
            '</svg>'
        ),
    },
    {
        "name": "Lifestyle",
        "logo_file": "logo_lifestyle.png",
        "tag": "Fashion & Home",
        "scope": "Display Lighting & Earthing",
        "svg": (
            '<svg viewBox="0 0 180 54" width="144" height="44" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Lifestyle">'
            '<rect x="6" y="6" width="168" height="42" rx="7" fill="#FFFFFF" stroke="#E2E8F0" stroke-width="1"/>'
            '<text x="90" y="34" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="24" font-weight="800" letter-spacing="0.5" fill="#0F766E">lifestyle</text>'
            '<rect x="140" y="16" width="8" height="8" rx="4" fill="#F59E0B"/>'
            '</svg>'
        ),
    },
    {
        "name": "Croma",
        "logo_file": "logo_croma.png",
        "tag": "Electronics Retail",
        "scope": "High-Load LT & DG Sync",
        "svg": (
            '<svg viewBox="0 0 180 54" width="144" height="44" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Croma">'
            '<rect x="6" y="6" width="168" height="42" rx="7" fill="#18181B"/>'
            '<text x="90" y="33" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="24" font-weight="800" letter-spacing="1.8" fill="#14B8A6">croma</text>'
            '<rect x="50" y="38" width="80" height="3" rx="1.5" fill="#14B8A6"/>'
            '</svg>'
        ),
    },
]

# ---------------------------------------------------------------------------
# Meet Our Leadership (edit names, titles, bios & drop photos into assets/)
# Place optional headshots at: assets/leader_md.jpg, leader_director.jpg,
# leader_ceo.jpg, leader_coo.jpg — styled portrait avatars show until added.
# ---------------------------------------------------------------------------
LEADERSHIP = [
    {
        "name": "Arvind Kulkarni",
        "initials": "AK",
        "designation": "Managing Director (MD)",
        "experience": "24+ Years Experience",
        "photo": "leader_md.jpg",
        "bio": (
            "Licensed Class 'A' electrical engineer guiding corporate strategy, HT/LT utility partnerships, "
            "and flagship retail & commercial mandates across Mumbai and Maharashtra."
        ),
        "focus": "Strategy & Utility Liaison",
    },
    {
        "name": "Sunita Deshmukh",
        "initials": "SD",
        "designation": "Director — Projects & Finance",
        "experience": "18+ Years Experience",
        "photo": "leader_director.jpg",
        "bio": (
            "Oversees commercial governance, GST-compliant billing, vendor procurement, and multi-site "
            "delivery schedules to ensure zero-delay handovers for enterprise clients."
        ),
        "focus": "Governance & Commercials",
    },
    {
        "name": "Prakash Nair",
        "initials": "PN",
        "designation": "Chief Executive Officer (CEO)",
        "experience": "16+ Years Experience",
        "photo": "leader_ceo.jpg",
        "bio": (
            "Drives national retail brand partnerships, operational excellence, and turnkey fit-out "
            "execution standards across high-street stores, malls, and commercial hubs."
        ),
        "focus": "Growth & Client Partnerships",
    },
    {
        "name": "Sameer Joshi",
        "initials": "SJ",
        "designation": "Chief Technical Executive",
        "experience": "15+ Years Experience",
        "photo": "leader_coo.jpg",
        "bio": (
            "Leads engineering design, CPRI switchgear QA/QC, IS/IEC safety audits, thermography, "
            "and rapid-response maintenance teams across the MMR region."
        ),
        "focus": "Engineering & Safety QA/QC",
    },
]

# Core electrical craftsmanship visuals (reusing existing assets/)
ENGINEERING_VISUALS = [
    {
        "image": "project_bkc.jpg",
        "label": "Retail & Corporate Lighting",
        "caption": "Architectural linear LED, track illumination & warm cove finishes engineered for high-footfall spaces.",
    },
    {
        "image": "after_panel.jpg",
        "label": "PCC / MCC Switchgear Rooms",
        "caption": "CPRI-approved panels, color-coded overhead trays, digital metering & epoxy-finished installations.",
    },
    {
        "image": "project_industrial.jpg",
        "label": "HT Substations & Transformers",
        "caption": "Up to 33 kV transformer erection, copper earthing grids, safety barricading & utility clearances.",
    },
]

TESTIMONIALS = [
    {
        "quote": (
            "ABC Electrical executed fast-track showroom electrification and track lighting across multiple "
            "Mumbai mall outlets without missing a single launch date. Clean billing and dependable site teams."
        ),
        "name": "Rajeshwar Deshmukh",
        "role": "VP – Store Projects & Rollouts, Leading Retail Group",
    },
    {
        "quote": (
            "Immaculate panel workmanship, crisp cable dressing, and zero weekday disruption for our "
            "Lower Parel tenants. Every safety audit check passed in the first round."
        ),
        "name": "Vikramaditya Mehta",
        "role": "Head of Corporate Real Estate, IndusFin Advisory",
    },
    {
        "quote": (
            "Transparent GST-compliant billing, accurate BOQ estimates, and reliable site supervisors. "
            "They are our preferred electrical partner across Navi Mumbai and Thane."
        ),
        "name": "Sandeep Nair",
        "role": "Senior MEP Consultant, ApexBuild Engineering",
    },
]

SAC_CODES = [
    ("995461", "Electrical Installation Services", "HT/LT wiring, panels, busbars, earthing & lighting", "18% GST"),
    ("995469", "Safety & Specialized Construction", "Fire alarm, lightning & surge protection systems", "18% GST"),
    ("998719", "Repair, Maintenance & AMC", "Preventive maintenance, thermography & audits", "18% GST"),
]

SHEET_HEADERS = [
    "Enquiry Ref ID",
    "Submitted At (IST)",
    "Client Name",
    "Company / Developer",
    "Phone / WhatsApp",
    "Email",
    "Client GSTIN",
    "Project Location",
    "Project Type",
    "Services Required",
    "Area / Load (kVA)",
    "Timeline",
    "Project Requirements",
    "Status",
]

PROJECT_TYPES = [
    "Residential High-Rise / Redevelopment",
    "Commercial Tower / Office",
    "Industrial Plant / Warehouse",
    "Hospitality / Retail / Healthcare",
    "Substation / HT-LT Package",
    "Annual Maintenance Contract (AMC)",
]

SERVICE_OPTIONS = [
    "HT & LT Turnkey Electrification",
    "PCC / MCC / APFC / AMF Panels",
    "High-Rise Wiring & Busbar Risers",
    "Earthing, Lightning & Fire Safety",
    "Architectural Lighting & EV Charging",
    "Statutory Approvals (PWD / Utility)",
    "AMC & Electrical Safety Audit",
]

MUMBAI_LOCATIONS = [
    "South Mumbai (Colaba / Worli / Lower Parel)",
    "BKC / Bandra / Khar / Santacruz",
    "Andheri / Goregaon / Malad",
    "Borivali / Western Suburbs",
    "Powai / Ghatkopar / Mulund",
    "Chembur / Sion / Wadala",
    "Thane / Ghodbunder Road",
    "Navi Mumbai / Panvel / MIDC",
    "Other MMR Location",
]

TIMELINE_OPTIONS = [
    "Immediate (Within 30 Days)",
    "1 – 3 Months",
    "3 – 6 Months",
    "6 – 12 Months",
    "Tender / Planning Stage",
]

# ---------------------------------------------------------------------------
# Helpers: Validation, Sanitization, WhatsApp, Base64 Images
# ---------------------------------------------------------------------------
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
GSTIN_RE = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$")
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


def sanitize_text(value: str, max_len: int = 500, multiline: bool = False) -> str:
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", str(value or ""))
    if multiline:
        text = "\n".join(re.sub(r"[ \t]+", " ", ln).strip() for ln in text.splitlines() if ln.strip())
    else:
        text = re.sub(r"\s+", " ", text).strip()
    return text[:max_len]


def sheet_safe(value: str) -> str:
    """Neutralize spreadsheet formula injection."""
    text = str(value or "")
    return f"'{text}" if text and text[0] in FORMULA_PREFIXES else text


def normalize_phone(raw: str) -> tuple[str | None, str | None]:
    digits = re.sub(r"\D", "", raw.strip())
    if digits.startswith("91") and len(digits) == 12:
        local = digits[2:]
        return f"+91 {local[:5]} {local[5:]}", None
    if digits.startswith("0") and len(digits) == 11:
        local = digits[1:]
        return f"+91 {local[:5]} {local[5:]}", None
    if len(digits) == 10 and digits[0] in "6789":
        return f"+91 {digits[:5]} {digits[5:]}", None
    if 8 <= len(digits) <= 13 and digits[0] in "23456789":
        return digits, None
    return None, "Please enter a valid 10-digit Indian mobile number (e.g., 98200 12345)."


def validate_form(
    name: str,
    company: str,
    phone: str,
    email: str,
    gstin: str,
    location: str,
    project_type: str,
    services: list[str],
    area_load: str,
    timeline: str,
    requirements: str,
    consent: bool,
) -> tuple[dict[str, Any] | None, list[str]]:
    errors: list[str] = []

    c_name = sanitize_text(name, 120)
    c_company = sanitize_text(company, 150)
    c_email = sanitize_text(email, 160).lower()
    c_gstin = sanitize_text(gstin, 15).upper().replace(" ", "")
    c_loc = sanitize_text(location, 150)
    c_load = sanitize_text(area_load, 100)
    c_req = sanitize_text(requirements, 2000, multiline=True)
    clean_services = [sanitize_text(s, 100) for s in services if str(s).strip()]

    c_phone, phone_err = normalize_phone(phone)
    if len(c_name) < 2:
        errors.append("Full name is required.")
    if len(c_company) < 2:
        errors.append("Company / Developer name is required.")
    if phone_err:
        errors.append(phone_err)
    if not c_email or not EMAIL_RE.match(c_email):
        errors.append("Please enter a valid email address.")
    if c_gstin and not GSTIN_RE.match(c_gstin):
        errors.append("GSTIN must be a valid 15-character code (or leave blank).")
    if not clean_services:
        errors.append("Please select at least one service.")
    if len(c_req) < 10:
        errors.append("Please share brief project requirements (minimum 10 characters).")
    if not consent:
        errors.append("Please confirm permission for our team to contact you.")

    if errors:
        return None, errors

    now = datetime.now(IST)
    ref_id = f"ABC-{now.strftime('%Y%m%d')}-{secrets.token_hex(2).upper()}"
    return {
        "ref_id": ref_id,
        "timestamp": now.strftime("%Y-%m-%d %H:%M:%S IST"),
        "name": c_name,
        "company": c_company,
        "phone": c_phone or "",
        "email": c_email,
        "gstin": c_gstin or "Not provided",
        "location": c_loc,
        "project_type": sanitize_text(project_type, 100),
        "services": ", ".join(clean_services),
        "area_load": c_load or "To be assessed",
        "timeline": sanitize_text(timeline, 80),
        "requirements": c_req,
        "status": "New Enquiry",
    }, []


def whatsapp_url(message: str) -> str:
    return f"https://wa.me/{COMPANY['whatsapp']}?text={quote(message, safe='')}"


@st.cache_data(show_spinner=False)
def img_to_data_uri(filename: str, max_width: int = 860, quality: int = 78) -> str:
    """Return a web-optimized base64 JPEG data URI without modifying assets/."""
    path = ASSETS_DIR / filename
    if not path.is_file():
        return ""
    try:
        with Image.open(path) as img:
            img = img.convert("RGB")
            if img.width > max_width:
                new_h = max(1, round(img.height * (max_width / img.width)))
                img = img.resize((max_width, new_h), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=quality, optimize=True, progressive=True)
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        return f"data:image/jpeg;base64,{b64}"
    except Exception:
        logger.warning("Could not optimize image %s; skipping inline embed.", filename)
        return ""


# ---------------------------------------------------------------------------
# Google Sheets Integration (Secrets / Env Vars)
# ---------------------------------------------------------------------------
def _extract_sheet_id(raw: str) -> str:
    match = re.search(r"/spreadsheets/d/([a-zA-Z0-9\-_]+)", raw.strip())
    return match.group(1) if match else raw.strip()


def _valid_sa_dict(info: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(info, Mapping):
        return None
    data = dict(info)
    for req_key in ("type", "project_id", "private_key", "client_email"):
        val = str(data.get(req_key, "")).strip()
        if not val or "YOUR_" in val or "your-gcp-project-id" in val:
            return None
    pk = str(data.get("private_key", ""))
    if "\\n" in pk and "\n" not in pk:
        data["private_key"] = pk.replace("\\n", "\n")
    return data


def load_sheets_credentials() -> tuple[dict[str, Any] | None, str, str]:
    """Return (service_account_dict, sheet_id, worksheet_name)."""
    sheet_id = _extract_sheet_id(_get_setting("GOOGLE_SHEET_ID"))
    worksheet_name = _get_setting("GOOGLE_WORKSHEET_NAME", "Enquiries") or "Enquiries"

    # Support structured Streamlit secrets: [google_sheets] & [gcp_service_account]
    try:
        if not sheet_id and "google_sheets" in st.secrets:
            gs = st.secrets["google_sheets"]
            if isinstance(gs, Mapping):
                sheet_id = _extract_sheet_id(str(gs.get("sheet_id", "")))
                ws = str(gs.get("worksheet_name", "")).strip()
                if ws:
                    worksheet_name = ws
        if "gcp_service_account" in st.secrets:
            sa = _valid_sa_dict(st.secrets["gcp_service_account"])
            if sa and sheet_id and "YOUR_" not in sheet_id:
                return sa, sheet_id, worksheet_name
    except Exception:
        pass

    if not sheet_id or "YOUR_" in sheet_id:
        return None, "", worksheet_name

    # Option 1: JSON string in GOOGLE_SERVICE_ACCOUNT_JSON
    raw_json = _get_setting("GOOGLE_SERVICE_ACCOUNT_JSON")
    if raw_json:
        try:
            sa = _valid_sa_dict(json.loads(raw_json))
            if sa:
                return sa, sheet_id, worksheet_name
        except json.JSONDecodeError:
            logger.error("Invalid JSON in GOOGLE_SERVICE_ACCOUNT_JSON.")
            return None, "", worksheet_name

    # Option 2: File path in GOOGLE_APPLICATION_CREDENTIALS
    cred_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "").strip()
    if cred_path and Path(cred_path).is_file():
        try:
            sa = _valid_sa_dict(json.loads(Path(cred_path).read_text(encoding="utf-8")))
            if sa:
                return sa, sheet_id, worksheet_name
        except (OSError, json.JSONDecodeError):
            logger.error("Could not load GOOGLE_APPLICATION_CREDENTIALS file.")

    return None, "", worksheet_name


def save_to_google_sheets(record: dict[str, Any]) -> tuple[bool, str]:
    """Append a sanitized enquiry row to Google Sheets. Returns (success, message)."""
    sa_info, sheet_id, worksheet_name = load_sheets_credentials()
    if not sa_info or not sheet_id:
        return (
            False,
            "Google Sheets credentials are not configured yet. Please click the WhatsApp button below to send your enquiry immediately.",
        )

    try:
        creds = Credentials.from_service_account_info(sa_info, scopes=SCOPES)
        client = gspread.authorize(creds)
        spreadsheet = client.open_by_key(sheet_id)

        try:
            ws = spreadsheet.worksheet(worksheet_name)
        except gspread.WorksheetNotFound:
            ws = spreadsheet.add_worksheet(title=worksheet_name, rows=500, cols=len(SHEET_HEADERS))
            ws.append_row(SHEET_HEADERS, value_input_option="RAW")
        else:
            if not ws.row_values(1):
                ws.append_row(SHEET_HEADERS, value_input_option="RAW")

        row = [
            sheet_safe(record["ref_id"]),
            sheet_safe(record["timestamp"]),
            sheet_safe(record["name"]),
            sheet_safe(record["company"]),
            sheet_safe(record["phone"]),
            sheet_safe(record["email"]),
            sheet_safe(record["gstin"]),
            sheet_safe(record["location"]),
            sheet_safe(record["project_type"]),
            sheet_safe(record["services"]),
            sheet_safe(record["area_load"]),
            sheet_safe(record["timeline"]),
            sheet_safe(record["requirements"]),
            sheet_safe(record["status"]),
        ]
        ws.append_row(row, value_input_option="RAW", table_range="A1")
        return True, "Your enquiry has been securely saved. Our Mumbai team will contact you within 1 business day."
    except Exception as exc:
        err_name = type(exc).__name__
        err_lower = str(exc).lower()
        logger.error("Google Sheets write failed (%s) ref=%s", err_name, record["ref_id"])
        if "403" in err_lower or "permission" in err_lower:
            return (
                False,
                "Could not save due to sheet permissions. Share the sheet with the service account email, or send your enquiry via WhatsApp below.",
            )
        if "404" in err_lower or "notfound" in err_name.lower():
            return (
                False,
                "Configured Google Sheet ID was not found. Please send your enquiry via WhatsApp below.",
            )
        return (
            False,
            "Unable to reach Google Sheets right now. Please retry shortly or send your enquiry directly on WhatsApp below.",
        )


# ---------------------------------------------------------------------------
# Theme & Styling (Navy Blue #0B1F3A · White #FFFFFF · Gold #C9A227)
# ---------------------------------------------------------------------------
WHATSAPP_SVG = (
    '<svg viewBox="0 0 32 32" width="28" height="28" fill="currentColor" aria-hidden="true">'
    '<path d="M16.004 2.667c-7.363 0-13.334 5.97-13.334 13.333 0 2.353.615 4.649 1.784 6.672'
    'L2.667 29.333l6.83-1.79a13.28 13.28 0 0 0 6.507 1.79h.006c7.362 0 13.33-5.971 13.33-13.333'
    ' 0-3.562-1.387-6.912-3.905-9.43A13.253 13.253 0 0 0 16.004 2.667zm0 24.444h-.005a11.06 11.06'
    ' 0 0 1-5.643-1.547l-.405-.24-4.053 1.062 1.082-3.95-.264-.42a11.073 11.073 0 0 1-1.696-5.916'
    'c0-6.135 4.992-11.126 11.13-11.126 2.973 0 5.768 1.158 7.87 3.262a11.055 11.055 0 0 1 3.258 7.868'
    'c0 6.136-4.992 11.127-11.274 11.127zm6.103-8.334c-.334-.167-1.979-.976-2.286-1.088-.307-.112-.53'
    '-.167-.753.168-.223.334-.864 1.087-1.06 1.31-.195.224-.39.252-.725.084-.334-.167-1.412-.52-2.69-1.66'
    '-.995-.887-1.667-1.982-1.862-2.317-.195-.335-.021-.515.146-.682.15-.15.335-.39.502-.586.168-.195'
    '.223-.334.335-.558.111-.223.055-.418-.028-.586-.084-.167-.753-1.814-1.032-2.484-.271-.651-.547-.563'
    '-.753-.573-.195-.01-.418-.012-.641-.012-.223 0-.586.084-.893.419-.307.334-1.172 1.145-1.172 2.792'
    ' 0 1.646 1.2 3.237 1.367 3.46.167.224 2.36 3.605 5.718 5.056.799.345 1.422.551 1.908.705.802.255'
    ' 1.531.219 2.108.133.643-.096 1.979-.809 2.258-1.59.279-.782.279-1.452.195-1.591-.083-.14-.306-.223'
    '-.64-.39z"/></svg>'
)


def leader_photo_html(leader: dict[str, str]) -> str:
    """Display uploaded headshot from assets/ or a polished navy-gold portrait emblem."""
    photo_uri = img_to_data_uri(leader.get("photo", ""), max_width=520, quality=82)
    if photo_uri:
        return f'<div class="abc-leader-media"><img src="{photo_uri}" alt="{html.escape(leader["name"])}" /></div>'
    initials = html.escape(leader.get("initials", "AB"))
    return (
        '<div class="abc-leader-media abc-leader-avatar" aria-hidden="true">'
        '<div class="abc-leader-ring"></div>'
        f'<span class="abc-leader-initials">{initials}</span>'
        '<span class="abc-leader-silhouette"></span>'
        "</div>"
    )


def brand_logo_html(brand: dict[str, str]) -> str:
    """Display uploaded brand logo from assets/ or crisp inline SVG wordmark."""
    logo_uri = img_to_data_uri(brand.get("logo_file", ""), max_width=360, quality=88)
    if logo_uri:
        return (
            f'<div class="abc-brand-logo-wrap">'
            f'<img src="{logo_uri}" alt="{html.escape(brand["name"])} logo" class="abc-brand-logo-img" />'
            f'</div>'
        )
    return f'<div class="abc-brand-logo-wrap">{brand["svg"]}</div>'


def render_html(markup: str) -> None:
    """Render HTML/CSS via st.html so Markdown/CommonMark can NEVER show raw code."""
    compact = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    st.html(compact)


def inject_styles(hero_uri: str) -> None:
    hero_bg = (
        f"radial-gradient(circle at 82% 28%, rgba(201,162,39,0.20) 0%, rgba(11,31,58,0) 42%), "
        f"linear-gradient(104deg, rgba(7,21,41,0.96) 0%, rgba(11,31,58,0.86) 50%, rgba(11,31,58,0.52) 100%), "
        f"url('{hero_uri}')"
        if hero_uri
        else "linear-gradient(135deg, #071529 0%, #14325B 100%)"
    )
    render_html(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        :root {{
            --navy: #0B1F3A;
            --navy-deep: #071529;
            --navy-mid: #14325B;
            --gold: #C9A227;
            --gold-light: #E6C761;
            --gold-dark: #93720E;
            --white: #FFFFFF;
            --bg: #F4F6FA;
            --text: #1B2738;
            --muted: #526174;
            --border: #DCE3EC;
            --page-pad: clamp(1rem, 2.8vw, 2.6rem);
        }}

        @keyframes fadeUp {{
            from {{ opacity: 0; transform: translateY(18px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}
        @keyframes waPulse {{
            0% {{ box-shadow: 0 0 0 0 rgba(37, 211, 102, 0.55), 0 10px 26px rgba(11, 31, 58, 0.28); }}
            70% {{ box-shadow: 0 0 0 14px rgba(37, 211, 102, 0), 0 10px 26px rgba(11, 31, 58, 0.28); }}
            100% {{ box-shadow: 0 0 0 0 rgba(37, 211, 102, 0), 0 10px 26px rgba(11, 31, 58, 0.28); }}
        }}

        *, *::before, *::after {{ box-sizing: border-box; }}

        html, body, [class*="css"] {{
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
            scroll-behavior: smooth;
            color: var(--text);
            color-scheme: light !important;
        }}

        /* Prevent OS/Streamlit dark theme from turning text white-on-light */
        .stApp {{
            background-color: var(--bg) !important;
            color: var(--text) !important;
            overflow-x: clip;
        }}
        .stApp label,
        [data-testid="stWidgetLabel"] p,
        [data-testid="stCheckbox"] p {{
            color: var(--navy) !important;
            font-weight: 600 !important;
        }}
        [data-testid="stExpander"] summary,
        [data-testid="stExpander"] summary p {{
            color: var(--navy) !important;
        }}
        header[data-testid="stHeader"] {{
            background-color: #0B1F3A !important;
            color: #E6C761 !important;
            visibility: hidden; height: 0; display: none;
        }}
        #MainMenu, footer {{ visibility: hidden; height: 0; display: none; }}
        [data-testid="stAppViewContainer"] > .main {{ padding: 0 !important; }}

        /* Full-width balanced margins at 100% laptop zoom + fluid mobile padding */
        .block-container,
        [data-testid="stMainBlockContainer"] {{
            width: 100% !important;
            max-width: 100% !important;
            padding: 0 var(--page-pad) 0 var(--page-pad) !important;
            margin: 0 auto !important;
        }}
        /* Slightly constrain ultra-wide 4K monitors only so lines stay elegant */
        @media (min-width: 1800px) {{
            .block-container, [data-testid="stMainBlockContainer"] {{
                max-width: 1720px !important;
            }}
        }}

        /* Sticky Corporate Navbar (solid navy with crisp gold brand & white links) */
        .abc-nav {{
            position: sticky; top: 0; z-index: 999;
            background-color: #0B1F3A !important;
            background: linear-gradient(90deg, #071529 0%, #0B1F3A 55%, #102B50 100%) !important;
            margin: 0 calc(-1 * var(--page-pad)) 1.15rem calc(-1 * var(--page-pad));
            padding: 0.9rem var(--page-pad);
            border-bottom: 2px solid var(--gold);
            display: flex; align-items: center; justify-content: space-between;
            flex-wrap: wrap; gap: 0.75rem 1.25rem;
            box-shadow: 0 6px 24px rgba(7,21,41,0.25);
        }}
        .abc-brand {{ display: flex; align-items: center; gap: 0.75rem; text-decoration: none !important; }}
        .abc-logo-box {{
            width: 42px; height: 42px; border-radius: 9px; flex-shrink: 0;
            background: linear-gradient(135deg, var(--gold-light), var(--gold-dark));
            color: var(--navy-deep) !important; font-weight: 800; font-size: 1.05rem; letter-spacing: -0.5px;
            display: flex; align-items: center; justify-content: center;
            box-shadow: 0 3px 12px rgba(201,162,39,0.42);
        }}
        .abc-brand-text strong {{
            color: #E6C761 !important; font-family: 'Playfair Display', serif;
            font-size: clamp(1rem, 1.3vw, 1.22rem); letter-spacing: 0.2px;
            display: block; line-height: 1.15;
        }}
        .abc-brand-text span {{
            color: #FFFFFF !important; font-size: 0.7rem; letter-spacing: 1.5px;
            text-transform: uppercase; font-weight: 600;
        }}
        .abc-nav-links {{ display: flex; align-items: center; gap: clamp(0.65rem, 1.4vw, 1.35rem); flex-wrap: wrap; }}
        .abc-nav-links a {{
            color: #FFFFFF !important; text-decoration: none !important; font-size: 0.89rem; font-weight: 600;
            transition: color 0.18s ease; white-space: nowrap;
        }}
        .abc-nav-links a:hover {{ color: #E6C761 !important; }}
        .abc-nav-cta {{
            background: linear-gradient(135deg, var(--gold-light), var(--gold)) !important;
            color: #071529 !important;
            padding: 0.5rem 1.05rem !important; border-radius: 6px;
            font-weight: 700 !important;
            box-shadow: 0 3px 12px rgba(201,162,39,0.3);
            transition: transform 0.18s ease, box-shadow 0.18s ease;
        }}
        .abc-nav-cta:hover {{
            transform: translateY(-1px);
            box-shadow: 0 6px 18px rgba(201,162,39,0.45);
            color: #071529 !important;
        }}

        /* Hero Section */
        .abc-hero {{
            background-image: {hero_bg};
            background-size: cover; background-position: center;
            border-radius: 18px;
            padding: clamp(2.4rem, 5.5vw, 4.7rem) clamp(1.5rem, 4.5vw, 4rem);
            color: var(--white);
            box-shadow: 0 24px 55px rgba(7,21,41,0.24);
            border: 1px solid rgba(201,162,39,0.34);
            margin-bottom: 1.35rem;
            position: relative; overflow: hidden;
            animation: fadeUp 0.65s ease both;
        }}
        .abc-hero::after {{
            content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 4px;
            background: linear-gradient(90deg, var(--gold-dark), var(--gold-light), var(--gold-dark));
        }}
        .abc-hero-inner {{ max-width: 780px; }}
        .abc-eyebrow {{
            display: inline-flex; align-items: center; gap: 0.5rem;
            padding: 0.36rem 0.9rem; border-radius: 999px;
            background: rgba(201,162,39,0.18); border: 1px solid rgba(230,199,97,0.58);
            color: var(--gold-light); font-size: 0.74rem; font-weight: 700;
            letter-spacing: 1.55px; text-transform: uppercase; margin-bottom: 1.2rem;
        }}
        .abc-hero h1 {{
            font-family: 'Playfair Display', serif;
            font-size: clamp(2rem, 4.2vw, 3.5rem);
            line-height: 1.12; color: var(--white);
            margin: 0 0 1.05rem 0; font-weight: 700; letter-spacing: -0.3px;
        }}
        .abc-hero h1 span {{ color: var(--gold-light); }}
        .abc-hero p {{
            font-size: clamp(0.95rem, 1.25vw, 1.1rem); line-height: 1.7; color: #E2E8F0;
            max-width: 650px; margin: 0 0 1.9rem 0;
        }}
        .abc-btn-row {{ display: flex; gap: 0.85rem; flex-wrap: wrap; align-items: center; }}
        .abc-btn-gold {{
            display: inline-flex; align-items: center; justify-content: center; gap: 0.45rem;
            background: linear-gradient(135deg, var(--gold-light), var(--gold));
            color: var(--navy-deep) !important;
            padding: 0.84rem 1.7rem; border-radius: 8px; font-weight: 700;
            text-decoration: none; font-size: 0.94rem;
            box-shadow: 0 8px 22px rgba(201,162,39,0.36);
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }}
        .abc-btn-gold:hover {{ transform: translateY(-2px); box-shadow: 0 12px 26px rgba(201,162,39,0.48); }}
        .abc-btn-outline {{
            display: inline-flex; align-items: center; justify-content: center; gap: 0.45rem;
            background: rgba(255,255,255,0.08);
            border: 1px solid rgba(255,255,255,0.48); color: var(--white) !important;
            padding: 0.82rem 1.55rem; border-radius: 8px; font-weight: 600;
            text-decoration: none; font-size: 0.94rem;
            backdrop-filter: blur(4px);
            transition: border-color 0.2s ease, color 0.2s ease, transform 0.2s ease;
        }}
        .abc-btn-outline:hover {{ border-color: var(--gold-light); color: var(--gold-light) !important; transform: translateY(-2px); }}
        .abc-btn-wa {{
            display: inline-flex; align-items: center; justify-content: center; gap: 0.5rem;
            background: #16A34A; color: var(--white) !important;
            padding: 0.8rem 1.5rem; border-radius: 8px; font-weight: 700;
            text-decoration: none; font-size: 0.93rem;
            transition: background 0.2s ease, transform 0.2s ease;
        }}
        .abc-btn-wa:hover {{ background: #15803D; transform: translateY(-2px); }}
        .abc-hero-trust {{
            display: flex; flex-wrap: wrap; gap: 0.65rem 1.6rem;
            margin-top: 2rem; padding-top: 1.25rem;
            border-top: 1px solid rgba(255,255,255,0.16);
            font-size: 0.82rem; color: #CBD5E1; font-weight: 500;
        }}
        .abc-hero-trust span strong {{ color: var(--gold-light); }}

        /* Stats Strip */
        .abc-stats {{
            display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.75rem;
            background: var(--white); border-radius: 14px; padding: 1.4rem 1.25rem;
            border: 1px solid var(--border); box-shadow: 0 10px 26px rgba(11,31,58,0.06);
            margin-bottom: 2.2rem; animation: fadeUp 0.75s ease 0.08s both;
        }}
        .abc-stat {{ text-align: center; padding: 0.3rem 0.6rem; border-right: 1px solid #EEF2F7; }}
        .abc-stat:last-child {{ border-right: none; }}
        .abc-stat-val {{
            font-family: 'Playfair Display', serif; font-size: clamp(1.55rem, 2.5vw, 2.15rem);
            color: var(--navy); font-weight: 700; line-height: 1.1;
        }}
        .abc-stat-lbl {{ font-size: 0.82rem; font-weight: 700; color: var(--gold-dark); margin-top: 0.28rem; }}
        .abc-stat-sub {{ font-size: 0.75rem; color: var(--muted); }}

        /* Section Headings */
        .abc-sec-head {{ margin: 2.85rem 0 1.35rem 0; padding-top: 0.6rem; scroll-margin-top: 84px; }}
        .abc-sec-kicker {{
            color: var(--gold-dark); font-size: 0.75rem; font-weight: 700;
            letter-spacing: 1.8px; text-transform: uppercase; margin-bottom: 0.32rem;
        }}
        .abc-sec-title {{
            font-family: 'Playfair Display', serif !important;
            font-size: clamp(1.55rem, 2.6vw, 2.25rem);
            color: #A67C00 !important;
            margin: 0 0 0.4rem 0; font-weight: 700; line-height: 1.18;
        }}
        .abc-sec-sub {{ color: var(--muted); font-size: 0.96rem; margin: 0; max-width: 740px; line-height: 1.6; }}
        .abc-gold-rule {{ width: 64px; height: 3px; background: linear-gradient(90deg, var(--gold), var(--gold-light)); border-radius: 2px; margin-top: 0.7rem; }}

        /* Services CSS Grid (perfect responsive equal-height cards) */
        .abc-services-grid {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 1.25rem;
        }}
        .abc-card {{
            background: var(--white); border: 1px solid var(--border);
            border-top: 3px solid var(--navy); border-radius: 12px;
            padding: 1.5rem;
            box-shadow: 0 6px 20px rgba(11,31,58,0.045);
            transition: transform 0.22s ease, border-top-color 0.22s ease, box-shadow 0.22s ease;
            display: flex; flex-direction: column;
        }}
        .abc-card:hover {{
            transform: translateY(-4px);
            border-top-color: var(--gold);
            box-shadow: 0 16px 32px rgba(11,31,58,0.1);
        }}
        .abc-card-head {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.85rem; }}
        .abc-icon {{
            width: 44px; height: 44px; border-radius: 10px;
            background: #F1F5F9; border: 1px solid #E2E8F0;
            display: inline-flex; align-items: center; justify-content: center;
            font-size: 1.35rem;
        }}
        .abc-pill {{
            background: #F7F1DF; color: var(--gold-dark); border: 1px solid #E6D295;
            padding: 0.22rem 0.65rem; border-radius: 999px; font-size: 0.71rem; font-weight: 700;
            letter-spacing: 0.4px;
        }}
        .abc-card h3 {{ color: var(--navy); font-size: 1.09rem; margin: 0 0 0.45rem 0; font-weight: 700; }}
        .abc-card p {{ color: var(--muted); font-size: 0.89rem; line-height: 1.58; margin: 0 0 0.8rem 0; }}
        .abc-card ul {{ margin: 0; padding-left: 1.15rem; color: var(--text); font-size: 0.85rem; line-height: 1.65; }}

        /* Engineering Craftsmanship Visual Strip (3 balanced electrical photos) */
        .abc-visuals-grid {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 1.25rem;
            margin-top: 1.4rem;
        }}
        .abc-vis-card {{
            background: var(--white); border-radius: 14px; overflow: hidden;
            border: 1px solid var(--border); box-shadow: 0 8px 22px rgba(11,31,58,0.06);
            transition: transform 0.25s ease, box-shadow 0.25s ease;
        }}
        .abc-vis-card:hover {{ transform: translateY(-4px); box-shadow: 0 18px 34px rgba(11,31,58,0.12); }}
        .abc-vis-img-wrap {{ overflow: hidden; aspect-ratio: 16 / 10; background: var(--navy); }}
        .abc-vis-img-wrap img {{
            width: 100%; height: 100%; object-fit: cover; display: block;
            transition: transform 0.45s ease;
        }}
        .abc-vis-card:hover .abc-vis-img-wrap img {{ transform: scale(1.05); }}
        .abc-vis-body {{ padding: 1.05rem 1.2rem 1.2rem 1.2rem; }}
        .abc-vis-body h4 {{ color: var(--navy); font-size: 0.98rem; margin: 0 0 0.3rem 0; font-weight: 700; }}
        .abc-vis-body p {{ color: var(--muted); font-size: 0.83rem; line-height: 1.5; margin: 0; }}

        /* Retail Brand Client Showcase */
        .abc-clients-panel {{
            background: linear-gradient(180deg, #FFFFFF 0%, #F8FAFC 100%);
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: clamp(1.3rem, 2.5vw, 2rem);
            box-shadow: 0 10px 28px rgba(11,31,58,0.05);
        }}
        .abc-brands-grid {{
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 1rem;
        }}
        .abc-brand-card {{
            background: var(--white); border: 1px solid var(--border);
            border-radius: 12px; padding: 1.35rem 1rem; text-align: center;
            transition: transform 0.22s ease, border-color 0.22s ease, box-shadow 0.22s ease;
            position: relative;
        }}
        .abc-brand-card:hover {{
            transform: translateY(-3px);
            border-color: var(--gold);
            box-shadow: 0 12px 26px rgba(11,31,58,0.09);
        }}
        .abc-brand-logo-wrap {{
            display: flex; align-items: center; justify-content: center;
            min-height: 54px; margin-bottom: 0.72rem;
        }}
        .abc-brand-logo-wrap svg {{
            max-width: 100%; height: auto; display: block;
            filter: drop-shadow(0 3px 8px rgba(11,31,58,0.08));
        }}
        .abc-brand-logo-img {{
            max-width: 148px; max-height: 46px; object-fit: contain; display: block;
        }}
        .abc-brand-card h4 {{ color: var(--navy); font-size: 1.02rem; font-weight: 700; margin: 0 0 0.22rem 0; }}
        .abc-brand-tag {{ color: var(--gold-dark); font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.8px; margin-bottom: 0.3rem; }}
        .abc-brand-scope {{ color: var(--muted); font-size: 0.79rem; line-height: 1.4; }}
        .abc-clients-note {{
            margin-top: 1.1rem; text-align: center;
            font-size: 0.78rem; color: var(--muted); font-style: italic;
        }}

        /* Meet Our Leadership */
        .abc-leader-grid {{
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 1.25rem;
        }}
        .abc-leader-card {{
            background: var(--white); border: 1px solid var(--border);
            border-radius: 14px; overflow: hidden;
            box-shadow: 0 8px 24px rgba(11,31,58,0.06);
            display: flex; flex-direction: column;
            transition: transform 0.24s ease, box-shadow 0.24s ease, border-color 0.24s ease;
        }}
        .abc-leader-card:hover {{
            transform: translateY(-5px);
            border-color: var(--gold);
            box-shadow: 0 18px 36px rgba(11,31,58,0.12);
        }}
        .abc-leader-media {{
            aspect-ratio: 4 / 3; width: 100%; overflow: hidden;
            background: linear-gradient(145deg, var(--navy-deep) 0%, var(--navy-mid) 100%);
            border-bottom: 3px solid var(--gold);
        }}
        .abc-leader-media img {{ width: 100%; height: 100%; object-fit: cover; object-position: top center; display: block; }}
        .abc-leader-avatar {{
            position: relative; display: flex; flex-direction: column;
            align-items: center; justify-content: center;
        }}
        .abc-leader-ring {{
            width: 82px; height: 82px; border-radius: 50%;
            border: 2px solid rgba(230,199,97,0.75);
            background: radial-gradient(circle, rgba(201,162,39,0.22) 0%, rgba(7,21,41,0.5) 100%);
            position: relative; z-index: 1;
        }}
        .abc-leader-initials {{
            position: absolute; z-index: 2;
            font-family: 'Playfair Display', serif;
            font-size: 1.75rem; font-weight: 700; color: var(--gold-light);
            letter-spacing: 1px;
        }}
        .abc-leader-silhouette {{
            position: absolute; bottom: -26px; width: 136px; height: 56px;
            border-radius: 999px 999px 0 0;
            background: rgba(255,255,255,0.06);
            border-top: 1px solid rgba(230,199,97,0.28);
        }}
        .abc-leader-body {{ padding: 1.2rem 1.25rem 1.35rem 1.25rem; display: flex; flex-direction: column; flex: 1; }}
        .abc-leader-role {{
            color: var(--gold-dark); font-size: 0.74rem; font-weight: 800;
            text-transform: uppercase; letter-spacing: 0.9px; margin-bottom: 0.25rem;
        }}
        .abc-leader-body h3 {{
            font-family: 'Playfair Display', serif; color: var(--navy);
            font-size: 1.2rem; margin: 0 0 0.55rem 0; font-weight: 700;
        }}
        .abc-leader-body p {{ color: var(--muted); font-size: 0.85rem; line-height: 1.58; margin: 0 0 0.9rem 0; flex: 1; }}
        .abc-leader-foot {{
            display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.4rem;
            padding-top: 0.7rem; border-top: 1px solid #EEF2F7;
            font-size: 0.74rem; font-weight: 700; color: var(--navy);
        }}
        .abc-leader-foot span {{ color: var(--gold-dark); }}

        /* Testimonials CSS Grid */
        .abc-quotes-grid {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 1.25rem;
        }}
        .abc-quote {{
            background: var(--white); border: 1px solid var(--border);
            border-left: 4px solid var(--gold); border-radius: 12px;
            padding: 1.45rem 1.5rem;
            box-shadow: 0 6px 20px rgba(11,31,58,0.045);
            display: flex; flex-direction: column; justify-content: space-between;
            transition: transform 0.22s ease, box-shadow 0.22s ease;
        }}
        .abc-quote:hover {{ transform: translateY(-3px); box-shadow: 0 14px 28px rgba(11,31,58,0.09); }}
        .abc-quote p {{ color: var(--text); font-size: 0.92rem; line-height: 1.66; font-style: italic; margin: 0 0 1rem 0; }}
        .abc-quote strong {{ color: var(--navy); font-size: 0.91rem; display: block; }}
        .abc-quote span {{ color: var(--muted); font-size: 0.79rem; }}

        /* GST Panel */
        .abc-gst-box {{
            background: linear-gradient(135deg, var(--navy-deep) 0%, var(--navy-mid) 100%);
            color: var(--white); border-radius: 16px;
            padding: clamp(1.3rem, 2.5vw, 2.1rem);
            border: 1px solid rgba(201,162,39,0.44);
            box-shadow: 0 14px 34px rgba(7,21,41,0.18);
        }}
        .abc-gst-grid {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1rem; margin-top: 1.15rem; }}
        .abc-gst-item {{
            background: rgba(255,255,255,0.07); border: 1px solid rgba(255,255,255,0.14);
            border-radius: 10px; padding: 0.95rem 1.05rem;
        }}
        .abc-gst-item small {{ color: var(--gold-light); font-size: 0.71rem; text-transform: uppercase; letter-spacing: 0.95px; font-weight: 700; }}
        .abc-gst-item div {{ color: var(--white); font-size: 0.96rem; font-weight: 600; margin-top: 0.22rem; word-break: break-word; }}

        /* Enquiry Form & Contact Desk */
        div[data-testid="stForm"] {{
            background: var(--white); border: 1px solid var(--border);
            border-top: 4px solid var(--gold); border-radius: 14px;
            padding: clamp(1.1rem, 2.2vw, 1.85rem);
            box-shadow: 0 12px 30px rgba(11,31,58,0.07);
        }}
        div[data-testid="stFormSubmitButton"] button {{
            background: linear-gradient(135deg, var(--navy) 0%, var(--navy-mid) 100%) !important;
            color: var(--white) !important; border: 1px solid var(--gold) !important;
            border-radius: 8px !important; padding: 0.72rem 1.4rem !important;
            font-weight: 700 !important; font-size: 0.96rem !important;
            width: 100%; transition: all 0.2s ease;
        }}
        div[data-testid="stFormSubmitButton"] button:hover {{
            background: linear-gradient(135deg, var(--gold-light) 0%, var(--gold) 100%) !important;
            color: var(--navy-deep) !important;
        }}
        .abc-contact-card {{
            background: linear-gradient(160deg, var(--navy-deep) 0%, var(--navy-mid) 100%);
            color: var(--white); border-radius: 14px;
            padding: 1.75rem; border: 1px solid rgba(201,162,39,0.42);
            box-shadow: 0 14px 30px rgba(7,21,41,0.16);
        }}
        .abc-contact-card h3 {{ font-family: 'Playfair Display', serif; color: var(--gold-light); margin: 0 0 0.8rem 0; font-size: 1.35rem; }}
        .abc-contact-card p {{ color: #E2E8F0; font-size: 0.9rem; line-height: 1.62; margin: 0 0 0.78rem 0; }}
        .abc-contact-card a {{ color: var(--gold-light); text-decoration: none; }}

        /* Footer */
        .abc-footer {{
            margin: 3.2rem calc(-1 * var(--page-pad)) 0 calc(-1 * var(--page-pad));
            padding: 2rem var(--page-pad);
            background: var(--navy-deep); color: #CBD5E1;
            border-top: 3px solid var(--gold); text-align: center; font-size: 0.84rem;
            line-height: 1.7;
        }}
        .abc-footer strong {{ color: var(--white); }}

        /* Floating WhatsApp ICON-ONLY Button */
        .abc-wa-fab {{
            position: fixed; bottom: 22px; right: 22px; z-index: 9999;
            width: 58px; height: 58px; border-radius: 50%;
            background: #25D366; color: #FFFFFF !important;
            display: flex; align-items: center; justify-content: center;
            text-decoration: none;
            border: 2.5px solid #FFFFFF;
            animation: waPulse 2.6s infinite;
            transition: transform 0.2s ease, background 0.2s ease;
        }}
        .abc-wa-fab:hover {{
            background: #1EB858; transform: scale(1.08);
            color: #FFFFFF !important;
        }}

        /* Tablet Breakpoint (<= 1120px) */
        @media (max-width: 1120px) {{
            .abc-leader-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
            .abc-brands-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
            .abc-services-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
            .abc-visuals-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
            .abc-quotes-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
        }}

        /* Tablet Portrait / Small Laptop (<= 880px) */
        @media (max-width: 880px) {{
            .abc-stats {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
            .abc-stat {{ border-right: none; border-bottom: 1px solid #EEF2F7; padding-bottom: 0.7rem; }}
            .abc-stat:nth-last-child(-n+2) {{ border-bottom: none; padding-bottom: 0.25rem; }}
            .abc-gst-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
            /* Force Streamlit columns (Enquiry Form + Contact Desk) to stack cleanly on tablets */
            [data-testid="stHorizontalBlock"] {{
                flex-direction: column !important;
                gap: 1rem !important;
            }}
            [data-testid="stHorizontalBlock"] > [data-testid="column"],
            [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{
                width: 100% !important;
                flex: 1 1 100% !important;
                min-width: 100% !important;
            }}
        }}

        /* Smartphone Breakpoint (<= 600px) */
        @media (max-width: 600px) {{
            .abc-nav {{ flex-direction: column; align-items: flex-start; padding: 0.75rem var(--page-pad); gap: 0.6rem; }}
            .abc-nav-links {{ width: 100%; justify-content: space-between; gap: 0.55rem 0.85rem; }}
            .abc-nav-links a {{ font-size: 0.82rem; }}
            .abc-services-grid,
            .abc-visuals-grid,
            .abc-leader-grid,
            .abc-quotes-grid,
            .abc-gst-grid {{ grid-template-columns: 1fr; }}
            .abc-brands-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.75rem; }}
            .abc-brand-card {{ padding: 1rem 0.65rem; }}
            .abc-hero-trust {{ gap: 0.5rem 1rem; font-size: 0.78rem; }}
            .abc-btn-row a {{ width: 100%; }}
            .abc-wa-fab {{ width: 52px; height: 52px; bottom: 16px; right: 16px; }}
        }}

        @media (prefers-reduced-motion: reduce) {{
            .abc-hero, .abc-stats, .abc-wa-fab {{ animation: none !important; }}
            * {{ transition: none !important; scroll-behavior: auto !important; }}
        }}
        </style>
        """
    )


def section_heading(anchor: str, kicker: str, title: str, subtitle: str) -> None:
    render_html(
        f"""
        <div id="{html.escape(anchor)}" class="abc-sec-head">
            <div class="abc-sec-kicker">{html.escape(kicker)}</div>
            <h2 class="abc-sec-title">{html.escape(title)}</h2>
            <p class="abc-sec-sub">{html.escape(subtitle)}</p>
            <div class="abc-gold-rule"></div>
        </div>
        """
    )


# ---------------------------------------------------------------------------
# Main Application
# ---------------------------------------------------------------------------
def main() -> None:
    st.set_page_config(
        page_title="ABC Electrical Contractors | Mumbai HT/LT Turnkey Experts",
        page_icon="⚡",
        layout="wide",
        initial_sidebar_state="collapsed",
    )

    hero_uri = img_to_data_uri("hero_skyline.jpg", max_width=1440, quality=80)
    inject_styles(hero_uri)

    general_wa_link = whatsapp_url(
        "Hello ABC Electrical Contractors, I would like to discuss an electrical contracting project in Mumbai."
    )

    # Top Sticky Navbar
    render_html(
        f"""
        <div class="abc-nav">
            <a class="abc-brand" href="#top">
                <div class="abc-logo-box">AB</div>
                <div class="abc-brand-text">
                    <strong>{html.escape(COMPANY['name'])}</strong>
                    <span>Mumbai · Est. {COMPANY['established']}</span>
                </div>
            </a>
            <div class="abc-nav-links">
                <a href="#services">Services</a>
                <a href="#clients">Clients</a>
                <a href="#leadership">Leadership</a>
                <a href="#testimonials">Testimonials</a>
                <a href="#gst">GST Details</a>
                <a href="#enquiry" class="abc-nav-cta">Request Quote</a>
            </div>
        </div>
        """
    )

    # Upgraded Executive Hero Section
    render_html(
        f"""
        <div id="top" class="abc-hero">
            <div class="abc-hero-inner">
                <div class="abc-eyebrow">Licensed Class 'A' Electrical Contractors · Mumbai &amp; MMR</div>
                <h1>Powering Mumbai's <span>Flagship Retail</span> &amp; Skyline</h1>
                <p>{html.escape(COMPANY['tagline'])}. Trusted by national fashion retailers, corporate towers, and real-estate developers for rapid, zero-snag, GST-compliant execution.</p>
                <div class="abc-btn-row">
                    <a class="abc-btn-gold" href="#enquiry">Request Project Quotation</a>
                    <a class="abc-btn-outline" href="#clients">Our Retail Clients</a>
                    <a class="abc-btn-outline" href="#leadership">Meet Leadership</a>
                </div>
                <div class="abc-hero-trust">
                    <span><strong>✓</strong> PWD Class 'A' Licensed</span>
                    <span><strong>✓</strong> ISO 9001 &amp; 45001 Certified</span>
                    <span><strong>✓</strong> Adani · Tata Power · BEST · MSEDCL</span>
                    <span><strong>✓</strong> 100% GST-Ready Billing</span>
                </div>
            </div>
        </div>
        """
    )

    # Key Credentials Strip
    render_html(
        """
        <div class="abc-stats">
            <div class="abc-stat">
                <div class="abc-stat-val">18+</div>
                <div class="abc-stat-lbl">Years Experience</div>
                <div class="abc-stat-sub">Serving Mumbai &amp; MMR</div>
            </div>
            <div class="abc-stat">
                <div class="abc-stat-val">140+</div>
                <div class="abc-stat-lbl">Mandates Delivered</div>
                <div class="abc-stat-sub">Retail &amp; Commercial</div>
            </div>
            <div class="abc-stat">
                <div class="abc-stat-val">85 MW</div>
                <div class="abc-stat-lbl">Load Commissioned</div>
                <div class="abc-stat-sub">HT / LT up to 33 kV</div>
            </div>
            <div class="abc-stat">
                <div class="abc-stat-val">100%</div>
                <div class="abc-stat-lbl">GST &amp; IS Compliant</div>
                <div class="abc-stat-sub">Transparent BOQ Billing</div>
            </div>
        </div>
        """
    )

    # Services Section (Pure CSS Grid for flawless responsiveness)
    section_heading(
        "services",
        "Our Expertise",
        "End-to-End Electrical Contracting Services",
        "Single-point accountability from HT substations and custom switchgear panels to showroom lighting, risers, earthing, and AMC.",
    )
    service_cards_html = "".join(
        f"""
        <div class="abc-card">
            <div class="abc-card-head">
                <span class="abc-icon">{svc['icon']}</span>
                <span class="abc-pill">{html.escape(svc['sac'])}</span>
            </div>
            <h3>{html.escape(svc['title'])}</h3>
            <p>{html.escape(svc['desc'])}</p>
            <ul>{''.join(f'<li>{html.escape(pt)}</li>' for pt in svc['points'])}</ul>
        </div>
        """
        for svc in SERVICES
    )
    render_html(f'<div class="abc-services-grid">{service_cards_html}</div>')

    # Professional Electrical Imagery Band (reusing existing assets/)
    visuals_html = "".join(
        f"""
        <div class="abc-vis-card">
            <div class="abc-vis-img-wrap">
                <img src="{img_to_data_uri(v['image'], max_width=820, quality=78)}" alt="{html.escape(v['label'])}" />
            </div>
            <div class="abc-vis-body">
                <h4>{html.escape(v['label'])}</h4>
                <p>{html.escape(v['caption'])}</p>
            </div>
        </div>
        """
        for v in ENGINEERING_VISUALS
        if img_to_data_uri(v["image"], max_width=820, quality=78)
    )
    render_html(f'<div class="abc-visuals-grid">{visuals_html}</div>')

    # Retail Brands Client Showcase
    section_heading(
        "clients",
        "Client References",
        "Trusted by India's Leading Retail Brands",
        "Fast-track showroom electrification, track lighting, switchgear, and multi-store rollout support for prominent retail chains across Mumbai & MMR.",
    )
    brand_cards_html = "".join(
        f"""
        <div class="abc-brand-card">
            {brand_logo_html(b)}
            <h4>{html.escape(b['name'])}</h4>
            <div class="abc-brand-tag">{html.escape(b['tag'])}</div>
            <div class="abc-brand-scope">{html.escape(b['scope'])}</div>
        </div>
        """
        for b in RETAIL_BRANDS
    )
    render_html(
        f"""
        <div class="abc-clients-panel">
            <div class="abc-brands-grid">{brand_cards_html}</div>
            <div class="abc-clients-note">Representative retail brand references — replace or edit in <code>RETAIL_BRANDS</code> inside <code>app.py</code> with verified client engagements before launch.</div>
        </div>
        """
    )

    # Meet Our Leadership Section
    section_heading(
        "leadership",
        "Executive Team",
        "Meet Our Leadership",
        "Experienced engineering leaders committed to safety, transparent governance, and timely handover on every retail and commercial mandate.",
    )
    leader_cards_html = "".join(
        f"""
        <div class="abc-leader-card">
            {leader_photo_html(leader)}
            <div class="abc-leader-body">
                <div class="abc-leader-role">{html.escape(leader['designation'])}</div>
                <h3>{html.escape(leader['name'])}</h3>
                <p>{html.escape(leader['bio'])}</p>
                <div class="abc-leader-foot">
                    <div>{html.escape(leader['experience'])}</div>
                    <span>{html.escape(leader['focus'])}</span>
                </div>
            </div>
        </div>
        """
        for leader in LEADERSHIP
    )
    render_html(f'<div class="abc-leader-grid">{leader_cards_html}</div>')

    # Testimonials Section (Pure CSS Grid)
    section_heading(
        "testimonials",
        "Client Trust",
        "What Clients & Consultants Say",
        "Long-term partnerships built on timely handover, clean execution, and transparent billing.",
    )
    quotes_html = "".join(
        f"""
        <div class="abc-quote">
            <p>“{html.escape(item['quote'])}”</p>
            <div>
                <strong>{html.escape(item['name'])}</strong>
                <span>{html.escape(item['role'])}</span>
            </div>
        </div>
        """
        for item in TESTIMONIALS
    )
    render_html(f'<div class="abc-quotes-grid">{quotes_html}</div>')

    # GST & Statutory Details Section
    section_heading(
        "gst",
        "Compliance & Billing",
        "GST & Statutory Registration Details",
        "Full GST-compliant invoicing with measurement-sheet backed RA bills for builder and developer accounts.",
    )
    render_html(
        f"""
        <div class="abc-gst-box">
            <div style="font-size:0.78rem;letter-spacing:1.3px;text-transform:uppercase;color:#E2BE4D;font-weight:700;">
                Registered Contractor Credentials (Sample — Update Before Live Launch)
            </div>
            <div class="abc-gst-grid">
                <div class="abc-gst-item"><small>GSTIN</small><div>{html.escape(COMPANY['gstin'])}</div></div>
                <div class="abc-gst-item"><small>PAN</small><div>{html.escape(COMPANY['pan'])}</div></div>
                <div class="abc-gst-item"><small>State Code</small><div>{html.escape(COMPANY['state_code'])}</div></div>
                <div class="abc-gst-item"><small>PWD License</small><div>{html.escape(COMPANY['license'])}</div></div>
                <div class="abc-gst-item"><small>MSME / Udyam</small><div>{html.escape(COMPANY['msme'])}</div></div>
                <div class="abc-gst-item"><small>Quality &amp; Safety</small><div>{html.escape(COMPANY['iso'])}</div></div>
            </div>
        </div>
        """
    )
    render_html("<div style='height:0.8rem'></div>")
    with st.expander("View Applicable SAC Codes & GST Billing Summary"):
        st.table(
            [
                {"SAC Code": code, "Category": cat, "Typical Scope": desc, "GST Rate": rate}
                for code, cat, desc, rate in SAC_CODES
            ]
        )

    # Client Enquiry Form Section
    section_heading(
        "enquiry",
        "Get In Touch",
        "Request a Quotation or Site Visit",
        "Share your project details below. Every enquiry is securely saved to our cloud sheet and acknowledged by our Mumbai estimation team.",
    )

    form_col, info_col = st.columns([1.65, 1], gap="large")

    with form_col:
        with st.form("client_enquiry_form", clear_on_submit=False):
            r1c1, r1c2 = st.columns(2)
            with r1c1:
                c_name = st.text_input("Full Name *", placeholder="e.g., Rohan Patil")
            with r1c2:
                c_company = st.text_input("Company / Developer *", placeholder="e.g., Skyline Realty LLP")

            r2c1, r2c2 = st.columns(2)
            with r2c1:
                c_phone = st.text_input("Phone / WhatsApp *", placeholder="e.g., 98200 12345")
            with r2c2:
                c_email = st.text_input("Business Email *", placeholder="name@company.com")

            r3c1, r3c2 = st.columns(2)
            with r3c1:
                c_location = st.selectbox("Project Location *", options=MUMBAI_LOCATIONS)
            with r3c2:
                c_type = st.selectbox("Project Type *", options=PROJECT_TYPES)

            c_services = st.multiselect(
                "Services Required *",
                options=SERVICE_OPTIONS,
                default=["HT & LT Turnkey Electrification"],
            )

            r4c1, r4c2, r4c3 = st.columns(3)
            with r4c1:
                c_load = st.text_input("Area / Load (optional)", placeholder="e.g., 1.5 Lakh sqft / 1.2 MVA")
            with r4c2:
                c_timeline = st.selectbox("Target Timeline", options=TIMELINE_OPTIONS)
            with r4c3:
                c_gstin = st.text_input("Client GSTIN (optional)", placeholder="27AAAAA0000A1Z5")

            c_requirements = st.text_area(
                "Project Requirements / BOQ Notes *",
                placeholder="Briefly describe number of floors, scope of work, tender stage, or preferred site-visit window...",
                height=110,
            )

            consent = st.checkbox(
                "I authorize ABC Electrical Contractors to contact me via phone, email, or WhatsApp regarding this enquiry."
            )
            submitted = st.form_submit_button("Submit Quotation Enquiry")

        if submitted:
            record, errors = validate_form(
                name=c_name,
                company=c_company,
                phone=c_phone,
                email=c_email,
                gstin=c_gstin,
                location=c_location,
                project_type=c_type,
                services=c_services,
                area_load=c_load,
                timeline=c_timeline,
                requirements=c_requirements,
                consent=consent,
            )
            if errors:
                for err in errors:
                    st.error(err)
            elif record is not None:
                wa_msg = (
                    f"Hello ABC Electrical Contractors,\n"
                    f"Enquiry Ref: {record['ref_id']}\n"
                    f"Name: {record['name']} ({record['company']})\n"
                    f"Phone: {record['phone']} | Email: {record['email']}\n"
                    f"Location: {record['location']}\n"
                    f"Type: {record['project_type']}\n"
                    f"Services: {record['services']}\n"
                    f"Area/Load: {record['area_load']} | Timeline: {record['timeline']}\n"
                    f"Notes: {record['requirements']}"
                )
                wa_enquiry_link = whatsapp_url(wa_msg)

                with st.spinner("Securely saving your enquiry..."):
                    saved, msg = save_to_google_sheets(record)

                if saved:
                    st.success(f"**Thank you! Enquiry Reference: `{record['ref_id']}`**\n\n{msg}")
                    render_html(
                        f'<a class="abc-btn-wa" href="{html.escape(wa_enquiry_link)}" target="_blank" rel="noopener">Also Send Summary on WhatsApp</a>'
                    )
                else:
                    st.warning(f"**Reference `{record['ref_id']}`** — {msg}")
                    render_html(
                        f'<a class="abc-btn-wa" href="{html.escape(wa_enquiry_link)}" target="_blank" rel="noopener">Send Pre-Filled Enquiry on WhatsApp</a>'
                    )

    with info_col:
        render_html(
            f"""
            <div class="abc-contact-card">
                <h3>Direct Mumbai Desk</h3>
                <p><strong>📍 Registered Office</strong><br>{html.escape(COMPANY['address'])}</p>
                <p><strong>📞 Phone / WhatsApp</strong><br><a href="tel:{html.escape(COMPANY['phone'])}">{html.escape(COMPANY['phone'])}</a></p>
                <p><strong>✉️ Email</strong><br><a href="mailto:{html.escape(COMPANY['email'])}">{html.escape(COMPANY['email'])}</a></p>
                <p><strong>🕒 Business Hours</strong><br>{html.escape(COMPANY['hours'])}</p>
                <div style="margin-top:1.15rem;">
                    <a class="abc-btn-wa" style="width:100%;text-align:center;box-sizing:border-box;" href="{html.escape(general_wa_link)}" target="_blank" rel="noopener">
                        💬 Quick WhatsApp Chat
                    </a>
                </div>
            </div>
            """
        )

    # Floating WhatsApp Logo Icon-Only Button
    render_html(
        f'<a class="abc-wa-fab" href="{html.escape(general_wa_link)}" target="_blank" rel="noopener" aria-label="Chat on WhatsApp" title="Chat on WhatsApp">{WHATSAPP_SVG}</a>'
    )

    # Footer
    render_html(
        f"""
        <div class="abc-footer">
            <strong>{html.escape(COMPANY['name'])}</strong> · {html.escape(COMPANY['city'])}<br>
            GSTIN: {html.escape(COMPANY['gstin'])} · {html.escape(COMPANY['iso'])}<br>
            <span style="color:#94A3B8;font-size:0.78rem;">© {datetime.now(IST).year} {html.escape(COMPANY['name'])}. All rights reserved.</span>
        </div>
        """
    )


if __name__ == "__main__":
    main()

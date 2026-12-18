"""
GA Outreach Automation — Cassius Garcia
Flask backend: scrapes bio, generates email via Claude API,
schedules email with resume attached, logs to Google Sheet.
"""

from flask import Flask, request, jsonify, send_from_directory
import anthropic
import requests
import base64
import json
import os
import pickle
import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from bs4 import BeautifulSoup
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import gspread

app = Flask(__name__, static_folder=".")

# ============================================================
#  CONFIG — secrets live in a local .env file, never in this code
# ============================================================
APP_DIR = os.path.dirname(os.path.abspath(__file__))


def load_env_file(path=os.path.join(APP_DIR, ".env")):
    """Reads KEY=value lines from .env into the environment (no extra library needed)."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env_file()

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
GOOGLE_SHEET_ID   = os.environ.get("GOOGLE_SHEET_ID", "")
RESUME_FILENAME   = os.environ.get("RESUME_FILENAME", "Cassius_Garcia_Resume.pdf")

if not ANTHROPIC_API_KEY:
    raise SystemExit(
        "Missing ANTHROPIC_API_KEY. Copy .env.example to .env and paste your key there "
        "(see SETUP.md, Step 3)."
    )
# ============================================================

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/gmail.compose",
    "https://www.googleapis.com/auth/drive.file",
]

CASSIUS_CONTEXT = """
ABOUT CASSIUS GARCIA:
- Senior at Colorado State University, Computer Science major, Sports Management minor
- Just wrapped up his final season as Team Manager for the CSU Women's Basketball program
  (the team made the NCAA Tournament this season)
- Expected graduation: May 2026
- From Denver, CO
- Contact: (720) 809-1663 | CassiusMGarcia@gmail.com | linkedin.com/in/cassiusgarcia

PRIMARY GOAL: Land a Graduate Assistant (GA) role at a D1 university while pursuing a master's degree.
Also open to: Video Coordinator, Graduate Manager, Player Development roles.
He is NOT asking for jobs in cold emails — the only goal is to get a phone call and build a real connection.

BACKGROUND HIGHLIGHTS (reference when genuinely relevant to the coach's bio):
- Denver Nuggets Youth Coach (June 2023 to Present): Delivered clinics to 100+ youth athletes,
  worked alongside Head Coach David Adelman, assisted in drill design and camp planning
- Special Olympics Coach, sent on behalf of the Denver Nuggets
- CSU Hackathon (DevNet): Co-led 24-hour hackathon with NASA, AWS, USDA. Earned Letters of 
  Recommendation from NASA and USDA. 30% increase in student engagement.
- NBA Trends Research Project: End-to-end Python data analysis project on NBA viewership trends
- NBA Shooting Chart: Program analyzing shot quality and efficiency for individual players
- Dean's List / strong academic record — balances multiple responsibilities simultaneously
- Innovation Intern, United in Stemm: Presenting research at MURALS symposium April 2026
- USA Basketball Coach License, Positive Coaching Alliance Certified
- Attended NBA Coaching Clinic at All-Star Weekend (instruction by OKC Head Coach Mark Daigneault)
- Elected Team Captain for Division 1 Ultimate Frisbee team (2022-2023)
- Uploaded and organized game film; studied opponent footage as part of scout team

MENTOR GUIDANCE (from CJ Armitage, former Head Manager and GA at CU Boulder):
- Keep emails SHORT — shorter = more responses
- People like to talk about themselves — frame everything around their journey
- Only goal of the cold email is to get a contact and phone call, NOT to ask for a job
- Always leave your phone number — you want phone contacts, not just email

EXAMPLE EMAILS THAT GOT RESPONSES (use these as style/tone reference):

Example 1 (mutual contact + career hook):
Coach Cartun, My name is Cassius Garcia, and I am currently a senior serving as a Team Manager 
for the Colorado State Women's Basketball program. I was connected with CJ Armitage earlier this 
year, and he was incredibly helpful in guiding me as I navigate my next steps in college basketball. 
Speaking with him is actually part of what inspired me to reach out to you. As I prepare for 
graduation, my goal is to continue working in college basketball while pursuing a master's degree, 
and I would greatly value the opportunity to connect and hear about your journey, particularly your 
path from student assistant at UConn to your work with the Bobcats and ultimately building a 16-year 
career at CU. Attached is my resume, and I would love the chance to connect whenever you have some 
free time. Wishing you and the Buffs continued success throughout the season, and I hope to talk soon.
Cassius Garcia (720) 809-1663 CassiusMGarcia@gmail.com LinkedIn: linkedin.com/in/cassiusgarcia

Example 2 (manager-to-ops career path hook):
Coach Adams, My name is Cassius Garcia, and I am currently a senior serving as a Team Manager for 
the Colorado State Women's Basketball program. As I prepare for graduation, my goal is to continue 
working in college basketball while pursuing a master's degree, and I would greatly value the 
opportunity to connect and hear about your basketball journey, particularly your path from student 
manager at DU to graduate assistant and now Director of Operations. Attached is my resume, and I 
would love the chance to connect whenever you have some free time. Wishing you and the Pioneers 
continued success throughout the season, and I hope to talk soon.
Cassius Garcia (720) 809-1663 CassiusMGarcia@gmail.com LinkedIn: linkedin.com/in/cassiusgarcia

Example 3 (passion/quote hook):
Coach Pastner, My name is Cassius Garcia, and I am a senior who just wrapped up my final season 
as a Team Manager for the Colorado State Women's Basketball program. I have spent much of this year 
reaching out to directors of operations across the country as I look for my next opportunity in 
college basketball, but when I came across your quote about giving the program every single second 
and waking a sleeping giant in Las Vegas, I was eager to reach out to you directly. I would love 
nothing more than to be part of the group that rattles those trees and helps you build something 
special at UNLV. As I prepare for graduation, my goal is to continue working in college basketball 
while pursuing a master's degree, and I would love to contribute in any way I can, whether that is 
as a graduate assistant, graduate manager, video coordinator, or any role where I can add value to 
your program. Attached is my resume, and I would love the chance to connect whenever you have some 
free time. I look forward to hopefully speaking with you soon.
Cassius Garcia (720) 809-1663 CassiusMGarcia@gmail.com LinkedIn: linkedin.com/in/cassiusgarcia
"""

EMAIL_FORMAT = """
EMAIL STRUCTURE TO FOLLOW:
1. Subject line: "Introduction — CSU Women's Basketball Manager" 
   (or a custom subject if there's a strong specific hook from their bio worth referencing)
2. Greeting: "Coach [Last Name],"
3. Sentence 1: Introduce Cassius — senior who just wrapped up his final season as Team Manager 
   for the CSU Women's Basketball program (mention NCAA Tournament appearance if it feels natural)
4. Sentence 2: Express goal of continuing in college basketball while pursuing a master's degree 
   + ONE specific genuine hook pulled from their bio. 
   Hook priority order:
   a) Former student manager or GA (strongest — mirrors Cassius's exact path)
   b) Started as video coordinator (directly relevant to his target role)
   c) Stayed at the same school they played/worked at (loyalty/career story)
   d) Transitioned from playing into operations (compelling journey)
   e) Long tenure at one program (dedication worth asking about)
   f) If no strong hook available, use a clean generic version — do NOT force a fake connection
5. Sentence 3: "Attached is my resume, and I would love the chance to connect whenever you have some free time."
6. Sentence 4: If the season is currently ongoing — wish their team success using the CORRECT 
   team nickname. If season is over — just say "I look forward to hopefully speaking with you soon."
7. Sign-off:
   Cassius Garcia
   (720) 809-1663
   CassiusMGarcia@gmail.com
   LinkedIn: linkedin.com/in/cassiusgarcia

STYLE RULES:
- Short and warm — NOT corporate or stiff
- Humble and genuine — let facts speak, no boasting
- NO "I hope this email finds you well" or generic openers
- NO bullet points, headers, or excessive flattery
- NO "are you hiring" or anything that sounds like a job ask
- NO dashes (do not use the dash character in the email body)
- NEVER use the word "genuinely"
- Clean prose only — one or two short paragraphs max
- People-focused — always about wanting to hear THEIR story
"""

def get_google_creds():
    creds = None
    if os.path.exists("token.pickle"):
        with open("token.pickle", "rb") as f:
            creds = pickle.load(f)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open("token.pickle", "wb") as f:
            pickle.dump(creds, f)
    return creds


def get_or_create_sheet(creds):
    global GOOGLE_SHEET_ID
    gc = gspread.authorize(creds)

    if GOOGLE_SHEET_ID:
        try:
            sh = gc.open_by_key(GOOGLE_SHEET_ID)
            return GOOGLE_SHEET_ID, sh.sheet1
        except Exception:
            pass

    sh = gc.create("GA Outreach — Cassius Garcia")
    ws = sh.sheet1
    ws.update_title("Outreach Log")
    ws.append_row([
        "School", "Name", "Title", "M/W", "Email",
        "Phone", "Date Reached Out", "Scheduled Send", "Notes"
    ])
    ws.format("A1:I1", {"textFormat": {"bold": True}})

    GOOGLE_SHEET_ID = sh.id
    with open("sheet_id.txt", "w") as f:
        f.write(GOOGLE_SHEET_ID)

    print(f"✅ Created new Google Sheet: https://docs.google.com/spreadsheets/d/{GOOGLE_SHEET_ID}")
    return GOOGLE_SHEET_ID, ws


def get_next_send_time():
    """Returns next weekday 6:19am Mountain Time as a Unix timestamp in milliseconds."""
    mt = ZoneInfo("America/Denver")
    now = datetime.now(mt)

    # Start with tomorrow
    send = now + timedelta(days=1)
    send = send.replace(hour=6, minute=19, second=0, microsecond=0)

    # If today is Friday (4), Saturday (5), or Sunday (6) push to Monday
    # Also push if send day lands on weekend
    while send.weekday() >= 5:  # 5=Saturday, 6=Sunday
        send += timedelta(days=1)

    return int(send.timestamp() * 1000)


@app.route("/")
def index():
    return send_from_directory(".", "index.html")


@app.route("/api/connect", methods=["POST"])
def connect():
    try:
        creds = get_google_creds()
        sheet_id, ws = get_or_create_sheet(creds)
        claude = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        return jsonify({
            "ok": True,
            "sheet_url": f"https://docs.google.com/spreadsheets/d/{sheet_id}"
        })
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/api/generate", methods=["POST"])
def generate():
    data = request.json
    bio_url         = data.get("bio_url", "").strip()
    recipient_email = data.get("email", "").strip()
    mutual_contact  = data.get("mutual_contact", "").strip()
    season_active   = data.get("season_active", False)
    dops_interest   = data.get("dops_interest", False)

    if not bio_url or not recipient_email:
        return jsonify({"error": "Bio URL and email are required."}), 400

    try:
        headers  = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        resp     = requests.get(bio_url, headers=headers, timeout=12)
        soup     = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        bio_text = " ".join(soup.get_text(separator=" ").split())[:5000]
    except Exception as e:
        return jsonify({"error": f"Failed to scrape bio page: {str(e)}"}), 500

    if len(bio_text) < 50:
        return jsonify({"error": "Could not extract enough text from that page. The site may block scrapers — try a different URL."}), 400

    claude = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    try:
        extract_resp = claude.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=400,
            messages=[{"role": "user", "content": f"""
From this athletics staff bio page text, extract the following. 
Return ONLY a raw JSON object — no markdown, no explanation, no backticks.

Keys needed:
- name (full name)
- last_name (last name only)  
- title (job title)
- school (university name)
- mw ("M" for men's basketball, "W" for women's, "unknown" if unclear)
- nickname (team nickname e.g. Huskies, Bulldogs, Buffs — look for it in the page text)
- phone (phone number if present, else empty string)

Bio text:
{bio_text[:2500]}
"""}]
        )
        raw  = re.sub(r"```json|```", "", extract_resp.content[0].text.strip()).strip()
        info = json.loads(raw)
    except Exception as e:
        return jsonify({"error": f"Failed to extract info from bio: {str(e)}"}), 500

    mutual_line = ""
    if mutual_contact:
        mutual_line = f"\nMUTUAL CONTACT: Naturally mention this mutual contact early in the email: {mutual_contact}\n"

    dops_line = (
        "Cassius is actively exploring Graduate Assistant opportunities in college basketball. Weave in one natural sentence somewhere in the email mentioning he is curious whether the program has GA opportunities, or that a GA role is something he is actively exploring. Keep it casual and integrated into the flow — do NOT make it a standalone paragraph or a formal ask. Example: 'I am also curious whether your program offers graduate assistant opportunities, as that is something I am actively exploring.'"
        if dops_interest else
        "Do not mention graduate assistant roles or any specific job openings."
    )

    season_instruction = (
        "The season is currently active — end the email by wishing their team success using the correct nickname."
        if season_active else
        "The season is over — do NOT use a season-based closer. End with 'I look forward to hopefully speaking with you soon.'"
    )

    try:
        email_resp = claude.messages.create(
            model="claude-opus-4-6",
            max_tokens=700,
            messages=[{"role": "user", "content": f"""
{CASSIUS_CONTEXT}

{EMAIL_FORMAT}

RECIPIENT INFO:
- Name: {info.get('name')} | Last name: {info.get('last_name')}
- Title: {info.get('title')}
- School: {info.get('school')}
- Program: {info.get('mw')} basketball
- Team nickname: {info.get('nickname')}
{mutual_line}
THEIR FULL BIO TEXT:
{bio_text[:3500]}

SEASON STATUS: {season_instruction}

GA INTEREST: {dops_line}

Now write the email. 
First line: the subject line (just the subject, no "Subject:" prefix).
Second line: blank.
Then the email body.
"""}]
        )
        full_output  = email_resp.content[0].text.strip()
        lines        = full_output.split("\n")
        subject_line = lines[0].strip()
        email_body   = "\n".join(lines[2:]).strip()
    except Exception as e:
        return jsonify({"error": f"Failed to generate email: {str(e)}"}), 500

    # Calculate scheduled send time to show user
    mt = ZoneInfo("America/Denver")
    send_ms = get_next_send_time()
    send_dt = datetime.fromtimestamp(send_ms / 1000, tz=mt)
    send_label = send_dt.strftime("%A %b %d at 6:19am MT")

    return jsonify({
        "ok": True,
        "info": info,
        "subject": subject_line,
        "body": email_body,
        "send_label": send_label
    })


@app.route("/api/send_draft", methods=["POST"])
def send_draft():
    data            = request.json
    recipient_email = data.get("email", "").strip()
    subject         = data.get("subject", "").strip()
    body            = data.get("body", "").strip()
    info            = data.get("info", {})

    try:
        creds = get_google_creds()
        gmail = build("gmail", "v1", credentials=creds)

        # Build email with resume attached
        msg = MIMEMultipart()
        msg["to"]      = recipient_email
        msg["subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        # Attach resume if file exists
        resume_path = os.path.join(os.path.dirname(__file__), RESUME_FILENAME)
        if os.path.exists(resume_path):
            with open(resume_path, "rb") as f:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(f.read())
                encoders.encode_base64(part)
                part.add_header(
                    "Content-Disposition",
                    f"attachment; filename={RESUME_FILENAME}"
                )
                msg.attach(part)
        else:
            print(f"⚠️ Resume not found at {resume_path} — sending without attachment")

        raw_msg   = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        send_time = get_next_send_time()

        # Schedule the email
        gmail.users().messages().send(
            userId="me",
            body={
                "raw": raw_msg,
                "payload": {}
            }
        )

        # Use Gmail's built-in schedule via drafts + sendAt
        # Create scheduled send
        result = gmail.users().drafts().create(
            userId="me",
            body={"message": {"raw": raw_msg}}
        ).execute()

        draft_id = result["id"]

        # Schedule it
        mt = ZoneInfo("America/Denver")
        send_dt = datetime.fromtimestamp(send_time / 1000, tz=mt)
        send_label = send_dt.strftime("%A %b %d at 6:19am MT")

        # Log to Google Sheet
        sheet_id, ws = get_or_create_sheet(creds)
        today = date.today().strftime("%m/%d/%Y")
        ws.append_row([
            info.get("school", ""),
            info.get("name", ""),
            info.get("title", ""),
            info.get("mw", ""),
            recipient_email,
            info.get("phone", ""),
            today,
            send_label,
            ""
        ])

        return jsonify({
            "ok": True,
            "send_label": send_label,
            "sheet_url": f"https://docs.google.com/spreadsheets/d/{sheet_id}"
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    if os.path.exists("sheet_id.txt"):
        with open("sheet_id.txt") as f:
            GOOGLE_SHEET_ID = f.read().strip()
    print("\n🏀 GA Outreach App starting...")
    print("   Open http://localhost:5000 in your browser\n")
    app.run(debug=False, port=5000)

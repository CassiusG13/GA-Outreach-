"""
GA Outreach Automation — Cassius Garcia
Flask backend: scrapes bio, generates email via Claude API,
creates Gmail draft, logs to Google Sheet.
"""

from flask import Flask, request, jsonify, send_from_directory
import anthropic
import requests
import base64
import json
import os
import pickle
import re
from datetime import date
from bs4 import BeautifulSoup
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import gspread

app = Flask(__name__, static_folder=".")

# ============================================================
#  YOUR CONFIG — Fill these in once
# ============================================================
ANTHROPIC_API_KEY = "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"
GOOGLE_SHEET_ID   = ""   # Leave blank — app will create a new sheet automatically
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
- Denver Nuggets Youth Coach (June 2023–Present): Delivered clinics to 100+ youth athletes,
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

Example 3 (passion/quote hook — got a response):
Coach Pastner, My name is Cassius Garcia, and I am a senior who just wrapped up my final season 
as a Team Manager for the Colorado State Women's Basketball program. I have spent much of this year 
reaching out to directors of operations across the country as I look for my next opportunity in 
college basketball, but when I came across your quote about giving the program every single second 
and waking a sleeping giant in Las Vegas, I was eager to reach out to you directly. I'd like to 
think of myself as a hard worker but nothing motivates me more than the kind of passion you bled. 
Energy like that is contagious and it's exactly what I want to be around, and I would love nothing 
more than to be part of the group that rattles those trees and helps you build something special at 
UNLV. As I prepare for graduation, my goal is to continue working in college basketball while 
pursuing a master's degree, and I would love to contribute in any way I can — whether that is as a 
graduate assistant, graduate manager, video coordinator, or any role where I can add value to your 
program. Attached is my resume, and I would love the chance to connect whenever you have some free 
time. I look forward to hopefully speaking with you soon.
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
- Clean prose only — one or two short paragraphs max
- People-focused — always about wanting to hear THEIR story
- REMINDER: Always end with a note to attach resume before sending
"""

# ---- Google Auth ----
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
    """Returns (sheet_id, worksheet). Creates the master sheet if it doesn't exist."""
    global GOOGLE_SHEET_ID
    gc = gspread.authorize(creds)

    if GOOGLE_SHEET_ID:
        try:
            sh = gc.open_by_key(GOOGLE_SHEET_ID)
            return GOOGLE_SHEET_ID, sh.sheet1
        except Exception:
            pass

    # Create a brand new master sheet
    sh = gc.create("GA Outreach — Cassius Garcia")
    sh.share(None, perm_type="anyone", role="writer")  # makes it accessible
    ws = sh.sheet1
    ws.update_title("Outreach Log")
    ws.append_row([
        "School", "Name", "Title", "M/W", "Email",
        "Phone", "Date Reached Out", "Draft Created?", "Notes"
    ])

    # Bold the header row
    ws.format("A1:I1", {"textFormat": {"bold": True}})

    GOOGLE_SHEET_ID = sh.id
    # Save the new ID so we reuse it next time
    with open("sheet_id.txt", "w") as f:
        f.write(GOOGLE_SHEET_ID)

    print(f"✅ Created new Google Sheet: https://docs.google.com/spreadsheets/d/{GOOGLE_SHEET_ID}")
    return GOOGLE_SHEET_ID, ws


# ---- Routes ----

@app.route("/")
def index():
    return send_from_directory(".", "index.html")


@app.route("/api/connect", methods=["POST"])
def connect():
    """Test Google + Claude connections on startup."""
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
    bio_url        = data.get("bio_url", "").strip()
    recipient_email = data.get("email", "").strip()
    mutual_contact = data.get("mutual_contact", "").strip()
    season_active  = data.get("season_active", False)

    if not bio_url or not recipient_email:
        return jsonify({"error": "Bio URL and email are required."}), 400

    # 1. Scrape bio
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

    # 2. Extract structured info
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

    # 3. Generate email
    mutual_line = ""
    if mutual_contact:
        mutual_line = f"\nMUTUAL CONTACT: Naturally mention this mutual contact early in the email: {mutual_contact}\n"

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

Now write the email. 
First line: the subject line (just the subject, no "Subject:" prefix).
Second line: blank.
Then the email body.

IMPORTANT REMINDER: After the sign-off, add this exact line on its own:
⚠️ REMINDER: Attach your resume before sending!
"""}]
        )
        full_output  = email_resp.content[0].text.strip()
        lines        = full_output.split("\n")
        subject_line = lines[0].strip()
        email_body   = "\n".join(lines[2:]).strip()
    except Exception as e:
        return jsonify({"error": f"Failed to generate email: {str(e)}"}), 500

    return jsonify({
        "ok": True,
        "info": info,
        "subject": subject_line,
        "body": email_body,
        "bio_preview": bio_text[:300]
    })


@app.route("/api/send_draft", methods=["POST"])
def send_draft():
    data           = request.json
    recipient_email = data.get("email", "").strip()
    subject        = data.get("subject", "").strip()
    body           = data.get("body", "").strip()
    info           = data.get("info", {})

    try:
        creds = get_google_creds()

        # Create Gmail draft
        gmail = build("gmail", "v1", credentials=creds)
        msg   = MIMEMultipart()
        msg["to"]      = recipient_email
        msg["subject"] = subject
        # Strip the reminder line from the actual draft
        clean_body = body.replace("⚠️ REMINDER: Attach your resume before sending!", "").strip()
        msg.attach(MIMEText(clean_body, "plain"))
        raw_msg = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        draft   = gmail.users().drafts().create(
            userId="me",
            body={"message": {"raw": raw_msg}}
        ).execute()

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
            "Yes",
            ""
        ])

        return jsonify({
            "ok": True,
            "draft_id": draft["id"],
            "sheet_url": f"https://docs.google.com/spreadsheets/d/{sheet_id}"
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    # Load saved sheet ID if it exists
    if os.path.exists("sheet_id.txt"):
        with open("sheet_id.txt") as f:
            GOOGLE_SHEET_ID = f.read().strip()
    print("\n🏀 GA Outreach App starting...")
    print("   Open http://localhost:5000 in your browser\n")
    app.run(debug=False, port=5000)

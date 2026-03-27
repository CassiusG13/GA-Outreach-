# 🏀 GA Outreach App — Setup Guide (Windows)
## Cassius Garcia · CSU Women's Basketball

---

## What this app does
1. You paste a coach's bio page URL + their email
2. It scrapes their bio, generates a personalized cold email using your exact style/format
3. Creates a Gmail draft automatically (you just proofread, attach resume, and send)
4. Logs every outreach to a master Google Sheet (name, school, title, M/W, email, phone, date)

---

## One-Time Setup (takes ~20 minutes total)

### STEP 1 — Install Python
1. Go to https://python.org/downloads
2. Download the latest version (3.12 or newer)
3. **IMPORTANT:** On the installer, check the box that says "Add Python to PATH"
4. Click Install

### STEP 2 — Install required libraries
1. Press `Windows + R`, type `cmd`, hit Enter
2. Copy and paste this entire line, hit Enter:
```
pip install flask anthropic requests beautifulsoup4 gspread google-auth google-auth-oauthlib google-api-python-client
```
Wait for it to finish (takes a minute or two).

### STEP 3 — Get your Anthropic API Key
1. Go to https://console.anthropic.com
2. Sign up for an account (separate from claude.ai)
3. Click "API Keys" in the left sidebar → "Create Key"
4. Copy the key (starts with `sk-ant-...`)
5. Open `server.py` in Notepad, find this line:
   ```
   ANTHROPIC_API_KEY = "YOUR_ANTHROPIC_API_KEY_HERE"
   ```
   Replace `YOUR_ANTHROPIC_API_KEY_HERE` with your actual key (keep the quotes)
6. Add $5 in credits at https://console.anthropic.com/billing — will last you hundreds of emails

### STEP 4 — Set up Google Access (Sheets + Gmail)
This lets the app create Gmail drafts and update your Google Sheet automatically.

1. Go to https://console.cloud.google.com
2. Click "Select a project" at the top → "New Project" → name it anything → Create
3. In the search bar at the top, search for **"Google Sheets API"** → click it → click "Enable"
4. Search for **"Gmail API"** → click it → click "Enable"
5. In the left sidebar, go to **APIs & Services → OAuth consent screen**
   - Choose "External" → Create
   - App name: anything (e.g. "GA Outreach")
   - User support email: your Gmail
   - Developer contact: your Gmail
   - Click Save and Continue through the rest (defaults are fine)
6. In the left sidebar, go to **APIs & Services → Credentials**
   - Click "Create Credentials" → "OAuth 2.0 Client ID"
   - Application type: **Desktop app**
   - Name: anything → Create
   - Click the download button (⬇) on the right
   - Rename the downloaded file to exactly: `credentials.json`
   - **Move it into the same folder as this app** (same folder as server.py)

---

## Running the App (Every Time)

1. Open Command Prompt (`Windows + R` → type `cmd` → Enter)
2. Navigate to the app folder. For example if it's on your Desktop:
   ```
   cd Desktop\ga_outreach_app
   ```
3. Run:
   ```
   python server.py
   ```
4. **First time only:** A browser window will pop up asking you to log into Google.
   Log in with your Gmail account. Click "Allow". This only happens once — it saves your login.
5. Open your browser and go to: **http://localhost:5000**
6. The app is running! 🏀

To stop the app: go back to the Command Prompt window and press `Ctrl + C`

---

## Daily Workflow

1. Run `python server.py` in Command Prompt
2. Open http://localhost:5000 in your browser
3. Find a coach's bio page on their athletics website
4. Copy the URL of their specific bio page
5. Paste it into the app + enter their email
6. Click **Generate Email**
7. Review the email (you can edit it directly on screen)
8. Click **Create Gmail Draft + Log to Sheet**
9. Open Gmail → Drafts → attach your resume → send when ready

---

## Your Google Sheet
- The first time you run the app it creates a brand new sheet called **"GA Outreach — Cassius Garcia"**
- A link to it appears in the top right of the app after it's created
- Every email you generate gets logged automatically with: School, Name, Title, M/W, Email, Phone, Date, Draft Created

---

## Troubleshooting

**"Python is not recognized"**
→ Reinstall Python and make sure you check "Add Python to PATH"

**"No module named flask"**
→ Run the pip install command from Step 2 again

**App says "Server offline"**
→ Make sure you ran `python server.py` first, then opened the browser

**Bio scraping fails**
→ Some sites block scrapers. Try right-clicking the page → View Page Source → copy that URL instead, or find a cached version

**Google auth error**
→ Make sure credentials.json is in the same folder as server.py

---

## Questions?
Bring this guide back to Claude and ask — happy to help debug anything.

Good luck Cassius! 🏀

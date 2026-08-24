# 🏀 GA Outreach Automation
### Built by Cassius Garcia — CSU Women's Basketball Team Manager, Class of 2026

---

## What This Is

This is a full-stack web application I built from scratch to automate my cold outreach campaign while searching for Graduate Assistant roles in college basketball.

As a senior Computer Science major and Team Manager for the CSU Women's Basketball program, I spent months manually researching coaches, reading their bios, crafting personalized emails, and tracking everything in a spreadsheet. I decided to use my CS background to automate as much of that process as possible — and this is what I built.

---

## What It Does

- **Scrapes coach bio pages** from any college athletics website automatically
- **Extracts structured info** (name, title, school, team nickname, phone number) using the Claude AI API
- **Generates personalized cold emails** in my exact voice and style, with genuine connection points pulled from each coach's background
- **Schedules emails** to send at 6:19am Mountain Time on the next weekday (skips to Monday if it's a Friday, Saturday, or Sunday)
- **Auto-attaches my resume** to every email before sending
- **Logs every outreach** to a master Google Sheet with name, school, title, M/W, email, phone, and date
- **Smart toggles** for season status and whether to mention GA role interest

---

## The Stack

- **Backend:** Python, Flask
- **AI:** Anthropic Claude API (claude-opus for email generation, claude-haiku for bio extraction)
- **Email & Scheduling:** Gmail API (Google)
- **Tracking:** Google Sheets API
- **Scraping:** BeautifulSoup4, Requests
- **Auth:** Google OAuth 2.0
- **Frontend:** Vanilla HTML, CSS, JavaScript (Nuggets navy and gold themed !)

---

## Screenshots

### Web Interface
Here's the GA-Outreach automation dashboard in action:

![GA-Outreach Web Interface](GA Outreach.png)

*The frontend allows you to paste a coach bio URL, generate a personalized email, schedule it, and track it all in one place.*

---

## Why I Built This

I was spending 15-20 minutes per email — finding the staff page, reading the bio, writing a personalized email, logging it to my spreadsheet, and creating a draft in Gmail. Multiplied across hundreds of D1 programs, that's an enormous amount of time.

As a CS major, I saw this as a solvable problem. I designed a workflow where I just find the coach's bio page URL, paste it in, and the app handles everything else — scraping, personalization, scheduling, attachment, and logging. What used to take 15 minutes now takes about 60 seconds.

By the time I finished building this I had used it to reach out to coaches at programs across the country, received multiple responses, and landed several informational calls — all while finishing my final semester.

---

## Features

### Smart Email Generation
The AI has full context about my background, goals, and email style. It follows a strict format based on real emails that got responses, pulls a genuine connection point from each coach's bio (prioritizing shared paths like student manager → GA), and never sounds generic or templated.

### Scheduling Logic
Emails are never sent on weekends. If you generate on a Friday, Saturday, or Sunday, the app automatically pushes the send time to Monday morning at 6:19am MT. The specific time was chosen intentionally — a non-round number so it doesn't look automated.

### Resume Auto-Attachment
Drop your resume PDF in the app folder once and it gets attached to every email automatically. No more forgetting.

### Google Sheets Logging
Every email generates a new row in a master Google Sheet tracking: School, Name, Title, M/W, Email, Phone, Date Reached Out, and Scheduled Send Time.

### Toggles
- **Season active** — adds a season-specific closer wishing the team success
- **GA interest** — naturally weaves in a line expressing interest in GA opportunities at the program

---

## Setup

### Prerequisites
- Python 3.12+
- A Google account (Gmail + Google Sheets)
- An Anthropic API account (console.anthropic.com)

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Configuration
1. **Anthropic API Key:** Get one at console.anthropic.com and paste it into `server.py`
2. **Google OAuth:** Set up a project at console.cloud.google.com, enable Gmail API and Google Sheets API, create OAuth 2.0 credentials, download as `credentials.json` and place in the app folder
3. **Resume:** Place your resume PDF in the app folder and update `RESUME_FILENAME` in `server.py`

### Run
```bash
python server.py
```
Then open `http://localhost:5000` in your browser.

---

## Files

| File | Description |
|------|-------------|
| `server.py` | Flask backend — scraping, AI generation, Gmail, Sheets |
| `index.html` | Frontend UI |
| `requirements.txt` | All Python dependencies |
| `.gitignore` | Keeps credentials and personal files out of git |

---

## Note on API Key & Credentials

**Never commit your API key or credentials.json to GitHub.** The `.gitignore` is set up to block these files. Before pushing, make sure `ANTHROPIC_API_KEY = ""` in `server.py`.

---

*Built during my final semester at Colorado State University, spring 2026.*
*Computer Science, B.S. | Sports Management Minor*
*CSU Women's Basketball Team Manager | Denver Nuggets Youth Coach*

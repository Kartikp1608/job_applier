# 🤖 Job Application Automation System

This is a modular, production-ready, and scalable **Job Application Automation System** designed to automatically send speculatively-targeted cold job application emails to HR teams every morning.

It randomizes subjects and templates, filters out duplicate contacts, tracks delivery status in detail, and logs activity to Excel databases.

---

## 📂 System Architecture & File Structure

- `send_emails.py`: Main orchestrator script. Randomizes subjects/templates, filters duplicate targets, updates status, and prints final report summaries.
- `gmail_api.py`: Unified interface for sending emails. Supports official **Gmail API OAuth2** flow and falls back to **Gmail SMTP SSL** (App Passwords) if OAuth is unconfigured.
- `utils.py`: Excel database helper functions. Auto-creates worksheets if they are missing and reads/writes pandas dataframes.
- `config.py`: Central settings file. Contains paths and the list of randomized email subject lines.
- `data/`: Data folder containing database Excel spreadsheets:
  - `hr_database.xlsx` (Input list of target HR contacts: Company, HR Name, Email, Source, Status)
  - `sent_log.xlsx` (Automatically updated history log with full email delivery metadata)
  - `templates.xlsx` (Templates Index index mapping template IDs to files)
- `templates/`: Directory containing 10 distinct outreach messages (`email_1.txt` to `email_10.txt`).
- `resumes/`: Directory containing your resume (`Kartik_Pal_Resume.pdf`).
- `.env`: Local configuration file (credentials, batch sizes, etc.).
- `requirements.txt`: Python dependencies (`pandas`, `openpyxl`, `google-api-python-client`, `python-dotenv`).

---

## 🛠️ Setup Instructions

### Step 1: Install Dependencies
Install the required libraries:
```bash
pip install -r requirements.txt
```

### Step 2: Update Your Resume PDF
Put your actual resume inside the `resumes` directory and name it `Kartik_Pal_Resume.pdf`.

### Step 3: Configure Credentials (.env)
Open the `.env` file and configure it:
```env
# Gmail SMTP configuration
SENDER_EMAIL=your_email@gmail.com
SENDER_PASSWORD=your_app_password  # Your 16-character Google App Password (SMTP fallback)
SENDER_NAME="Kartik Pal"

# Automation settings
BATCH_SIZE=35
USE_GMAIL_API=False  # Set to True to use official Gmail API OAuth2 (requires client_secret.json)
RESUME_VERSION="1.0"
```

> [!TIP]
> **To generate an App Password**: Go to your Google Account Security Settings -> Enable 2-Step Verification -> Search 'App Passwords' -> App: Mail -> Device: Other -> Generate.

### Step 4: Configure Gmail API (Optional)
If you want to use the official Gmail API (OAuth2) instead of SMTP:
1. Go to the [Google Cloud Console](https://console.cloud.google.com/).
2. Create a project and enable the **Gmail API**.
3. Configure the **OAuth Consent Screen** (User Type: External, Publishing Status: Testing, Scopes: add `https://www.googleapis.com/auth/gmail.send`). Add your sender email as a test user.
4. Under **Credentials**, click **Create Credentials** -> **OAuth client ID** (Application type: Desktop App).
5. Download the client secrets JSON, rename it to `client_secret.json` and place it in the project root directory.
6. Change `USE_GMAIL_API=True` in `.env`.
7. Run the script manually once in your terminal. It will open a browser to authenticate. A `token.json` will be saved and refreshed automatically thereafter.

### Step 5: Fill HR Contacts
Open `data/hr_database.xlsx` and add your target HR contacts. Set the status of new rows to `Pending`.

---

## 🚀 Execution & Testing

The bot is designed to run dynamically **on demand** whenever you launch it. It fetches live job listings, resolves domains, verifies duplicates, and emails HR targets.

### 1. Verification (Dry-Run Mode) - RECOMMENDED
Before sending any real emails, you should always run the script in **dry-run** mode. This will fetch jobs, resolve company websites, and compile the list of targets it *would* email, without initiating SMTP connections or sending messages:
```bash
python3 send_emails.py --dry-run
```
Check the console output or look at `bot_execution.log` to review the discovered target list.

### 2. Live Run (Send Emails)
Once you are satisfied with the dry-run results, execute the live script:
```bash
python3 send_emails.py
```
This will connect to Gmail, email your target list, append records to `data/sent_log.xlsx`, and update `data/hr_database.xlsx`.
Check `bot_execution.log` to view detailed execution logs.


# 📧 Gmail to Google Sheets Automation

**Author:** vaibhav burad 
**Project:** Gmail to Sheets Email Logger  
**Deadline:** 15-01-2026, 9:00 AM

---

## 📖 Project Overview

This Python automation system connects to Gmail and Google Sheets APIs to automatically read unread emails from your Gmail inbox and log them into a Google Sheet. The system prevents duplicate entries, maintains processing state, and marks processed emails as read.

### ✨ Key Features

- ✅ OAuth 2.0 authentication for both Gmail and Google Sheets
- ✅ Reads only unread emails from inbox
- ✅ Logs email data (sender, subject, date, content) to Google Sheets
- ✅ Prevents duplicate entries using state management
- ✅ Marks processed emails as read
- ✅ Comprehensive error handling and logging
- ✅  Subject-based filtering
- ✅  HTML to plain text conversion
- ✅  Logging with timestamps


## 🚀 Setup Instructions

### Prerequisites

- Python 3.8 or higher
- Gmail account
- Google Cloud Platform account
- Google Sheet (create a new blank sheet)

### Step 1: Clone the Repository

\`\`\`bash
git clone <your-repository-url>
cd gmail-to-sheets
\`\`\`

### Step 2: Install Dependencies

\`\`\`bash
# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
# On Windows:
venv\\Scripts\\activate
# On macOS/Linux:
source venv/bin/activate

# Install required packages
pip install -r requirements.txt
\`\`\`

### Step 3: Setup Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable the following APIs:
   - Gmail API
   - Google Sheets API

### Step 4: Create OAuth 2.0 Credentials

1. In Google Cloud Console, go to **APIs & Services** > **Credentials**
2. Click **Create Credentials** > **OAuth client ID**
3. Choose **Desktop app** as application type
4. Download the credentials JSON file
5. Create `credentials/` folder in project root
6. Save the file as `credentials/credentials.json`

### Step 5: Create Google Sheet

1. Go to [Google Sheets](https://sheets.google.com)
2. Create a new blank spreadsheet
3. Copy the Spreadsheet ID from the URL:
   - URL format: `https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/edit`
   - Example: If URL is `https://docs.google.com/spreadsheets/d/1abc123xyz/edit`
   - Then Spreadsheet ID is: `1abc123xyz`

### Step 6: Configure Application

Edit `config.py` and set your Spreadsheet ID:

\`\`\`python
SPREADSHEET_ID = 'your_spreadsheet_id_here'
\`\`\`

Or set as environment variable:

\`\`\`bash
export SPREADSHEET_ID='your_spreadsheet_id_here'
\`\`\`

### Step 7: Run the Application

\`\`\`bash
cd src
python main.py
\`\`\`

On first run:
- Browser will open for Gmail OAuth authentication
- Authorize the application to read Gmail
- Browser will open again for Sheets OAuth authentication  
- Authorize the application to write to Sheets
- Tokens will be saved for future runs

---

## 🔐 OAuth Flow Explained

### Authentication Process

1. **Initial Setup:**
   - Application checks for existing token files (`token.pickle`, `sheets_token.pickle`)
   - If tokens don't exist or are expired, OAuth flow initiates

2. **Authorization Flow:**
   - User is redirected to Google's OAuth consent screen
   - User logs in and grants permissions
   - Google returns authorization code
   - Application exchanges code for access and refresh tokens
   - Tokens are saved locally for reuse

3. **Token Management:**
   - Access tokens are short-lived (1 hour)
   - Refresh tokens are used to get new access tokens automatically
   - No need to re-authenticate unless refresh token expires

### Scopes Used

**Gmail API Scopes:**
- `https://www.googleapis.com/auth/gmail.readonly` - Read emails
- `https://www.googleapis.com/auth/gmail.modify` - Mark emails as read

**Sheets API Scopes:**
- `https://www.googleapis.com/auth/spreadsheets` - Read/write spreadsheets

---

## 🛡️ Duplicate Prevention Logic

### Multi-Layer Duplicate Prevention

#### 1. **State File (Primary Method)**
- Location: `state.json`
- Stores Gmail message IDs of processed emails
- Checked before processing each batch
- Prevents reprocessing if script runs multiple times

**Why this approach?**
- Simple and reliable
- Persists between application runs
- Human-readable (JSON format)
- No external dependencies

**How it works:**
\`\`\`python
# Load state
processed_ids = load_from_state_file()

# Filter unprocessed
new_emails = [e for e in emails if e['id'] not in processed_ids]

# After processing
processed_ids.update(new_email_ids)
save_to_state_file(processed_ids)
\`\`\`

#### 2. **Sheets-Level Deduplication (Backup Method)**
- Creates unique identifier: `{sender}|{subject}|{date}`
- Checks existing sheet rows before appending
- Prevents duplicates even if state file is lost

**Example:**
\`\`\`
Unique ID: "john@example.com|Meeting Tomorrow|2026-01-14 10:30"
\`\`\`

### What Happens on Re-Run?

**Scenario 1: Normal Re-run**
- State file contains processed IDs
- Only genuinely new unread emails are processed
- No duplicates added to sheet

**Scenario 2: State File Lost**
- Sheets-level deduplication kicks in
- Checks existing rows by comparing sender+subject+date
- Still prevents duplicates

**Scenario 3: Same Email Received Twice**
- Gmail assigns different message IDs
- Will be treated as separate emails (different ID)
- This is expected behavior (legitimate duplicate)

---

## 📊 State Persistence Method

### Chosen Approach: JSON File

**File:** `state.json`

**Structure:**
\`\`\`json
{
  "processed_ids": [
    "msg_id_abc123",
    "msg_id_xyz789",
    ...
  ],
  "last_updated": "2026-01-14T10:30:00"
}
\`\`\`


### Alternative Approaches Considered

1. **SQLite Database**
   - Better for large-scale (10,000+ emails)
   - Supports complex queries
   - Requires additional dependency

2. **Cloud Storage (S3, GCS)**
   - Enables multi-machine deployment
   - Adds latency and complexity
   - Requires cloud credentials

3. **In-Memory Only**
   - Fastest performance
   - No persistence (defeats purpose)
   - Lost on application restart

**Conclusion:** JSON file is optimal for this use case (educational project, moderate scale, simplicity required).

---

## 🎯 Challenges Faced & Solutions

### Challenge 1: HTML Email Content

**Problem:** Many emails contain HTML markup, making content unreadable in spreadsheet.

**Solution:** 
- Implemented `HTMLStripper` class using Python's `HTMLParser`
- Automatically detects HTML content and converts to plain text
- Preserves readability while removing tags

\`\`\`python
# Before: "<div>Hello <b>World</b></div>"
# After: "Hello World"
\`\`\`

### Challenge 2: Duplicate Detection Across Runs

**Problem:** Need to prevent reprocessing emails if script runs multiple times.

**Solution:**
- Two-layer approach: state file + sheets verification
- State file provides O(1) lookup for already processed
- Sheets check provides safety net if state is lost

### Challenge 3: OAuth Token Management

**Problem:** Access tokens expire, causing authentication failures.

**Solution:**
- Store refresh tokens in pickle files
- Automatically refresh expired access tokens
- Gracefully handle authentication errors with retry

### Challenge 4: Email Encoding Issues

**Problem:** Some emails have encoding issues (UTF-8, Base64).

**Solution:**
- Properly decode Base64 encoded email bodies
- Handle UTF-8 decoding with error handling
- Strip control characters and normalize whitespace

---

## ⚠️ Limitations

1. **Scale:**
   - Not optimized for mailboxes with 10,000+ emails
   - State file grows linearly with processed emails
   - Consider SQLite for production scale

2. **Rate Limiting:**
   - No built-in rate limiting for API calls
   - May hit Google API quotas with very frequent runs
   - Recommended: Run max once per hour

3. **Error Recovery:**
   - If script crashes mid-processing, some emails may be in inconsistent state
   - Partially processed emails won't be re-attempted
   - Manual intervention may be needed

4. **Content Length:**
   - Email content truncated to 1,000 characters to keep sheet readable
   - Full content not preserved
   - Consider storing full content in separate storage for audit

5. **Attachments:**
   - Does not process or download email attachments
   - Only processes text content
   - Future enhancement could add attachment links

6. **Multi-user:**
   - Designed for single user/account
   - No support for multiple Gmail accounts simultaneously
   - Would require separate credential sets

7. **Real-time Processing:**
   - Requires manual execution (not a background daemon)
   - Consider adding cron job or scheduler for automation
   - No webhook support for instant processing

---

## 🧪 Testing

### Manual Testing Steps

1. **Send Test Emails:**
   - Send 5-10 test emails to your Gmail
   - Mark them as unread

2. **Run Script:**
   \`\`\`bash
   cd src
   python main.py
   \`\`\`

3. **Verify Results:**
   - Check Google Sheet for new rows
   - Verify emails are marked as read in Gmail
   - Check `gmail_to_sheets.log` for logs

4. **Test Duplicate Prevention:**
   - Mark processed emails as unread again
   - Run script again
   - Verify no duplicates added to sheet

### Expected Output

\`\`\`
2026-01-14 10:30:00 - gmail_service - INFO - Gmail service authenticated successfully
2026-01-14 10:30:01 - sheets_service - INFO - Sheets service authenticated successfully
2026-01-14 10:30:02 - main - INFO - Fetching unread emails from Gmail...
2026-01-14 10:30:03 - gmail_service - INFO - Found 5 unread emails
2026-01-14 10:30:04 - main - INFO - Found 5 unprocessed emails out of 5 total
2026-01-14 10:30:05 - main - INFO - Adding 5 new emails to Google Sheets...
2026-01-14 10:30:06 - sheets_service - INFO - Successfully added 5 new emails to sheet
2026-01-14 10:30:07 - main - INFO - Marking processed emails as read...
============================================================
PROCESSING SUMMARY
============================================================
Emails fetched: 5
New emails: 5
Added to sheet: 5
Marked as read: 5
Errors: 0
============================================================
\`\`\`

---

## 🎁 Bonus Features Implemented

### 1. Subject-Based Filtering
Filter emails by keyword in subject line.

\`\`\`bash
export SUBJECT_FILTER='Invoice'
python main.py
\`\`\`

Only emails with "Invoice" in subject will be processed.

### 2. HTML → Plain Text Conversion
Automatically strips HTML tags from email content for clean spreadsheet display.

### 3. Logging with Timestamps
Comprehensive logging to both console and file (`gmail_to_sheets.log`).

### 4. Retry Logic (Partial)
Automatic token refresh for expired OAuth tokens.

---

## 🔄 Configuration Options

### Environment Variables

\`\`\`bash
# Required
export SPREADSHEET_ID='your_spreadsheet_id'

# Optional
export MAX_EMAILS='100'              # Max emails to fetch per run
export MARK_AS_READ='true'           # Mark as read after processing
export SUBJECT_FILTER='Invoice'      # Filter by subject keyword
export STATE_FILE='state.json'       # State file location
\`\`\`

### Config File (`config.py`)

All settings can be customized in `config.py`:
- Credentials path
- Spreadsheet ID
- Email limits
- State management

---

## 🐛 Troubleshooting

### Issue: "Credentials not found"
**Solution:** Ensure `credentials/credentials.json` exists with valid OAuth credentials.

### Issue: "Spreadsheet not found"
**Solution:** Verify Spreadsheet ID in `config.py` is correct and sheet exists.

### Issue: "Permission denied"
**Solution:** 
1. Delete `credentials/token.pickle` and `credentials/sheets_token.pickle`
2. Re-run application to re-authenticate
3. Ensure you grant all requested permissions

### Issue: "No emails processed"
**Solution:**
1. Check if you have unread emails in inbox
2. Verify Gmail API is enabled in Google Cloud Console
3. Check logs in `gmail_to_sheets.log` for errors

---

## 📚 API Documentation

- [Gmail API](https://developers.google.com/gmail/api)
- [Google Sheets API](https://developers.google.com/sheets/api)
- [OAuth 2.0](https://developers.google.com/identity/protocols/oauth2)

---

## 🔒 Security Best Practices

✅ **Implemented:**
- `.gitignore` excludes all credentials and tokens
- OAuth 2.0 (no hardcoded passwords)
- Token files have restricted permissions
- No secrets in code or logs

❌ **Never commit:**
- `credentials/credentials.json`
- `credentials/*.pickle`
- `state.json` (contains email IDs)
- `.env` files

---

## 📝 License

This project is for educational purposes (intern assignment).

---

## 👤 Contact

**Your Name**  
Email: buradvaibhav5@gmail.com
GitHub: https://github.com/vaibhavburad15


# 🗓️ Google Calendar Tools

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![Google Calendar API](https://img.shields.io/badge/Google%20Calendar-API%20v3-4285F4?logo=google-calendar&logoColor=white)](https://developers.google.com/calendar)
[![Code Style](https://img.shields.io/badge/Code%20Style-Black-000000.svg)](https://github.com/psf/black)

> **Your Swiss Army Knife for Google Calendar Operations** ⚓

A powerful collection of command-line utilities for managing Google Calendar events. Clone entire calendars, migrate events between accounts, and automate calendar management tasks with ease.

---

## 📑 Table of Contents

- [Overview](#-overview)
- [Features](#-features)
- [Architecture](#-architecture)
- [Prerequisites](#-prerequisites)
- [Installation](#-installation)
- [Configuration](#-configuration)
- [Usage](#-usage)
- [API Documentation](#-api-documentation)
- [Development](#-development)
- [Troubleshooting](#-troubleshooting)
- [Contributing](#-contributing)
- [License](#-license)

---

## 🎯 Overview

**Google Calendar Tools** is a Python-based CLI application that provides utilities for advanced Google Calendar operations. The first and primary tool enables you to clone events from a shared calendar into your own calendar, eliminating the need to keep the shared calendar linked.

### **Use Cases**

- 📋 **Calendar Migration**: Copy events from a shared calendar to your personal calendar
- 🔄 **Event Backup**: Create backups of calendar events before making changes
- 📅 **Calendar Consolidation**: Merge multiple calendars into one
- 🎓 **Academic/Work Transitions**: Clone semester/project calendars for personal reference
- 🏢 **Team Calendar Snapshots**: Capture team events for offline reference

---

## ✨ Features

### **Current Features**

- ✅ **Event Cloning**: Clone all events from any accessible calendar
- ✅ **Date Range Filtering**: Clone only events within specific date ranges
- ✅ **Field Preservation**: Maintains event details including:
  - Titles, descriptions, locations
  - Attendees and response statuses
  - Reminders and notifications
  - Attachments and conference data
  - Recurring event patterns
- ✅ **Interactive CLI**: Beautiful, user-friendly command-line interface
- ✅ **OAuth 2.0 Authentication**: Secure, browser-based authentication flow
- ✅ **Batch Operations**: Efficiently process multiple events
- ✅ **Error Handling**: Graceful handling of API errors with detailed reporting

### **Planned Features** 🚀

- 🔮 Calendar synchronization
- 🔮 Event deduplication
- 🔮 Bulk event editing
- 🔮 Calendar statistics and analytics
- 🔮 Export to various formats (iCal, CSV)

---

## 🏗️ Architecture

### **System Architecture**

```mermaid
graph TD
    A[User] -->|CLI Commands| B[main.py]
    B -->|Authenticate| C[helpers/auth.py]
    C -->|OAuth 2.0| D[Google OAuth Server]
    D -->|Tokens| C
    B -->|Operations| E[helpers/calendar_service.py]
    E -->|API Calls| F[Google Calendar API]
    B -->|Clone Events| G[helpers/event_cloner.py]
    G -->|Uses| E
    F -->|Event Data| E
    
    style B fill:#4285F4,stroke:#333,stroke-width:2px,color:#fff
    style C fill:#34A853,stroke:#333,stroke-width:2px,color:#fff
    style E fill:#FBBC04,stroke:#333,stroke-width:2px,color:#000
    style G fill:#EA4335,stroke:#333,stroke-width:2px,color:#fff
```

### **Component Interaction**

```mermaid
sequenceDiagram
    participant User
    participant CLI
    participant Auth
    participant CalService
    participant EventCloner
    participant GoogleAPI

    User->>CLI: Run main.py
    CLI->>Auth: Request authentication
    Auth->>GoogleAPI: OAuth 2.0 flow
    GoogleAPI-->>Auth: Access token
    Auth-->>CLI: Authenticated service
    
    User->>CLI: Select clone operation
    CLI->>CalService: List calendars
    CalService->>GoogleAPI: GET /calendarList
    GoogleAPI-->>CalService: Calendar list
    CalService-->>CLI: Display calendars
    
    User->>CLI: Select source & destination
    CLI->>EventCloner: Clone events
    EventCloner->>CalService: Fetch events
    CalService->>GoogleAPI: GET /events
    GoogleAPI-->>CalService: Event data
    
    EventCloner->>EventCloner: Prepare events
    loop For each event
        EventCloner->>CalService: Create event
        CalService->>GoogleAPI: POST /events
        GoogleAPI-->>CalService: Created event
    end
    
    EventCloner-->>CLI: Results
    CLI-->>User: Display summary
```

### **Project Structure**

```
g-cal-tools/
├── main.py                      # CLI entry point & user interface
├── requirements.txt             # Python dependencies
├── .gitignore                  # Git ignore rules
├── .env.example                # Environment template
├── config/                     # Configuration & credentials
│   ├── .gitkeep               # Directory placeholder
│   ├── credentials.json       # OAuth client secrets (user-provided)
│   └── token.json            # Access tokens (auto-generated)
├── helpers/                    # Core functionality modules
│   ├── __init__.py           # Package initializer
│   ├── auth.py               # OAuth authentication handler
│   ├── calendar_service.py   # Calendar API wrapper
│   └── event_cloner.py       # Event cloning logic
├── tests/                      # Test suite
│   └── __init__.py
└── docs/                       # Documentation
    └── templates/
        └── readme-template.md
```

---

## 🔧 Prerequisites

Before you begin, ensure you have the following:

### **System Requirements**

- **Python**: 3.10.7 or higher
- **pip**: Latest version
- **Internet connection**: For API access
- **Web browser**: For OAuth authentication

### **Google Cloud Setup**

You'll need a Google Cloud project with Calendar API enabled:

1. **Google Account** with Calendar access
2. **Google Cloud Project** (free tier works)
3. **OAuth 2.0 Client ID** (Desktop application type)

---

## 📦 Installation

### **Step 1: Clone the Repository**

```bash
git clone https://github.com/bspeagle/g-cal-tools.git
cd g-cal-tools
```

### **Step 2: Create Virtual Environment**

```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### **Step 3: Install Dependencies**

```bash
pip install -r requirements.txt
```

### **Step 4: Verify Installation**

```bash
python main.py
```

---

## ⚙️ Configuration

### **Google Cloud Setup**

#### **1. Create a Google Cloud Project**

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click **Create Project**
3. Enter project name: `g-cal-tools` (or your choice)
4. Click **Create**

#### **2. Enable Google Calendar API**

1. In your project, navigate to **APIs & Services** → **Library**
2. Search for "Google Calendar API"
3. Click **Enable**

#### **3. Configure OAuth Consent Screen**

1. Go to **APIs & Services** → **OAuth consent screen**
2. Select **External** user type (or Internal if using Google Workspace)
3. Fill in required fields:
   - **App name**: `Google Calendar Tools`
   - **User support email**: Your email
   - **Developer contact**: Your email
4. Click **Save and Continue**
5. Skip adding scopes (handled by app)
6. Add test users (your email address)
7. Click **Save and Continue**

#### **4. Create OAuth 2.0 Credentials**

1. Go to **APIs & Services** → **Credentials**
2. Click **Create Credentials** → **OAuth client ID**
3. Select **Desktop app** as application type
4. Name it: `g-cal-tools-desktop`
5. Click **Create**
6. Click **Download JSON**
7. Save the file as `config/credentials.json`

### **Directory Structure**

```
config/
├── credentials.json    # Place your downloaded OAuth credentials here
└── token.json         # Auto-generated after first authentication
```

### **Environment Variables (Optional)**

You can customize rate limiting behavior by creating a `.env` file in the project root. Copy `.env.example` to get started:

```bash
cp .env.example .env
```

#### **Available Configuration:**

| Variable | Default | Description |
|----------|---------|-------------|
| `BATCH_SIZE` | `30` | Number of events per batch request (max 100) |
| `BATCH_DELAY_SECONDS` | `2.0` | Delay between batches in seconds |
| `MAX_RETRIES` | `2` | Number of retry attempts for rate limit errors |
| `RETRY_DELAY_SECONDS` | `5.0` | Initial retry delay (exponential backoff) |

#### **Example `.env` file:**

```bash
# Conservative settings (recommended for large clones)
BATCH_SIZE=30
BATCH_DELAY_SECONDS=2.0
MAX_RETRIES=2
RETRY_DELAY_SECONDS=5.0

# Faster settings (only if you have higher quota or small clones)
BATCH_SIZE=50
BATCH_DELAY_SECONDS=1.5
MAX_RETRIES=2
RETRY_DELAY_SECONDS=5.0
```

**⚠️ Important Notes:**
- **Google Calendar API has a limit of 60 requests per minute**
- **Retries count against your quota** - each retry uses more quota!
- The defaults (30 batch size + 2s delay) = ~30 requests/min (safe)
- For large event clones (>1000 events), use conservative settings
- If you hit rate limits, increase `BATCH_DELAY_SECONDS` or reduce `BATCH_SIZE`

---

## 🚀 Usage

### **Starting the Application**

```bash
python main.py
```

### **First-Time Authentication**

On first run, the application will:

1. Open your default web browser
2. Prompt you to sign in to Google
3. Request calendar access permissions
4. Save credentials to `config/token.json`

**Note**: Future runs will use stored credentials automatically.

### **Cloning Calendar Events**

#### **Interactive Mode (Recommended)**

```bash
python main.py
```

Follow the interactive prompts:

1. **Select Source Calendar**: Choose the calendar to copy from
2. **Select Destination Calendar**: Choose where to copy events
3. **Set Date Range** (Optional): Filter events by date
4. **Configure Options**: Choose what to include (attendees, reminders)
5. **Confirm**: Review summary and proceed

#### **Example Session**

```
╔═══════════════════════════════════════════╗
║    Google Calendar Tools 🗓️               ║
║    Your Calendar Utilities Swiss Army Knife  ║
╚═══════════════════════════════════════════╝

Authenticating...
✓ Authentication successful!

Main Menu
1. Clone calendar events
2. Exit
Select an option [1]: 1

═══ Clone Calendar Events ═══

Step 1: Select SOURCE calendar
📅 Available Calendars
┌────┬──────────────────┬────────────┬─────────┐
│ #  │ Calendar Name    │ Access     │ Primary │
├────┼──────────────────┼────────────┼─────────┤
│ 1  │ My Calendar      │ owner      │    ✓    │
│ 2  │ Team Calendar    │ reader     │         │
│ 3  │ Project Alpha    │ writer     │         │
└────┴──────────────────┴────────────┴─────────┘

Select source calendar (1-3, or 'c' to cancel): 2
✓ Source: Team Calendar

Step 2: Select DESTINATION calendar
[... calendar list ...]
Select destination calendar (1-3, or 'c' to cancel): 1
✓ Destination: My Calendar

Step 3: Configure date range (optional)
Do you want to filter by date range? [y/N]: y
Enter dates in YYYY-MM-DD format
Start date (leave empty for no start limit): 2024-01-01
End date (leave empty for no end limit): 2024-12-31

Found 47 events to clone

Step 4: Clone options
Include attendees? [Y/n]: y
Include reminders? [Y/n]: y

Summary:
  From: Team Calendar
  To: My Calendar
  Events: 47
  Date range: 2024-01-01T00:00:00Z to 2024-12-31T23:59:59Z
  Include attendees: Yes
  Include reminders: Yes

Proceed with cloning? [y/N]: y

Cloning events...
Processing events... ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100%

═══ Cloning Results ═══
✓ Successfully cloned: 45
⊘ Skipped: 2
✗ Failed: 0

✓ Cloning complete!
```

---

## 📚 API Documentation

### **Helper Modules**

#### **`helpers/auth.py`**

Handles Google OAuth 2.0 authentication.

**Key Functions:**
- `get_credentials()`: Obtains valid OAuth credentials
- `get_calendar_service()`: Returns authenticated Calendar API service
- `verify_authentication()`: Tests authentication status
- `reset_authentication()`: Clears stored credentials

#### **`helpers/calendar_service.py`**

Wrapper for Google Calendar API operations.

**Key Methods:**
- `list_calendars()`: Retrieves all accessible calendars
- `get_calendar_info(calendar_id)`: Gets calendar details
- `list_events(calendar_id, time_min, time_max)`: Fetches events
- `create_event(calendar_id, event_data)`: Creates new event
- `update_event(calendar_id, event_id, event_data)`: Updates existing event
- `delete_event(calendar_id, event_id)`: Deletes event
- `search_events_by_title(calendar_id, title_query, time_min, time_max, case_sensitive)`: Searches events by title
- `batch_create_events(calendar_id, events_data)`: Bulk event creation

#### **`helpers/event_cloner.py`**

Event cloning logic and field management.

**Key Methods:**
- `prepare_event_for_cloning(event)`: Sanitizes event data
- `clone_events(source_id, dest_id, options)`: Main cloning workflow
- `count_events_in_range(calendar_id, time_min, time_max)`: Event counter
- `get_event_summary(event)`: Human-readable event description

### **Google Calendar API Endpoints Used**

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/calendarList` | GET | List accessible calendars |
| `/calendars/{id}/events` | GET | Fetch events from calendar |
| `/calendars/{id}/events` | POST | Create new events |
| `/calendars/{id}/events/{eventId}` | PUT | Update existing event |
| `/calendars/{id}/events/{eventId}` | DELETE | Delete event |
| `/calendars/{id}` | GET | Get calendar metadata |

### **API Scopes**

- `https://www.googleapis.com/auth/calendar`: Full calendar read/write access

---

## 💻 Development

### **Setting Up Development Environment**

```bash
# Clone repository
git clone https://github.com/yourusername/g_cal_tools.git
cd g_cal_tools

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install development dependencies (if added)
pip install -r requirements-dev.txt  # Coming soon
```

### **Running Tests**

```bash
# Coming soon
python -m pytest tests/
```

### **Project Guidelines**

- All helper modules must stay under 300 lines
- Use descriptive variable and function names
- Include error handling for all API calls
- Document all public functions with docstrings
- Follow Git workflow: `feature/`, `bugfix/`, `hotfix/` branches

---

## 🔍 Troubleshooting

### **Common Issues**

#### **1. `credentials.json not found!`**

**Problem**: OAuth credentials file is missing.

**Solution**:
```bash
# Ensure credentials.json is in the config directory
ls config/credentials.json

# If missing, download from Google Cloud Console:
# 1. Go to console.cloud.google.com
# 2. APIs & Services → Credentials
# 3. Download OAuth 2.0 Client ID
# 4. Save as config/credentials.json
```

#### **2. `Token has been expired or revoked`**

**Problem**: Stored authentication token is invalid.

**Solution**:
```bash
# Remove the token file
rm config/token.json

# Re-run the application (will trigger re-authentication)
python main.py
```

#### **3. `Permission denied` or `Insufficient Permission`**

**Problem**: App doesn't have necessary Calendar API permissions.

**Solution**:
1. Remove `config/token.json`
2. Re-authenticate and ensure you grant all requested permissions
3. Verify Calendar API is enabled in Google Cloud Console

#### **4. `Failed to create event: Event already exists`**

**Problem**: Duplicate events being created.

**Solution**:
- Events with identical start times may be duplicates
- Check destination calendar before cloning again
- Use date range filtering to avoid re-cloning

#### **5. `ModuleNotFoundError: No module named 'google'`**

**Problem**: Dependencies not installed.

**Solution**:
```bash
# Ensure virtual environment is activated
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

### **Debug Mode**

For detailed error information, check the Python traceback output. All errors are displayed with context in the CLI.

### **API Quota Issues**

Google Calendar API has usage limits:
- **10,000 queries per day** (free tier)
- **500 queries per 100 seconds per user**

If you hit limits:
- Wait before retrying
- Use date range filtering to reduce API calls
- Consider upgrading Google Cloud quotas

### **Getting Help**

If you encounter issues:

1. Check this troubleshooting guide
2. Review [Google Calendar API documentation](https://developers.google.com/calendar/api)
3. Open an issue on GitHub with:
   - Error message
   - Steps to reproduce
   - Python version
   - OS information

---

## 🤝 Contributing

Contributions are welcome! Here's how you can help:

### **Reporting Bugs**

Open an issue with:
- Clear description of the bug
- Steps to reproduce
- Expected vs actual behavior
- System information

### **Suggesting Features**

Open an issue with:
- Feature description
- Use case / motivation
- Proposed implementation (optional)

### **Pull Requests**

1. Fork the repository
2. Create feature branch: `git checkout -b feature/amazing-feature`
3. Commit changes: `git commit -m 'Add amazing feature'`
4. Push to branch: `git push origin feature/amazing-feature`
5. Open Pull Request

### **Development Guidelines**

- Follow existing code style
- Add tests for new features
- Update documentation
- Keep commits atomic and descriptive

---

<div align="center">

*Star ⭐ this repo if you find it useful!*

</div>

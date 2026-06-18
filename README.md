# Property Maintenance Automation Workflow (n8n + Gemini AI)

This repository contains an automated, production-grade backend system for processing, classifying, and dispatching property maintenance requests. Built on **n8n** and powered by **Google Gemini AI**, the workflow ingests tenant submissions from Google Sheets, cleanses the inputs with Python, determines urgency and trade types using AI, matches them against a directory of contractors, and logs assignments back to a Google Sheet.

---

## 🛠️ System Architecture & Workflow

The entire automation is orchestrated by n8n. The system flows as follows:

```mermaid
graph TD
    A[Manual Trigger / Cron] --> B[Read Maintenance Inbox]
    A --> C[Read Contractor Directory]
    B --> D[Python: Clean & Validate]
    D -->|Valid| E[Split Out & Loop]
    D -->|Invalid / Vague| F[Missing Info - Logger]
    E --> G[Gemini AI: Urgency & Trade Classification]
    G --> H[JS: Parse Response & Fallbacks]
    H --> I[Merge Request + AI Classification]
    I --> J[JS: Match Contractor]
    C --> J
    J --> K[Google Sheets: Append/Update Output Log]
    K -->|Next Item| E
```

### Key Stages

1. **Ingestion**: Reads raw maintenance request submissions and the active contractor directory from Google Sheets.
2. **Data Cleaning & Extraction (Python)**: An advanced python script cleans inputs, extracts unit numbers hidden in names (e.g., `"John Doe Unit 402"` -> `"John Doe"` & `"402"`), validates emails, filters out junk entries, and separates valid requests from records with missing info.
3. **AI Classification (Gemini API)**: Valid requests are sent to Gemini to classify the problem into one of six trade types (`Plumbing`, `Electrical`, `HVAC`, `General`, `Appliance`, `Roofing/Structure`) and assign an urgency level (`Emergency` vs. `Standard`) with logical reasoning.
4. **Contractor Matching (JavaScript)**: Matches requests to contractors based on **exact matches** (matching trade type and urgency tier). If no exact match is found, it falls back to a **trade-only match**.
5. **Logging**: Updates/Appends the final dispatch details, assigned contractor information, and process status to the central output log spreadsheet.

---

## 📁 Repository Structure

```
.
├── README.md               # Detailed documentation
├── .gitignore              # Ignores Python caches, IDEs, and credentials
├── workflows/
│   ├── maintenance-workflow-v2.json   # Recommended workflow (robust parsing, fallback matching)
│   └── maintenance-workflow-v1.json   # Original workflow (exact matching only)
└── scripts/
    └── python_cleaner.py   # Standalone copy-pasteable script for the n8n Python node
```

---

## 📋 Spreadsheet Schemas

To run the workflow, set up a Google Spreadsheet (or three separate ones) with the following headers:

### 1. Maintenance Inbox (Input Sheet)
* **Submission Timestamp** (e.g., `2026-06-18 08:30:00`)
* **Tenant Name** (e.g., `Jane Doe`)
* **Unit Number** (e.g., `Suite 204`)
* **Request Description** (e.g., `Water leaking from under the kitchen sink.`)
* **Contact Email** (e.g., `jane.doe@email.com`)
* **Preferred Contact Time** (e.g., `Morning`)
* **Previously Reported?** (e.g., `No` or `Yes`)

### 2. Contractor Directory
* **Contractor ID** (e.g., `CON-101`)
* **Contractor Name** (e.g., `Apex Plumbing Inc`)
* **Trade Type** (e.g., `Plumbing`)
* **Priority Tier** (e.g., `Emergency` or `Standard`)
* **Contact Email** (e.g., `dispatch@apexplumbing.com`)
* **Phone** (e.g., `555-0199`)
* **Average Response Time** (e.g., `2 hours`)
* **Notes** (e.g., `24/7 service available`)

### 3. Output Log (Result Sheet)
* **Log ID** (Unique, e.g., `LOG-timestamp-unit`)
* **Processed Timestamp**
* **Tenant Name**
* **Unit Number**
* **Classified Trade Type**
* **Urgency Level**
* **Urgency Reasoning**
* **Assigned Contractor ID**
* **Assigned Contractor Name**
* **Duplicate Detected?**
* **Notification Sent To**
* **Notification Timestamp**
* **Notification Method**
* **Workflow Status**
* **Error Notes**

---

## 🚀 Setup & Installation

### 1. Import Workflow to n8n
1. Open your **n8n** instance.
2. Create a new workflow.
3. Click on the three dots in the top-right corner and select **Import from File**.
4. Upload `workflows/maintenance-workflow-v2.json`.

### 2. Configure Google Sheets Nodes
1. Create a Google Sheets connection credential in n8n.
2. In the following nodes, paste your spreadsheet's Document ID:
   * **Read Maintenance Inbox**
   * **Read Contractor Directory**
   * **Append or update row in sheet**
3. Map the spreadsheet names (typically `Sheet1`) accordingly.

### 3. Set Up Gemini API Key
1. Obtain a free Gemini API key from [Google AI Studio](https://aistudio.google.com/).
2. In the **HTTP Request1** node under headers:
   * Replace `Bearer YOUR_GEMINI_API_KEY` with your actual API key (e.g., `Bearer AIzaSy...`).
   *(Note: For production environments, it is recommended to store this in n8n environments or custom credentials).*

### 4. Deploy & Run
* Click **Test Step** or **Listen for test event** to dry-run the logic.
* Once verified, toggle **Active** to run the workflow automatically based on your trigger (e.g., scheduled hourly polling, Google Sheet webhooks).

---

## ⚙️ Cleaning Logic (Python Node)

The script at `scripts/python_cleaner.py` handles parsing. It is useful for standalone testing or direct deployment in an n8n Python node. Key tasks handled:
* **Prefix Stripping**: Cleans up prefixes like `Apt.`, `Unit`, `Flat`, `Suite`, `Room`.
* **Tenant/Unit Correction**: Detects if unit info was entered in the name field (e.g., `"Unit 12 John"`) and separates them correctly.
* **Format Checks**: Strips out invalid unit identifiers (e.g., checking if the unit has at least one number and is less than 10 characters) and invalid email formats.
* **Description Truncation**: Truncates descriptions longer than 1500 characters to prevent API size limit errors.

---

## 🔒 Security Note

To prevent API key leakage:
* API keys are **not** committed to this repository. All workflow templates use the `YOUR_GEMINI_API_KEY` placeholder. 
* A `.gitignore` is provided to prevent accidental commits of local environment configurations (`.env`) or credential keys.

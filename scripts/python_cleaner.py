# n8n Python Code Node — NO IMPORTS — paste this directly into your Code node
# Language: Python (pythonNative)

# Define constants for prefix cleanups and junk filters
UNIT_PREFIXES = ["unit", "apt.", "apt", "apartment", "suite", "flat", "room"]
JUNK = {"n/a", "na", "none", "nil", "null", "-", "--", "tbd", "unknown", "?"}
MAX_DESC = 1500


def clean(v):
    """Helper to convert to string and strip whitespace."""
    return str(v).strip() if v is not None else ""


def extract_unit(name):
    """Extract unit number from tenant name field using string ops only."""
    if not name:
        return ""
    low = name.strip().lower()

    # Handle '#405' style
    if low.startswith("#"):
        rest = low[1:].strip()
        if rest:
            parts = rest.split()
            return parts[0].upper()
        return ""

    # Handle 'unit 214', 'apt 5B', 'apt. #3', etc.
    for prefix in UNIT_PREFIXES:
        if low.startswith(prefix):
            rest = low[len(prefix):].strip()
            # skip optional '#' after prefix
            if rest.startswith("#"):
                rest = rest[1:].strip()
            parts = rest.split()
            if parts and parts[0]:
                return parts[0].upper()

    return ""


def has_digit(s):
    """Check if the string contains at least one digit."""
    for c in s:
        if c.isdigit():
            return True
    return False


def valid_unit(u):
    """Validate if the unit identifier is realistic and not junk."""
    u = u.strip()
    if not u or u.lower() in JUNK:
        return False
    return has_digit(u) and len(u) <= 10


def valid_email(e):
    """Basic email check using string methods — no regex."""
    if not e or " " in e:
        return False
    at_pos = e.find("@")
    if at_pos < 1:
        return False
    domain = e[at_pos + 1:]
    if not domain or "." not in domain:
        return False
    parts = domain.split(".")
    if any(len(p) == 0 for p in parts):
        return False
    return True


result = []
missing_info = []

# _items is the special global variable containing inputs in the n8n Python node
for item in _items:
    row = item["json"]
    
    # Retrieve and clean inputs using capitalized keys expected by the spreadsheet/workflow
    tn = clean(row.get("Tenant Name", ""))
    un = clean(row.get("Unit Number", ""))
    ce = clean(row.get("Contact Email", "")).lower()  # Normalize email to lowercase
    desc = clean(row.get("Request Description", ""))
    ts = clean(row.get("Submission Timestamp", ""))
    pt = clean(row.get("Preferred Contact Time", ""))
    pr = clean(row.get("Previously Reported?") or row.get("Previously Reported? ", ""))

    # Attempt to extract unit if it was mistakenly typed in the Tenant Name field
    ext = extract_unit(tn)
    if ext and not valid_unit(un):
        un = ext
        tn = ""  # Clear the tenant name if it was just the unit number

    # Clean up unit number if it matches known junk strings
    if un.lower().strip() in JUNK:
        un = ""
        
    # Clean up email if it doesn't look like a valid format
    if ce and not valid_email(ce):
        ce = ""

    # Truncate request description to prevent overflow/payload limit issues
    if len(desc) > MAX_DESC:
        desc = desc[:MAX_DESC] + "... [truncated]"

    # Reconstruct the cleaned record with capitalized keys for downstream nodes
    rec = {
        "Submission Timestamp": ts,
        "Tenant Name": tn,
        "Unit Number": un,
        "Request Description": desc,
        "Contact Email": ce,
        "Preferred Contact Time": pt,
        "Previously Reported?": pr,
    }

    # Route records based on validation checks
    if un == "":
        rec["reason"] = "Missing unit"
        if ce == "":
            rec["reason"] = "Missing unit and contact"
        missing_info.append(rec)
    elif not valid_unit(un):
        rec["reason"] = "Vague unit/location"
        missing_info.append(rec)
    else:
        result.append(rec)

# Return standard n8n format split out arrays
return [{"json": {"result": result, "missing_info": missing_info}}]

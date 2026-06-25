import os
import pandas as pd
import logging
from datetime import datetime
import config

def initialize_directories():
    """Create the folders resumes/, data/, and templates/ if they do not exist."""
    for folder in [config.RESUMES_DIR, config.DATA_DIR, config.TEMPLATES_DIR]:
        if not os.path.exists(folder):
            os.makedirs(folder)
            logging.info(f"Created directory: {folder}")

def initialize_excel_files():
    """Create default Excel sheets for database, sent log, and templates index if they don't exist."""
    initialize_directories()
    
    # 1. Initialize hr_database.xlsx
    if not os.path.exists(config.DATABASE_PATH):
        db_df = pd.DataFrame(columns=["Company", "HR Name", "Email", "Source", "Status"])
        # Add some sample data
        sample_rows = [
            {"Company": "TCS", "HR Name": "HR Team", "Email": "careers@tcs.com", "Source": "LinkedIn", "Status": "Pending"},
            {"Company": "Swiggy", "HR Name": "Hiring Manager", "Email": "careers@swiggy.com", "Source": "Website", "Status": "Pending"},
            {"Company": "Zomato", "HR Name": "Talent Acquisition", "Email": "careers@zomato.com", "Source": "Naukri", "Status": "Pending"}
        ]
        db_df = pd.concat([db_df, pd.DataFrame(sample_rows)], ignore_index=True)
        db_df.to_excel(config.DATABASE_PATH, index=False)
        logging.info(f"Initialized new HR database template at: {config.DATABASE_PATH}")

    # 2. Initialize sent_log.xlsx
    if not os.path.exists(config.SENT_LOG_PATH):
        log_df = pd.DataFrame(columns=[
            "Company", "HR Name", "Email Address", "Source", "Subject Sent", 
            "Template Number", "Resume Version", "Date", "Time", 
            "Delivery Status", "Gmail Message ID", "Number of Attempts", "Remarks"
        ])
        log_df.to_excel(config.SENT_LOG_PATH, index=False)
        logging.info(f"Initialized empty sent log Excel at: {config.SENT_LOG_PATH}")

    # 3. Initialize templates.xlsx index
    if not os.path.exists(config.TEMPLATES_XLSX_PATH):
        templates_df = pd.DataFrame([
            {"Template ID": 1, "File Name": "email_1.txt", "Description": "Standard formal email focusing on ML pipelines"},
            {"Template ID": 2, "File Name": "email_2.txt", "Description": "Innovative and speculatively focused tone"},
            {"Template ID": 3, "File Name": "email_3.txt", "Description": "Short conversational tone with key highlights"},
            {"Template ID": 4, "File Name": "email_4.txt", "Description": "Highly professional engineering-focused application"},
            {"Template ID": 5, "File Name": "email_5.txt", "Description": "Product/delivery-focused cold outreach"},
            {"Template ID": 6, "File Name": "email_6.txt", "Description": "Core software engineering & ML focus"},
            {"Template ID": 7, "File Name": "email_7.txt", "Description": "Brief chat inquiry mentioning LLM/GenAI models"},
            {"Template ID": 8, "File Name": "email_8.txt", "Description": "Standard speculative career inquiry"},
            {"Template ID": 9, "File Name": "email_9.txt", "Description": "Achievement and development-oriented template"},
            {"Template ID": 10, "File Name": "email_10.txt", "Description": "Analytical and statistical learning-focused application"}
        ])
        templates_df.to_excel(config.TEMPLATES_XLSX_PATH, index=False)
        logging.info(f"Initialized templates index Excel at: {config.TEMPLATES_XLSX_PATH}")

def load_hr_database():
    """Load the HR database from Excel, clean up empty values."""
    if not os.path.exists(config.DATABASE_PATH):
        initialize_excel_files()
    try:
        df = pd.read_excel(config.DATABASE_PATH)
        # Ensure status is string and replace NaNs
        df["Status"] = df["Status"].fillna("Pending").astype(str).str.strip()
        df["Company"] = df["Company"].fillna("Unknown Company").astype(str).str.strip()
        df["HR Name"] = df["HR Name"].fillna("Hiring Team").astype(str).str.strip()
        df["Email"] = df["Email"].fillna("").astype(str).str.strip()
        df["Source"] = df["Source"].fillna("Other").astype(str).str.strip()
        return df
    except Exception as e:
        logging.error(f"Error reading HR Database Excel: {e}")
        return pd.DataFrame(columns=["Company", "HR Name", "Email", "Source", "Status"])

def save_hr_database(df):
    """Save the updated HR database back to Excel."""
    try:
        df.to_excel(config.DATABASE_PATH, index=False)
        logging.info("HR Database successfully updated.")
    except Exception as e:
        logging.error(f"Error saving HR Database Excel: {e}")

def load_sent_emails_set():
    """Load the set of already emailed addresses from sent_log.xlsx to verify duplicates."""
    if not os.path.exists(config.SENT_LOG_PATH):
        initialize_excel_files()
    try:
        df = pd.read_excel(config.SENT_LOG_PATH)
        if df.empty or "Email Address" not in df.columns:
            return set()
        return set(df["Email Address"].dropna().astype(str).str.strip().str.lower().tolist())
    except Exception as e:
        logging.error(f"Error loading sent log: {e}")
        return set()

def append_to_sent_log(log_entries):
    """Append a list of email sending results to sent_log.xlsx."""
    if not log_entries:
        return
    try:
        # Load existing log
        if os.path.exists(config.SENT_LOG_PATH):
            existing_df = pd.read_excel(config.SENT_LOG_PATH)
        else:
            existing_df = pd.DataFrame(columns=[
                "Company", "HR Name", "Email Address", "Source", "Subject Sent", 
                "Template Number", "Resume Version", "Date", "Time", 
                "Delivery Status", "Gmail Message ID", "Number of Attempts", "Remarks"
            ])
            
        new_df = pd.DataFrame(log_entries)
        
        # Combine
        combined_df = pd.concat([existing_df, new_df], ignore_index=True)
        combined_df.to_excel(config.SENT_LOG_PATH, index=False)
        logging.info(f"Appended {len(log_entries)} rows to sent log.")
    except Exception as e:
        logging.error(f"Error appending to sent log: {e}")

def get_available_templates():
    """Load all templates email_*.txt files from templates directory."""
    templates = {}
    if not os.path.exists(config.TEMPLATES_DIR):
        os.makedirs(config.TEMPLATES_DIR)
        
    for file in os.listdir(config.TEMPLATES_DIR):
        if file.startswith("email_") and file.endswith(".txt"):
            # Extract number from filename email_1.txt -> 1
            try:
                num_str = file.replace("email_", "").replace(".txt", "")
                num = int(num_str)
                path = os.path.join(config.TEMPLATES_DIR, file)
                with open(path, 'r', encoding='utf-8') as f:
                    templates[num] = f.read()
            except ValueError:
                continue
    return templates

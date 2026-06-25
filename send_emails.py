#!/usr/bin/env python3
import os
import sys
import time
import random
import logging
import re
import requests
from datetime import datetime
from urllib.parse import urlparse

import config
import utils
from gmail_api import GmailConnector

# Configure Logging
log_format = "%(asctime)s [%(levelname)s] %(message)s"
logging.basicConfig(
    level=logging.INFO,
    format=log_format,
    handlers=[
        logging.FileHandler(os.path.join(config.BASE_DIR, "bot_execution.log")),
        logging.StreamHandler(sys.stdout)
    ]
)

# Common domain blacklist to filter out maps/directories/articles
BLACKLIST_DOMAINS = {
    'linkedin.com', 'wikipedia.org', 'facebook.com', 'twitter.com', 
    'youtube.com', 'maps.google.com', 'google.co.in', 'google.com',
    'instagram.com', 'pinterest.com', 'github.com', 'indeed.com',
    'glassdoor.com', 'ziprecruiter.com', 'naukri.com', 'google.co'
}

def clean_domain(company_name, href):
    """Parse and clean a domain from search result href, verifying it's not blacklisted."""
    if not href:
        return None
    try:
        parsed = urlparse(href)
        domain = parsed.netloc.lower()
        if domain.startswith("www."):
            domain = domain[4:]
        
        # If it's a generic social media or search platform, reject it
        if domain in BLACKLIST_DOMAINS:
            # Exception: if the company name itself is in the domain name, we can trust it
            company_cleaned = company_name.lower().replace(" ", "")
            if company_cleaned in domain:
                return domain
            return None
            
        # Reject sub-services like Google Maps, Google Translate
        if any(black in domain for black in ['maps.google', 'google.co', 'translate.google']):
            return None
            
        return domain
    except Exception:
        return None

def fetch_companies_from_jobs():
    """Fetch active jobs from Arbeitnow and filter for Data Science/AI related positions."""
    url = "https://www.arbeitnow.com/api/job-board-api"
    logging.info("Step 1: Fetching active job listings from Arbeitnow API...")
    try:
        r = requests.get(url)
        r.raise_for_status()
        jobs = r.json().get('data', [])
        logging.info(f"Retrieved {len(jobs)} active job postings.")
        
        # Keywords for Data Science / AI Engineer roles
        keywords = re.compile(
            r'\b(data|science|ai|artificial|intelligence|machine|learning|ml|python|engineer|developer|analyst|software|deep|neural)\b', 
            re.IGNORECASE
        )
        
        relevant_companies = []
        for job in jobs:
            title = job.get('title', '')
            desc = job.get('description', '')
            company = job.get('company_name', '').strip()
            
            # Filter matches title or description keywords
            if company and (keywords.search(title) or keywords.search(desc)):
                if company not in relevant_companies:
                    relevant_companies.append(company)
                    
        logging.info(f"Filtered {len(relevant_companies)} unique companies matching Data Science/AI keywords.")
        return relevant_companies
    except Exception as e:
        logging.error(f"Failed to fetch job listings: {e}")
        return []

def get_company_domain(company_name):
    """Query Clearbit Autocomplete API for the company's official domain name."""
    url = "https://autocomplete.clearbit.com/v1/companies/suggest"
    params = {'query': company_name}
    logging.info(f"Resolving domain for: {company_name}")
    try:
        r = requests.get(url, params=params, timeout=5)
        if r.status_code == 200:
            suggestions = r.json()
            if suggestions:
                domain = suggestions[0].get('domain')
                if domain:
                    logging.info(f"  Resolved domain: {domain}")
                    return domain
    except Exception as e:
        logging.error(f"  Error resolving domain for {company_name}: {e}")
    return None

def lookup_hunter_emails(domain, api_key):
    """Look up HR/recruiting email addresses using Hunter.io Domain Search API."""
    url = "https://api.hunter.io/v2/domain-search"
    params = {
        "domain": domain,
        "api_key": api_key,
        "department": "hr"
    }
    try:
        r = requests.get(url, params=params, timeout=10)
        if r.status_code == 200:
            data = r.json().get('data', {})
            emails_list = data.get('emails', [])
            results = []
            for item in emails_list:
                email = item.get('value', '').strip()
                first = item.get('first_name')
                last = item.get('last_name')
                name = f"{first} {last}".strip() if (first or last) else "Hiring Manager"
                if email:
                    results.append((email, name, "Hunter.io API"))
            return results
    except Exception as e:
        logging.error(f"  Hunter.io lookup failed for {domain}: {e}")
    return []

def crawl_company_website(domain):
    """Crawl common pages of the company domain to search for email addresses."""
    logging.info(f"  Hunter.io empty/unconfigured. Crawling company site directly: {domain}...")
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    urls_to_try = [
        f"https://{domain}/",
        f"https://{domain}/contact",
        f"https://{domain}/careers",
        f"https://{domain}/about"
    ]
    
    email_regex = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')
    found_emails = set()
    
    # Priority recruiting prefixes to match
    recruiting_patterns = re.compile(r'(careers|recruiting|hr|jobs|talent|people|join|info|contact|hello|apply)', re.IGNORECASE)
    
    for url in urls_to_try:
        try:
            r = requests.get(url, headers=headers, timeout=4, allow_redirects=True)
            if r.status_code == 200:
                matches = email_regex.findall(r.text)
                for email in matches:
                    email_lower = email.lower().strip()
                    # Filter out garbage
                    if not any(x in email_lower for x in ['.png', '.jpg', '.jpeg', '.gif', 'w3.org', 'example.com', 'bootstrap', 'jquery', 'google.com']):
                        # Ensure it matches domain
                        if domain in email_lower:
                            found_emails.add(email_lower)
        except Exception:
            pass
            
    # Parse found emails and prioritize ones with recruiting words
    leads = []
    for email in found_emails:
        prefix = email.split('@')[0]
        if recruiting_patterns.search(prefix):
            leads.append((email, "Hiring Team", "Website Crawler (Recruiting)"))
        else:
            leads.append((email, "HR/Hiring Manager", "Website Crawler (General)"))
            
    # Sort so prioritized ones come first
    leads.sort(key=lambda x: "Recruiting" in x[2], reverse=True)
    return leads

def process_lead_generation(companies, sent_emails_set):
    """
    Query domains, lookup/generate/crawl emails, and build a list of unsent HR targets.
    Returns: list of target dictionaries
    """
    logging.info("Step 2: Performing dynamic HR contact search & generation...")
    targets = []
    
    for idx, company in enumerate(companies):
        if len(targets) >= config.BATCH_SIZE:
            break
            
        logging.info(f"[{idx+1}/{len(companies)}] Processing company: {company}")
        
        # 1. Fetch domain
        domain = get_company_domain(company)
        if not domain:
            logging.warning(f"  Could not locate domain for {company}. Skipping.")
            continue
            
        # 2. Get HR emails (Hunter.io -> crawler -> fallback generator)
        company_leads = []
        if config.HUNTER_API_KEY:
            logging.info(f"  Attempting Hunter.io search for domain: {domain}...")
            company_leads = lookup_hunter_emails(domain, config.HUNTER_API_KEY)
            
        if not company_leads:
            # Crawl company site directly
            company_leads = crawl_company_website(domain)
            
        if not company_leads:
            # Fallback smart generator: Create standard careers alias
            generated_email = f"careers@{domain}"
            logging.info(f"  Crawling returned empty. Falling back to generated alias: {generated_email}")
            company_leads = [(generated_email, "Hiring Manager", "Generated Alias")]
            
        # 3. Filter duplicates and add to queue
        for email, hr_name, source in company_leads:
            email_lower = email.lower()
            if email_lower in sent_emails_set:
                logging.info(f"  Skipping duplicate email address (already contacted): {email}")
                continue
                
            # Avoid duplicate targets within the same run session
            if any(t['Email'] == email_lower for t in targets):
                continue
                
            targets.append({
                "Company": company,
                "HR Name": hr_name,
                "Email": email_lower,
                "Source": source
            })
            logging.info(f"  + Added target: {hr_name} ({email}) at {company} (Source: {source})")
            
        # Polite throttling between lookups
        time.sleep(0.5)
        
    return targets[:config.BATCH_SIZE]


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Job Application Automation Bot")
    parser.add_argument("--dry-run", action="store_true", help="Find targets but do not send emails")
    args = parser.parse_args()

    start_time = time.time()
    logging.info("==========================================")
    logging.info("🚀 Dynamic Job Application bot Started")
    if args.dry_run:
        logging.info("⚠️ RUNNING IN DRY-RUN MODE (No emails will be sent)")
    logging.info("==========================================")

    # 1. Initialize files
    utils.initialize_directories()
    utils.initialize_excel_files()

    # Verify resume
    if not os.path.exists(config.RESUME_PATH):
        logging.error(f"❌ Resume file not found at: {config.RESUME_PATH}. Please place your PDF resume there.")
        return

    # 2. Load sent history
    sent_emails_set = utils.load_sent_emails_set()
    logging.info(f"Loaded {len(sent_emails_set)} historical sent email addresses.")

    # 3. Fetch templates
    templates = utils.get_available_templates()
    if not templates:
        logging.error(f"❌ No email templates found under templates/ directory.")
        return

    # 4. Compile companies to target (Indian Tech Focus)
    # First, read any pending companies from local database
    hr_db = utils.load_hr_database()
    pending_db_companies = []
    if not hr_db.empty:
        # Get companies marked as Pending, empty, or Failed in our database
        pending_rows = hr_db[hr_db['Status'].str.strip().str.lower().isin(['', 'pending', 'failed'])]
        for idx, row in pending_rows.iterrows():
            comp_name = str(row.get('Company', '')).strip()
            if comp_name and comp_name not in pending_db_companies:
                pending_db_companies.append(comp_name)
                
    logging.info(f"Loaded {len(pending_db_companies)} pending companies from local database.")
    
    # We combine them with randomized fallback Indian tech companies from config
    companies = list(pending_db_companies)
    
    # Shuffle config.INDIAN_COMPANIES to ensure fresh variety on each run
    shuffled_indian = list(config.INDIAN_COMPANIES)
    random.shuffle(shuffled_indian)
    
    for comp in shuffled_indian:
        if len(companies) >= 50:  # Collect up to 50 candidates to process in lead generation
            break
        if comp not in companies:
            companies.append(comp)
            
    logging.info(f"Prepared targeting queue of {len(companies)} Indian companies.")

    # 5. Process lead generation using Clearbit + Hunter/Alias flow
    targets = []
    skipped_duplicates = 0
    
    targets = process_lead_generation(companies, sent_emails_set)
        
    if not targets:
        logging.info("🎉 All dynamically generated HR contacts have already been contacted. Nothing to send.")
        print_summary_report(0, 0, 0, 0, 0.0)
        return

    logging.info(f"Compiled final batch of {len(targets)} new targets.")

    if args.dry_run:
        logging.info("\n--- DRY-RUN TARGET SUMMARY ---")
        for idx, t in enumerate(targets):
            logging.info(f"Target {idx+1}: {t['HR Name']} ({t['Email']}) at {t['Company']} (Source: {t['Source']})")
        logging.info("------------------------------")
        logging.info("Dry-run completed successfully. No emails were sent.")
        print_summary_report(
            attempted=0,
            success=0,
            failed=0,
            skipped=len(targets),
            time_taken=time.time() - start_time
        )
        return


    # 6. Initialize Gmail Mail Connector
    gmail = GmailConnector()
    if not gmail.connect():
        logging.error("❌ Aborting: Could not connect to Gmail service.")
        return

    # Load local HR database spreadsheet to sync and log
    hr_db = utils.load_hr_database()

    success_count = 0
    failed_count = 0
    sent_log_entries = []

    # 7. Send emails
    try:
        for loop_idx, target in enumerate(targets):
            company = target["Company"]
            hr_name = target["HR Name"]
            email = target["Email"]
            source = target["Source"]

            # Select random subject and template
            subject = random.choice(config.SUBJECT_LINES)
            template_num = random.choice(list(templates.keys()))
            template_text = templates[template_num]

            # Replaces placeholders
            display_hr_name = hr_name if hr_name and hr_name.lower() != 'hr team' else 'Hiring Manager'
            display_company = company if company and company.lower() != 'unknown company' else 'your organization'
            
            email_body = template_text.format(
                HR_Name=display_hr_name,
                Company=display_company,
                Sender_Name=config.SENDER_NAME
            )

            # Metadata timestamps
            now = datetime.now()
            date_str = now.strftime('%Y-%m-%d')
            time_str = now.strftime('%H:%M')

            # Send Email
            logging.info(f"[{loop_idx+1}/{len(targets)}] Emailing {hr_name} ({email}) at {company}...")
            
            success, msg_id, remarks = gmail.send_message(
                recipient_email=email,
                recipient_name=display_hr_name,
                company_name=display_company,
                subject=subject,
                body=email_body,
                resume_path=config.RESUME_PATH
            )

            status_label = "Success" if success else "Failed"
            if success:
                success_count += 1
            else:
                failed_count += 1

            # Sync to local hr_database.xlsx
            # Check if contact already exists in database, if not append it
            matched_indices = hr_db.index[hr_db['Email'].str.strip().str.lower() == email].tolist()
            if matched_indices:
                for match_idx in matched_indices:
                    hr_db.at[match_idx, 'Status'] = status_label
            else:
                new_db_row = {
                    "Company": company,
                    "HR Name": hr_name,
                    "Email": email,
                    "Source": f"Arbeitnow Job ({source})",
                    "Status": status_label
                }
                hr_db = pd.concat([hr_db, pd.DataFrame([new_db_row])], ignore_index=True)

            # Append to log list
            log_entry = {
                "Company": company,
                "HR Name": hr_name,
                "Email Address": email,
                "Source": f"Arbeitnow Job ({source})",
                "Subject Sent": subject,
                "Template Number": f"Template {template_num}",
                "Resume Version": config.RESUME_VERSION,
                "Date": date_str,
                "Time": time_str,
                "Delivery Status": status_label,
                "Gmail Message ID": msg_id,
                "Number of Attempts": 1,
                "Remarks": remarks
            }
            sent_log_entries.append(log_entry)

            # Save state immediately
            utils.append_to_sent_log([log_entry])
            utils.save_hr_database(hr_db)

            # Sleep between sends to protect limits
            if loop_idx < len(targets) - 1:
                sleep_duration = random.randint(4, 8)
                logging.debug(f"Sleeping for {sleep_duration} seconds...")
                time.sleep(sleep_duration)

    except KeyboardInterrupt:
        logging.warning("⚠️ Execution interrupted by user.")
    finally:
        gmail.close()

    # 8. Report Summary
    duration = time.time() - start_time
    print_summary_report(
        attempted=success_count + failed_count,
        success=success_count,
        failed=failed_count,
        skipped=skipped_duplicates,
        time_taken=duration
    )

def print_summary_report(attempted, success, failed, skipped, time_taken):
    minutes = int(time_taken // 60)
    seconds = int(time_taken % 60)
    time_str = f"{minutes}m {seconds}s" if minutes > 0 else f"{seconds}s"

    summary = f"""
--------------------------------
Emails Attempted   : {attempted}
Successfully Sent  : {success}
Failed             : {failed}
Duplicates Skipped : {skipped}
Time Taken         : {time_str}
--------------------------------
"""
    print(summary)
    logging.info(summary)

if __name__ == "__main__":
    # Check if pandas is available
    try:
        import pandas as pd
    except ImportError:
        logging.error("❌ pandas library not found. Run: pip install pandas openpyxl")
        sys.exit(1)
        
    main()

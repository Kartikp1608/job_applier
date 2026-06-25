import os
from dotenv import load_dotenv

# Load env variables
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, '.env'))

# Paths
RESUMES_DIR = os.path.join(BASE_DIR, 'resumes')
DATA_DIR = os.path.join(BASE_DIR, 'data')
TEMPLATES_DIR = os.path.join(BASE_DIR, 'templates')

RESUME_PATH = os.path.join(RESUMES_DIR, 'Kartik_Pal_Resume.pdf')
# Auto-detect any PDF in the resumes directory as the default resume
if os.path.exists(RESUMES_DIR):
    pdf_files = [f for f in os.listdir(RESUMES_DIR) if f.endswith('.pdf')]
    if pdf_files:
        RESUME_PATH = os.path.join(RESUMES_DIR, pdf_files[0])

DATABASE_PATH = os.path.join(DATA_DIR, 'hr_database.xlsx')
SENT_LOG_PATH = os.path.join(DATA_DIR, 'sent_log.xlsx')
TEMPLATES_XLSX_PATH = os.path.join(DATA_DIR, 'templates.xlsx')

# Gmail credentials
SENDER_EMAIL = os.getenv('SENDER_EMAIL', 'your_email@gmail.com')
SENDER_PASSWORD = os.getenv('SENDER_PASSWORD', 'your_gmail_app_password')
SENDER_NAME = os.getenv('SENDER_NAME', 'Kartik Pal')

# Automation configurations
BATCH_SIZE = int(os.getenv('BATCH_SIZE', '20')) # Default to 20 emails
USE_GMAIL_API = os.getenv('USE_GMAIL_API', 'False').lower() in ('true', '1', 'yes')
RESUME_VERSION = os.getenv('RESUME_VERSION', '1.0')
HUNTER_API_KEY = os.getenv('HUNTER_API_KEY', '')


# Subject lines (15 distinct options for randomization)
SUBJECT_LINES = [
    "Application for AI / Data Science Opportunities - Kartik Pal",
    "Data Scientist / AI Engineer Application - Kartik Pal",
    "Exploring AI & Machine Learning Opportunities - Kartik Pal",
    "Inquiry: Data Science & AI Engineering Roles - Kartik Pal",
    "Experienced ML Engineer & Data Scientist Candidate",
    "AI Engineer Candidate - Kartik Pal",
    "Application for Data Science Roles - Kartik Pal",
    "Seeking Machine Learning / AI Engineering Positions",
    "Data Scientist Application - Kartik Pal",
    "Machine Learning Engineer Candidate - Kartik Pal",
    "AI / Deep Learning Engineering Opportunities - Kartik Pal",
    "Application for AI Engineer Role - Kartik Pal",
    "Exploring Machine Learning Opportunities - Kartik Pal",
    "Inquiry: AI Engineer & Data Science Openings",
    "Data Science & AI Engineer Profile - Kartik Pal"
]

# Curated list of 65 top Indian tech companies/startups for dynamic job applications
INDIAN_COMPANIES = [
    "TCS", "Infosys", "Wipro", "HCLTech", "Tech Mahindra", "LTIMindtree", "Cognizant India",
    "Zoho", "Freshworks", "Flipkart", "Paytm", "PhonePe", "Razorpay", "Swiggy", "Zomato",
    "Ola Cabs", "Ola Electric", "Uber India", "Groww", "Zerodha", "CRED", "Dream11",
    "Policybazaar", "Delhivery", "Nykaa", "Zepto", "Blinkit", "Meesho", "ShareChat",
    "Jio", "Airtel", "Urban Company", "Upgrad", "Unacademy", "PhysicsWallah", "MakeMyTrip",
    "BookMyShow", "Lenskart", "MapmyIndia", "Mu Sigma", "Fractal Analytics", "Sigmoid",
    "Tiger Analytics", "LatentView", "Capgemini India", "Accenture India", "IBM India",
    "InMobi", "Pine Labs", "BharatPe", "Myntra", "Dailyhunt", "Ola Consumer",
    "HDFC Bank", "ICICI Bank", "Axis Bank", "Tata 1mg", "PharmEasy", "CarDekho",
    "Spinny", "Digit Insurance", "Acko", "ElasticRun", "OfBusiness", "Moglix"
]


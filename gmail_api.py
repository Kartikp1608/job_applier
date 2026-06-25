import os
import smtplib
import base64
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
import email.utils
import config

# Google API modules
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google.auth.exceptions import MutualTLSChannelError
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Scopes required for Gmail API to send emails
SCOPES = ['https://www.googleapis.com/auth/gmail.send']

class GmailConnector:
    def __init__(self):
        self.use_api = config.USE_GMAIL_API
        self.sender_email = config.SENDER_EMAIL
        self.sender_password = config.SENDER_PASSWORD
        self.sender_name = config.SENDER_NAME
        self.smtp_server = None
        self.gmail_service = None

    def connect(self):
        """Initialize the connection to Gmail (either Gmail API OAuth2 or SMTP)."""
        if self.use_api:
            try:
                self._connect_gmail_api()
                logging.info("Initialized Gmail API Connector (OAuth2) successfully.")
                return True
            except Exception as e:
                logging.error(f"Failed to initialize Gmail API client: {e}")
                logging.warning("Falling back to Gmail SMTP connection method...")
                self.use_api = False  # Set flag to false for this session

        # Fallback to SMTP
        try:
            self._connect_smtp()
            logging.info("Initialized SMTP SSL Connector successfully.")
            return True
        except Exception as e:
            logging.error(f"Failed to connect/login to Gmail SMTP server: {e}")
            return False

    def _connect_gmail_api(self):
        """Authenticate and connect via Google Gmail API OAuth2."""
        creds = None
        token_path = os.path.join(config.BASE_DIR, 'token.json')
        client_secret_path = os.path.join(config.BASE_DIR, 'client_secret.json')

        # Load token if it exists
        if os.path.exists(token_path):
            creds = Credentials.from_authorized_user_file(token_path, SCOPES)
            
        # If credentials are not available or invalid, refresh or log in
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception as refresh_error:
                    logging.error(f"Could not refresh Gmail OAuth token: {refresh_error}")
                    creds = None
            
            if not creds:
                if not os.path.exists(client_secret_path):
                    raise FileNotFoundError(
                        f"Gmail API client_secret.json not found at: {client_secret_path}. "
                        "Please download your client secrets JSON from the Google Cloud Console "
                        "or switch USE_GMAIL_API to False in your .env file to use SMTP."
                    )
                flow = InstalledAppFlow.from_client_secrets_file(client_secret_path, SCOPES)
                creds = flow.run_local_server(port=0, prompt='consent')
                
            # Save the credentials for the next run
            with open(token_path, 'w') as token_file:
                token_file.write(creds.to_json())
                logging.info(f"OAuth token saved to {token_path}")

        # Build service
        self.gmail_service = build('gmail', 'v1', credentials=creds)

    def _connect_smtp(self):
        """Connect to Gmail using standard SMTP protocol with an App Password."""
        if self.sender_email == 'your_email@gmail.com' or not self.sender_password or self.sender_password == 'your_gmail_app_password':
            raise ValueError(
                "Gmail SMTP credentials are not configured in your .env file. "
                "Please configure SENDER_EMAIL and SENDER_PASSWORD (Google App Password) before running."
            )
            
        smtp_host = 'smtp.gmail.com'
        smtp_port = 465  # SSL port
        
        server = smtplib.SMTP_SSL(smtp_host, smtp_port)
        server.login(self.sender_email, self.sender_password)
        self.smtp_server = server

    def send_message(self, recipient_email, recipient_name, company_name, subject, body, resume_path):
        """
        Sends an email with attachment.
        Returns: tuple (success_boolean, message_id_string, remarks_string)
        """
        try:
            # Create MIMEMultipart email message
            msg = MIMEMultipart()
            msg['From'] = f"{self.sender_name} <{self.sender_email}>"
            msg['To'] = recipient_email
            msg['Subject'] = subject
            
            # Generate a unique custom Message-ID header so SMTP logs have it
            custom_msg_id = email.utils.make_msgid(domain='gmail.com')
            msg['Message-ID'] = custom_msg_id
            
            # Attach body text
            msg.attach(MIMEText(body, 'plain'))
            
            # Attach resume
            if resume_path and os.path.exists(resume_path):
                with open(resume_path, 'rb') as attachment:
                    part = MIMEBase('application', 'octet-stream')
                    part.set_payload(attachment.read())
                    encoders.encode_base64(part)
                    filename = os.path.basename(resume_path)
                    part.add_header(
                        'Content-Disposition',
                        f'attachment; filename="{filename}"'
                    )
                    msg.attach(part)
            else:
                remarks = f"Resume file not found at: {resume_path}"
                logging.warning(remarks)
                return False, "", remarks

            # Send using the configured connection method
            if self.use_api and self.gmail_service:
                # Gmail API Send
                raw_bytes = msg.as_bytes()
                raw_b64 = base64.urlsafe_b64encode(raw_bytes).decode('utf-8')
                send_body = {'raw': raw_b64}
                
                result = self.gmail_service.users().messages().send(userId='me', body=send_body).execute()
                message_id = result.get('id', '')
                logging.debug(f"Gmail API Sent message. Response: {result}")
                return True, message_id, "Sent successfully via Gmail API"
            else:
                # SMTP Send
                if not self.smtp_server:
                    raise ConnectionError("SMTP server is not connected.")
                self.smtp_server.send_message(msg)
                # Return the Message-ID generated/assigned
                return True, custom_msg_id, "Sent successfully via SMTP App Password"
                
        except Exception as e:
            error_msg = str(e)
            logging.error(f"Error sending email to {recipient_email}: {error_msg}")
            return False, "", error_msg

    def close(self):
        """Close connection if active."""
        if self.smtp_server:
            try:
                self.smtp_server.quit()
                logging.info("Closed Gmail SMTP connection.")
            except Exception:
                pass
            self.smtp_server = None
        self.gmail_service = None

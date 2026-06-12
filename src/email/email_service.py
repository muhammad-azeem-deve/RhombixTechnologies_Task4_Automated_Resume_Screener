import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path
from src.utils.config import SMTP_SERVER, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD, SENDER_EMAIL
from src.utils.logger import get_logger
from src.database.db_manager import save_email_log

logger = get_logger("email_service")

def send_email(to_email: str, subject: str, html_body: str, attachment_path: str = None) -> bool:
    """Core function to send emails using SMTP. If mock, logs details."""
    # Check if SMTP details are default/mocked
    is_mock = (
        not SMTP_USERNAME 
        or "your_email@gmail.com" in SMTP_USERNAME 
        or not SMTP_PASSWORD 
        or "your_app_password" in SMTP_PASSWORD
    )
    
    if is_mock:
        logger.info(f"[MOCK EMAIL] To: {to_email} | Subject: {subject}")
        logger.info(f"[MOCK EMAIL] Body Preview: {html_body[:200]}...")
        if attachment_path:
            logger.info(f"[MOCK EMAIL] Attachment: {Path(attachment_path).name}")
        return True
        
    try:
        # Create message container
        msg = MIMEMultipart()
        msg['From'] = SENDER_EMAIL
        msg['To'] = to_email
        msg['Subject'] = subject
        
        # Attach HTML body
        msg.attach(MIMEText(html_body, 'html'))
        
        # Attach file if specified
        if attachment_path:
            path = Path(attachment_path)
            if path.exists():
                part = MIMEBase('application', "octet-stream")
                with open(path, 'rb') as file:
                    part.set_payload(file.read())
                encoders.encode_base64(part)
                part.add_header('Content-Disposition', f'attachment; filename="{path.name}"')
                msg.attach(part)
            else:
                logger.warning(f"Attachment file not found: {attachment_path}")
                
        # Connect to SMTP server
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(SMTP_USERNAME, SMTP_PASSWORD)
        server.sendmail(SENDER_EMAIL, to_email, msg.as_string())
        server.quit()
        
        logger.info(f"Email successfully sent to {to_email}.")
        return True
    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {str(e)}")
        return False

def send_shortlist_email(candidate_id: int, name: str, email: str, job_title: str) -> bool:
    """Send shortlisting confirmation email to a candidate and log to DB."""
    subject = f"Application Status: Shortlisted for {job_title}!"
    
    html_body = f"""
    <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 5px;">
                <h2 style="color: #2e7d32;">Congratulations, {name}!</h2>
                <p>Thank you for applying for the position of <strong>{job_title}</strong>.</p>
                <p>We are pleased to inform you that your resume has been <strong>shortlisted</strong> for the role. Our HR team will reach out to you shortly to schedule the next interview rounds.</p>
                <p>In the meantime, feel free to reply directly to this email if you have any questions.</p>
                <br>
                <p>Best Regards,</p>
                <p><strong>HR Recruitment Team</strong></p>
            </div>
        </body>
    </html>
    """
    
    success = send_email(email, subject, html_body)
    status = "sent" if success else "failed"
    save_email_log(candidate_id, "shortlist", status)
    return success

def send_rejection_email(candidate_id: int, name: str, email: str, job_title: str) -> bool:
    """Send rejection notification email to a candidate and log to DB."""
    subject = f"Application Update: {job_title}"
    
    html_body = f"""
    <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 5px;">
                <h2>Dear {name},</h2>
                <p>Thank you for your interest in the <strong>{job_title}</strong> position and for taking the time to apply.</p>
                <p>We received a large number of applications from highly qualified candidates. After careful review of your resume, we regret to inform you that we will not be moving forward with your application at this time.</p>
                <p>We appreciate your interest in our company and wish you the best in your job search.</p>
                <br>
                <p>Best Regards,</p>
                <p><strong>HR Recruitment Team</strong></p>
            </div>
        </body>
    </html>
    """
    
    success = send_email(email, subject, html_body)
    status = "sent" if success else "failed"
    save_email_log(candidate_id, "rejection", status)
    return success

def send_hr_summary_email(hr_email: str, job_title: str, total: int, shortlisted: int, report_path: str) -> bool:
    """Send screening summary report to the HR team with attachments."""
    subject = f"Screening Summary Report - {job_title}"
    
    html_body = f"""
    <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 650px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 5px;">
                <h2 style="color: #1565c0;">Resume Screening Summary</h2>
                <p>Hello HR Team,</p>
                <p>The automated screening process for <strong>{job_title}</strong> has finished.</p>
                <table style="width: 100%; border-collapse: collapse; margin: 20px 0;">
                    <tr style="background-color: #f5f5f5;">
                        <th style="padding: 10px; border: 1px solid #ddd; text-align: left;">Metric</th>
                        <th style="padding: 10px; border: 1px solid #ddd; text-align: left;">Count</th>
                    </tr>
                    <tr>
                        <td style="padding: 10px; border: 1px solid #ddd;">Total Scanned Resumes</td>
                        <td style="padding: 10px; border: 1px solid #ddd; font-weight: bold;">{total}</td>
                    </tr>
                    <tr>
                        <td style="padding: 10px; border: 1px solid #ddd; color: #2e7d32;">Shortlisted Candidates</td>
                        <td style="padding: 10px; border: 1px solid #ddd; font-weight: bold; color: #2e7d32;">{shortlisted}</td>
                    </tr>
                </table>
                <p>Please find attached the detailed Excel candidate report containing emails, scores, and rankings.</p>
                <br>
                <p>Best regards,</p>
                <p><strong>Automated Resume Screener System</strong></p>
            </div>
        </body>
    </html>
    """
    return send_email(hr_email, subject, html_body, attachment_path=report_path)

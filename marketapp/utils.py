from django.core.mail import EmailMessage
from django.utils.timezone import now

def send_newsletter(newsletter_id):
    from .models import Newsletter

    newsletter = Newsletter.objects.get(id=newsletter_id)
    recipients = []

    if newsletter.send_to_vendors:
        recipients += get_vendor_emails()
    if newsletter.send_to_customers:
        recipients += get_customer_emails()

    recipients = list(set(recipients))

    email = EmailMessage(
        subject=newsletter.subject,
        body=f"{newsletter.header}\n\n{newsletter.message}",
        to=[],
        bcc=recipients,
    )

    # Attach multiple files
    for attachment in newsletter.attachments.all():
        email.attach_file(attachment.file.path)

    email.send()

    newsletter.sent = True
    newsletter.sent_at = now()
    newsletter.save()

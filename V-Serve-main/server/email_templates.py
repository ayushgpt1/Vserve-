"""
V-Serve Premium Email Templates
================================

HTML email templates for customer-facing notifications.
All templates use a consistent navy-blue and white design,
inline CSS for Gmail compatibility, and responsive table-based
layouts for mobile and desktop.

Usage:
    from email_templates import render_approval_email, render_rejection_email, ...
    html = render_approval_email(ticket_data, customer_name)
"""

# ---------------------------------------------------------------------------
# Design system
# ---------------------------------------------------------------------------

NAVY = "#1e3a8a"       # Primary brand color
NAVY_LIGHT = "#1e40af" # Secondary brand color
ACCENT = "#2563eb"     # Accent blue
BG_LIGHT = "#f8fafc"   # Background
CARD_BG = "#ffffff"    # Card background
TEXT_DARK = "#1e293b"  # Primary text
TEXT_MUTED = "#64748b" # Muted text
BORDER = "#e2e8f0"     # Border color

# Status badge colors
STATUS_COLORS = {
    "Open":        {"bg": "#dbeafe", "fg": "#1e40af", "border": "#bfdbfe"},
    "In Progress": {"bg": "#fef3c7", "fg": "#92400e", "border": "#fcd34d"},
    "Closed":      {"bg": "#d1fae5", "fg": "#065f46", "border": "#a7f3d0"},
    "Rejected":    {"bg": "#fee2e2", "fg": "#991b1b", "border": "#fecaca"},
    "Overdue":     {"bg": "#fecaca", "fg": "#991b1b", "border": "#fca5a5"},
}

LOGO_HTML = (
    '<table role="presentation" cellspacing="0" cellpadding="0" border="0" '
    'width="100%" style="max-width:600px;">'
    '<tr>'
    '<td align="center" style="padding:20px 0;">'
    '<table role="presentation" cellspacing="0" cellpadding="0" border="0">'
    '<tr>'
    '<td style="background-color:%s; color:#ffffff; font-family:'
    '"Segoe UI", Tahoma, Geneva, Verdana, sans-serif; font-size:24px; '
    'font-weight:800; padding:16px 24px; border-radius:8px; '
    'letter-spacing:-0.5px;">V<span style="color:%s;">-Serve</span></td>'
    '</tr>'
    '</table>'
    '</td>'
    '</tr>'
    '</table>'
)


def _style_block() -> str:
    """Shared CSS block for all email templates (Gmail-compatible inline fallback)."""
    return """
    <style>
      /* Reset & base */
      body { margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }
      table { border-collapse: collapse; }
      .preheader { display:none; max-height:0; overflow:hidden; }
      .wrapper { width:100%; background-color:#f8fafc; padding:30px 10px; }
      .container { max-width:600px; margin:0 auto; background-color:#ffffff; border-radius:12px; overflow:hidden; box-shadow:0 4px 6px rgba(0,0,0,0.05); }
      .header { background-color:#1e3a8a; padding:32px 24px; text-align:center; }
      .header h1 { margin:0; color:#ffffff; font-size:26px; font-weight:800; letter-spacing:-0.5px; }
      .header .tagline { margin:6px 0 0; color:#bfdbfe; font-size:14px; font-weight:500; }
      .body { padding:30px 24px; }
      .greeting { font-size:18px; color:#1e293b; margin:0 0 12px; font-weight:600; }
      .intro { font-size:15px; color:#475569; line-height:1.6; margin:0 0 24px; }
      .detail-card { background-color:#f8fafc; border:1px solid #e2e8f0; border-radius:8px; padding:20px; margin:24px 0; }
      .detail-card h3 { margin:0 0 16px; font-size:16px; color:#1e3a8a; font-weight:700; text-transform:uppercase; letter-spacing:0.5px; }
      .detail-table { width:100%; border-collapse:collapse; }
      .detail-table tr { border-bottom:1px solid #e2e8f0; }
      .detail-table td { padding:10px 0; font-size:14px; color:#334155; }
      .detail-table td.label { width:35%; font-weight:600; color:#64748b; text-transform:uppercase; font-size:12px; letter-spacing:0.4px; }
      .badge { display:inline-block; padding:4px 10px; border-radius:20px; font-size:11px; font-weight:700; text-transform:uppercase; letter-spacing:0.4px; }
      .cta-button { display:inline-block; background-color:#1e3a8a; color:#ffffff; text-decoration:none; padding:14px 28px; border-radius:6px; font-weight:700; font-size:15px; text-align:center; border:0; }
      .cta-button:hover { background-color:#1e40af; }
      .cta-wrapper { text-align:center; margin:28px 0; }
      .note-box { background-color:#fef3c7; border-left:4px solid #d97706; padding:14px 16px; border-radius:0 6px 6px 0; margin:24px 0; font-size:14px; color:#92400e; line-height:1.5; }
      .footer { padding:24px; background-color:#f8fafc; border-top:1px solid #e2e8f0; text-align:center; }
      .footer .logo { color:#1e3a8a; font-size:18px; font-weight:800; margin-bottom:8px; display:block; }
      .footer p { margin:4px 0; font-size:12px; color:#94a3b8; line-height:1.5; }
      .footer a { color:#2563eb; text-decoration:none; }
      .divider { height:1px; background-color:#e2e8f0; margin:24px 0; border:0; }

      /* Mobile responsiveness */
      @media only screen and (max-width: 480px) {
        .wrapper { padding:15px 5px; }
        .container { border-radius:8px; }
        .header { padding:24px 16px; }
        .header h1 { font-size:22px; }
        .body { padding:24px 16px; }
        .greeting { font-size:16px; }
        .intro { font-size:14px; }
        .detail-card { padding:16px; }
        .detail-table td { font-size:13px; padding:8px 0; }
        .cta-button { font-size:14px; padding:12px 24px; display:block; width:100%; text-align:center; box-sizing:border-box; }
      }
    </style>
    """


def _status_badge(status: str) -> str:
    """Render a status badge with appropriate colors."""
    config = STATUS_COLORS.get(status, {"bg": "#e2e8f0", "fg": "#64748b", "border": "#cbd5e1"})
    return (
        f'<span class="badge" style="background-color:{config["bg"]}; '
        f'color:{config["fg"]}; border:1px solid {config["border"]};">{status}</span>'
    )


def _ticket_table(ticket: dict) -> str:
    """Render the structured ticket details table."""
    rows = [
        ("Ticket ID", ticket.get("id", "N/A")),
        ("Issue Title", ticket.get("issue_title", "N/A")),
        ("Issue Description", ticket.get("issue_description", "N/A")),
        ("Customer", f"{ticket.get('first_name', '')} {ticket.get('last_name', '')}".strip() or "N/A"),
        ("Contact Number", ticket.get("contact_no", "N/A")),
        ("Scheduled Service Time", ticket.get("scheduled_time", "Not set")),
        ("Status", ticket.get("status", "N/A")),
    ]
    html = '<table class="detail-table">'
    for label, value in rows:
        html += (
            f'<tr>'
            f'<td class="label">{label}</td>'
            f'<td>{value}</td>'
            f'</tr>'
        )
    html += '</table>'
    return html


# ---------------------------------------------------------------------------
# Template renderers
# ---------------------------------------------------------------------------

def render_approval_email(ticket: dict, customer_name: str, support_email: str = "support@vserve.com") -> str:
    """Ticket approval / service request approved notification."""
    first_name = ticket.get("first_name") or customer_name or "Customer"
    status = ticket.get("status", "Approved")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Service Request Approved - V-Serve</title>
{_style_block()}
</head>
<body>
<div class="wrapper">
  <div class="container">
    <div class="header">
      <h1>&#10003; Service Request Approved</h1>
      <div class="tagline">V-Serve Customer Service &bull; IT Helpdesk</div>
    </div>

    <div class="body">
      <p class="greeting">Dear {first_name},</p>

      <p class="intro">
        Great news! Our team has reviewed your service request and it has been
        <strong>approved</strong>. A technician will be assigned to resolve your issue.
      </p>

      <div class="detail-card">
        <h3>Your Ticket Details</h3>
        {_ticket_table(ticket)}
        <tr><td class="label">Current Status</td>
            <td>{_status_badge(status)}</td></tr>
      </div>

      <div class="cta-wrapper">
        <a href="mailto:{support_email}" class="cta-button">Contact Support</a>
      </div>

      <div class="note-box">
        <strong>What happens next?</strong><br>
        1. Our service team will contact you to confirm the service appointment.<br>
        2. A technician will visit your address at the scheduled time.<br>
        3. You will receive status updates via email at each step.
      </div>

      <div class="divider"></div>

      <p style="font-size:14px; color:#64748b; margin:0;">
        If you have any questions, reply to this email or contact us at
        <strong>{support_email}</strong>.
      </p>
      <p style="font-size:14px; color:#64748b; margin:16px 0 0;">
        Best regards,<br>
        <strong style="color:#1e3a8a;">V-Serve Customer Service Team</strong>
      </p>
    </div>

    <div class="footer">
      <span class="logo">V-Serve</span>
      <p>IT Helpdesk &amp; Customer Service</p>
      <p>Email: {support_email} &bull; Phone: 1-800-555-0199</p>
      <p style="font-size:11px; color:#94a3b8; margin-top:12px;">
        &#169; 2026 V-Serve. All rights reserved.
      </p>
    </div>
  </div>
</div>
</body>
</html>"""
    return html


def render_rejection_email(ticket: dict, customer_name: str, reason: str = "", support_email: str = "support@vserve.com") -> str:
    """Ticket rejection notification."""
    first_name = ticket.get("first_name") or customer_name or "Customer"

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Service Request Update - V-Serve</title>
{_style_block()}
</head>
<body>
<div class="wrapper">
  <div class="container">
    <div class="header" style="background-color:#991b1b;">
      <h1>&#10007; Service Request Not Approved</h1>
      <div class="tagline">V-Serve Customer Service &bull; IT Helpdesk</div>
    </div>

    <div class="body">
      <p class="greeting">Dear {first_name},</p>

      <p class="intro">
        After reviewing your service request, we are unable to approve it at this time.
        Your ticket has been marked as <strong>rejected</strong>.
      </p>

      <div class="detail-card">
        <h3>Your Ticket Details</h3>
        {_ticket_table(ticket)}
        <tr><td class="label">Current Status</td>
            <td>{_status_badge("Rejected")}</td></tr>
      </div>

      {f'''
      <div class="note-box" style="background-color:#fee2e2; border-left-color:#dc2626; color:#991b1b;">
        <strong>Reason:</strong> {reason}
      </div>
      ''' if reason else ''}

      <div class="cta-wrapper">
        <a href="mailto:{support_email}" class="cta-button">Request Review</a>
      </div>

      <p style="font-size:14px; color:#64748b; margin:0;">
        If you believe this decision was made in error, or would like to provide
        additional information, please reply to this email or contact us at
        <strong>{support_email}</strong>.
      </p>

      <div class="divider"></div>

      <p style="font-size:14px; color:#64748b; margin:16px 0 0;">
        Best regards,<br>
        <strong style="color:#1e3a8a;">V-Serve Customer Service Team</strong>
      </p>
    </div>

    <div class="footer">
      <span class="logo">V-Serve</span>
      <p>IT Helpdesk &amp; Customer Service</p>
      <p>Email: {support_email} &bull; Phone: 1-800-555-0199</p>
      <p style="font-size:11px; color:#94a3b8; margin-top:12px;">
        &#169; 2026 V-Serve. All rights reserved.
      </p>
    </div>
  </div>
</div>
</body>
</html>"""
    return html


def render_creation_email(ticket: dict, customer_name: str, support_email: str = "support@vserve.com") -> str:
    """Ticket creation confirmation notification."""
    first_name = ticket.get("first_name") or customer_name or "Customer"
    status = ticket.get("status", "Open")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Ticket Created - V-Serve</title>
{_style_block()}
</head>
<body>
<div class="wrapper">
  <div class="container">
    <div class="header">
      <h1>&#128204; Ticket Created Successfully</h1>
      <div class="tagline">V-Serve Customer Service &bull; IT Helpdesk</div>
    </div>

    <div class="body">
      <p class="greeting">Dear {first_name},</p>

      <p class="intro">
        Your service request has been successfully submitted and a support ticket
        has been created. Our team is reviewing your request and will get back to you.
      </p>

      <div class="detail-card">
        <h3>Ticket Summary</h3>
        {_ticket_table(ticket)}
        <tr><td class="label">Current Status</td>
            <td>{_status_badge(status)}</td></tr>
      </div>

      <div class="note-box">
        <strong>Important:</strong> Please keep your Ticket ID ({ticket.get('id', 'N/A')})
        for future reference. You can use it when contacting support about this request.
      </div>

      <div class="cta-wrapper">
        <a href="mailto:{support_email}" class="cta-button">Contact Support</a>
      </div>

      <div class="divider"></div>

      <p style="font-size:14px; color:#64748b; margin:0;">
        Thank you for contacting V-Serve. We're here to help!
      </p>
      <p style="font-size:14px; color:#64748b; margin:16px 0 0;">
        Best regards,<br>
        <strong style="color:#1e3a8a;">V-Serve Customer Service Team</strong>
      </p>
    </div>

    <div class="footer">
      <span class="logo">V-Serve</span>
      <p>IT Helpdesk &amp; Customer Service</p>
      <p>Email: {support_email} &bull; Phone: 1-800-555-0199</p>
      <p style="font-size:11px; color:#94a3b8; margin-top:12px;">
        &#169; 2026 V-Serve. All rights reserved.
      </p>
    </div>
  </div>
</div>
</body>
</html>"""
    return html


def render_resolution_email(ticket: dict, customer_name: str, resolution_notes: str = "", support_email: str = "support@vserve.com") -> str:
    """Ticket resolution / completed notification."""
    first_name = ticket.get("first_name") or customer_name or "Customer"

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Service Request Resolved - V-Serve</title>
{_style_block()}
</head>
<body>
<div class="wrapper">
  <div class="container">
    <div class="header" style="background-color:#065f46;">
      <h1>&#10003; Service Request Resolved</h1>
      <div class="tagline">V-Serve Customer Service &bull; IT Helpdesk</div>
    </div>

    <div class="body">
      <p class="greeting">Dear {first_name},</p>

      <p class="intro">
        We're pleased to inform you that your service request has been
        <strong>resolved</strong>. Thank you for your patience throughout this process.
      </p>

      <div class="detail-card">
        <h3>Resolved Ticket Summary</h3>
        {_ticket_table(ticket)}
        <tr><td class="label">Current Status</td>
            <td>{_status_badge("Closed")}</td></tr>
      </div>

      {f'''
      <div class="detail-card">
        <h3>Resolution Notes</h3>
        <p style="font-size:14px; color:#334155; margin:0; white-space:pre-wrap;">{resolution_notes}</p>
      </div>
      ''' if resolution_notes else ''}

      <div class="note-box">
        <strong>Need further assistance?</strong> If the issue reoccurs or you have
        additional questions, please reply to this email or contact us at
        <strong>{support_email}</strong>.
      </div>

      <div class="cta-wrapper">
        <a href="mailto:{support_email}" class="cta-button">Contact Support</a>
      </div>

      <div class="divider"></div>

      <p style="font-size:14px; color:#64748b; margin:0;">
        We appreciate your business and are committed to excellent service.
      </p>
      <p style="font-size:14px; color:#64748b; margin:16px 0 0;">
        Best regards,<br>
        <strong style="color:#1e3a8a;">V-Serve Customer Service Team</strong>
      </p>
    </div>

    <div class="footer">
      <span class="logo">V-Serve</span>
      <p>IT Helpdesk &amp; Customer Service</p>
      <p>Email: {support_email} &bull; Phone: 1-800-555-0199</p>
      <p style="font-size:11px; color:#94a3b8; margin-top:12px;">
        &#169; 2026 V-Serve. All rights reserved.
      </p>
    </div>
  </div>
</div>
</body>
</html>"""
    return html


# ---------------------------------------------------------------------------
# Convenience mapping
# ---------------------------------------------------------------------------

TEMPLATE_REGISTRY = {
    "approval": render_approval_email,
    "rejection": render_rejection_email,
    "creation": render_creation_email,
    "resolution": render_resolution_email,
}

__all__ = [
    "render_approval_email",
    "render_rejection_email",
    "render_creation_email",
    "render_resolution_email",
    "TEMPLATE_REGISTRY",
]

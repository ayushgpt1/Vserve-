import React, { useState, useEffect, useCallback, useRef } from 'react';
import { createPortal } from 'react-dom';
import { supabase } from '../supabaseClient';
import './EmailModal.css';

const EmailModalPortal = ({ children }) => {
  const modalRoot = document.getElementById('modal-root');
  const elRef = useRef(null);

  if (!elRef.current) {
    elRef.current = document.createElement('div');
  }

  useEffect(() => {
    if (!modalRoot) {
      const root = document.createElement('div');
      root.id = 'modal-root';
      document.body.appendChild(root);
    }

    const target = modalRoot || document.getElementById('modal-root');
    target.appendChild(elRef.current);

    return () => {
      target.removeChild(elRef.current);
    };
  }, [modalRoot]);

  return createPortal(children, elRef.current);
};

// Email template types supported by the modal
const TEMPLATE_TYPES = [
  { value: "approval", label: "Approval Email", icon: "✓" },
  { value: "rejection", label: "Rejection Email", icon: "✗" },
  { value: "creation", label: "Ticket Created", icon: "🎫" },
  { value: "resolution", label: "Resolution Email", icon: "✔" },
];

const EmailModal = ({ isOpen, onClose, ticket, onSend, templateType = "approval" }) => {
  const [emailContent, setEmailContent] = useState('');
  const [customerEmail, setCustomerEmail] = useState('');
  const [loading, setLoading] = useState(false);
  const [fetching, setFetching] = useState(false);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState('');
  const [activeTemplate, setActiveTemplate] = useState(templateType);
  const [rejectionReason, setRejectionReason] = useState('');
  const [resolutionNotes, setResolutionNotes] = useState('');
  const modalRef = useRef(null);

  const handleOverlayClick = useCallback((e) => {
    if (e.target === e.currentTarget && !loading) {
      onClose();
    }
  }, [onClose, loading]);

  const handleKeyDown = useCallback((e) => {
    if (e.key === 'Escape' && !loading) {
      onClose();
    }
  }, [onClose, loading]);

  useEffect(() => {
    if (isOpen) {
      document.addEventListener('keydown', handleKeyDown);
      document.body.style.overflow = 'hidden';

      const timer = setTimeout(() => {
        if (modalRef.current) {
          modalRef.current.focus();
        }
      }, 100);

      return () => {
        clearTimeout(timer);
        document.removeEventListener('keydown', handleKeyDown);
        document.body.style.overflow = 'auto';
      };
    }
  }, [isOpen, handleKeyDown]);

  const isValidEmail = (email) => {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
  };

  // Fetch customer email from backend (bypasses RLS via service role key)
  useEffect(() => {
    const fetchUserEmail = async () => {
      if (!ticket?.user_id) {
        setError('User ID not found in ticket. Please enter the email manually.');
        return;
      }

      setFetching(true);
      try {
        const session = await supabase.auth.getSession();
        const token = session.data.session?.access_token;

        const response = await fetch(`http://127.0.0.1:5000/api/user-email/${ticket.user_id}`, {
          method: "GET",
          headers: {
            "Content-Type": "application/json",
            "Authorization": `Bearer ${token}`
          }
        });

        const result = await response.json();

        if (!response.ok) {
          throw new Error(result.error || 'Failed to fetch email');
        }

        if (result.email && isValidEmail(result.email)) {
          setCustomerEmail(result.email);
          setError('');
        } else {
          setError('No valid email found for this user. Please enter the email manually.');
        }
      } catch (err) {
        console.error('Error fetching user email:', err);
        setError('Failed to fetch user email. Please enter the email manually.');
      } finally {
        setFetching(false);
      }
    };

    if (isOpen && ticket?.user_id) {
      fetchUserEmail();
      setEmailContent(generateEmailPreview());
      setSuccess(false);
      setError('');
    }
  }, [isOpen, ticket, activeTemplate]);

  // Regenerate preview when template type changes
  useEffect(() => {
    if (isOpen) {
      setEmailContent(generateEmailPreview());
    }
  }, [activeTemplate, ticket]);

  const generateEmailPreview = () => {
    if (!ticket) return '';

    const firstName = ticket.first_name || 'Customer';
    const ticketId = ticket.id || 'N/A';
    const issueTitle = ticket.issue_title || 'N/A';
    const issueDescription = ticket.issue_description || 'N/A';
    const scheduledTime = ticket.scheduled_time || 'Not set';
    const status = ticket.status || 'Open';

    const statusBadge = (label, color) => (
      `[${label}]`
    );

    switch (activeTemplate) {
      case "approval":
        return `Dear ${firstName},

Your V-Serve service request has been approved!

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Ticket ID: ${ticketId}
Issue Title: ${issueTitle}
Issue Description: ${issueDescription}
Scheduled Service Time: ${scheduledTime}
Status: Approved
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

What happens next?
1. Our service team will contact you to confirm the service appointment.
2. A technician will visit your address at the scheduled time.
3. You will receive status updates via email at each step.

If you have any questions, reply to this email or contact support@vserve.com.

Thank you for choosing V-Serve.

Best regards,
V-Serve Customer Service Team`;

      case "rejection":
        return `Dear ${firstName},

Service Request Update - Not Approved

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Ticket ID: ${ticketId}
Issue Title: ${issueTitle}
Issue Description: ${issueDescription}
Status: Rejected
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

After review, we are unable to approve this service request at this time.
${rejectionReason ? `Reason: ${rejectionReason}` : ''}

If you believe this was in error, please contact support@vserve.com.

Best regards,
V-Serve Customer Service Team`;

      case "creation":
        return `Dear ${firstName},

Ticket Created Successfully

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Ticket ID: ${ticketId}
Issue Title: ${issueTitle}
Issue Description: ${issueDescription}
Scheduled Service Time: ${scheduledTime}
Status: ${status}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Your service request has been submitted. Our team is reviewing it.

Ticket ID: ${ticketId} - please keep this for reference.

Best regards,
V-Serve Customer Service Team`;

      case "resolution":
        return `Dear ${firstName},

Service Request Resolved

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Ticket ID: ${ticketId}
Issue Title: ${issueTitle}
Issue Description: ${issueDescription}
Scheduled Service Time: ${scheduledTime}
Status: Closed
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Your service request has been resolved.
${resolutionNotes ? `Resolution Notes:\n${resolutionNotes}` : ''}

If you need further assistance, contact support@vserve.com.

Best regards,
V-Serve Customer Service Team`;

      default:
        return '';
    }
  };

  const handleTemplateChange = (value) => {
    setActiveTemplate(value);
    setError('');
  };

  const handleSend = async (e) => {
    e.preventDefault();

    if (!customerEmail) {
      setError('Customer email is required. Please enter a valid email address.');
      return;
    }

    if (!isValidEmail(customerEmail)) {
      setError('Please enter a valid email address.');
      return;
    }

    setLoading(true);
    setError('');

    try {
      const { data: { session } } = await supabase.auth.getSession();
      const token = session?.access_token;

      if (!token) {
        throw new Error('You must be logged in to send emails');
      }

      // Build ticket data payload from the ticket object
      const ticketData = {
        ticket_id: ticket?.id,
        issue_title: ticket?.issue_title || '',
        issue_description: ticket?.issue_description || '',
        first_name: ticket?.first_name || '',
        last_name: ticket?.last_name || '',
        contact_no: ticket?.contact_no || '',
        scheduled_time: ticket?.scheduled_time || '',
        status: ticket?.status || '',
        customer_name: customerEmail.split('@')[0], // fallback name
        rejection_reason: activeTemplate === 'rejection' ? rejectionReason : '',
        resolution_notes: activeTemplate === 'resolution' ? resolutionNotes : '',
      };

      // Determine which endpoint to call
      let endpoint = "http://127.0.0.1:5000/api/send-email";
      let body = {
        ...ticketData,
        to_email: customerEmail,
        to_name: ticket?.first_name || 'Customer',
        template_type: activeTemplate,
        subject: getDefaultSubject(activeTemplate),
      };

      // For type-specific endpoints, use them directly
      if (activeTemplate === 'rejection') {
        endpoint = "http://127.0.0.1:5000/api/send-rejection-email";
        body = {
          to_email: customerEmail,
          to_name: ticket?.first_name || 'Customer',
          ticket_id: ticket?.id,
          rejection_reason: rejectionReason,
          issue_title: ticket?.issue_title || '',
          issue_description: ticket?.issue_description || '',
          first_name: ticket?.first_name || '',
          last_name: ticket?.last_name || '',
          contact_no: ticket?.contact_no || '',
          scheduled_time: ticket?.scheduled_time || '',
          status: ticket?.status || 'Rejected',
        };
      } else if (activeTemplate === 'creation') {
        endpoint = "http://127.0.0.1:5000/api/send-creation-email";
        body = {
          to_email: customerEmail,
          to_name: ticket?.first_name || 'Customer',
          ticket_id: ticket?.id,
          issue_title: ticket?.issue_title || '',
          issue_description: ticket?.issue_description || '',
          first_name: ticket?.first_name || '',
          last_name: ticket?.last_name || '',
          contact_no: ticket?.contact_no || '',
          scheduled_time: ticket?.scheduled_time || '',
          status: ticket?.status || 'Open',
        };
      } else if (activeTemplate === 'resolution') {
        endpoint = "http://127.0.0.1:5000/api/send-resolution-email";
        body = {
          to_email: customerEmail,
          to_name: ticket?.first_name || 'Customer',
          ticket_id: ticket?.id,
          resolution_notes: resolutionNotes,
          issue_title: ticket?.issue_title || '',
          issue_description: ticket?.issue_description || '',
          first_name: ticket?.first_name || '',
          last_name: ticket?.last_name || '',
          contact_no: ticket?.contact_no || '',
          scheduled_time: ticket?.scheduled_time || '',
          status: ticket?.status || 'Closed',
        };
      }

      const response = await fetch(endpoint, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${token}`
        },
        body: JSON.stringify(body)
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.error || 'Failed to send email');
      }

      console.log('Email sent successfully:', result);
      setSuccess(true);

      // Only update ticket status on approval/rejection/resolution via backend (already done in _send_brevo_email)
      setTimeout(() => {
        onClose();
        if (onSend) onSend();
      }, 1500);
    } catch (err) {
      console.error('Email error:', err.message);
      setError(err.message || 'Failed to send email');
      setLoading(false);
    }
  };

  const getDefaultSubject = (type) => {
    const subjects = {
      approval: "Service Request Approved - V-Serve",
      rejection: "Service Request Update - V-Serve",
      creation: "Ticket Created Successfully - V-Serve",
      resolution: "Service Request Resolved - V-Serve",
    };
    return subjects[type] || "V-Serve Notification";
  };

  const handleSignOut = async () => {
    try { await supabase.auth.signOut(); onClose(); }
    catch (error) { console.error('Sign out failed:', error); }
  };

  if (!isOpen) return null;

  const templateLabel = TEMPLATE_TYPES.find(t => t.value === activeTemplate)?.label || activeTemplate;

  return (
    <EmailModalPortal>
      <div
        className="email-modal-overlay"
        onClick={handleOverlayClick}
        onKeyDown={handleKeyDown}
        tabIndex={-1}
        ref={modalRef}
      >
        <div className="email-modal" onClick={e => e.stopPropagation()}>
          <div className="email-modal-header">
            <h2>Compose {templateLabel}</h2>
            <button
              className="close-button"
              onClick={onClose}
              type="button"
              aria-label="Close"
              disabled={loading}
            >
              ×
            </button>
          </div>

          {success ? (
            <div className="email-success">
              <div className="success-icon">✓</div>
              <h3>Email Sent Successfully!</h3>
              <p>The customer has been notified about their ticket.</p>
            </div>
          ) : (
            <form onSubmit={handleSend}>
              <div className="email-modal-content">

                {/* Template selector */}
                <div className="template-selector">
                  <label style={{ fontWeight: 600, fontSize: 13, color: '#475569', display: 'block', marginBottom: 8 }}>
                    Email Template
                  </label>
                  <div className="template-options">
                    {TEMPLATE_TYPES.map(t => (
                      <button
                        key={t.value}
                        type="button"
                        onClick={() => handleTemplateChange(t.value)}
                        className={`template-option ${activeTemplate === t.value ? 'active' : ''}`}
                      >
                        <span style={{ marginRight: 6 }}>{t.icon}</span>
                        {t.label}
                      </button>
                    ))}
                  </div>
                </div>

                {/* Recipient email */}
                <div className="email-field">
                  <label htmlFor="user_email">To:</label>
                  <div className="email-input-container">
                    <input
                      id="user_email"
                      name="user_email"
                      type="email"
                      value={customerEmail}
                      onChange={(e) => setCustomerEmail(e.target.value)}
                      className={`email-input ${error ? 'input-error' : ''}`}
                      required
                      placeholder="Enter customer email"
                    />
                    {fetching && (
                      <div className="email-loading-indicator">
                        <span className="loading-spinner"></span>
                      </div>
                    )}
                  </div>
                  {error && <div className="email-field-error">{error}</div>}
                </div>

                {/* Rejection reason (only for rejection template) */}
                {activeTemplate === 'rejection' && (
                  <div className="email-field">
                    <label htmlFor="rejection_reason">Reason for Rejection:</label>
                    <textarea
                      id="rejection_reason"
                      name="rejection_reason"
                      value={rejectionReason}
                      onChange={(e) => setRejectionReason(e.target.value)}
                      className="email-textarea"
                      rows={3}
                      placeholder="Optional: Explain why this ticket was rejected..."
                    />
                  </div>
                )}

                {/* Resolution notes (only for resolution template) */}
                {activeTemplate === 'resolution' && (
                  <div className="email-field">
                    <label htmlFor="resolution_notes">Resolution Notes:</label>
                    <textarea
                      id="resolution_notes"
                      name="resolution_notes"
                      value={resolutionNotes}
                      onChange={(e) => setResolutionNotes(e.target.value)}
                      className="email-textarea"
                      rows={3}
                      placeholder="Optional: Summarize how the issue was resolved..."
                    />
                  </div>
                )}

                {/* Email content preview */}
                <div className="email-field">
                  <label htmlFor="message">Email Preview:</label>
                  <textarea
                    id="message"
                    name="message"
                    value={emailContent}
                    readOnly
                    className="email-textarea email-preview"
                    rows={12}
                    required
                  />
                </div>

              </div>

              <div className="email-modal-footer">
                <button
                  type="button"
                  className="cancel-button"
                  onClick={onClose}
                  disabled={loading}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="send-button"
                  disabled={loading || fetching}
                >
                  {loading ? 'Sending...' : 'Send Email'}
                </button>
              </div>
            </form>
          )}
        </div>
      </div>
    </EmailModalPortal>
  );
};

export default EmailModal;
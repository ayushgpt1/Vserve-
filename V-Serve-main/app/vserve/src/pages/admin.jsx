import { useState, useEffect } from "react";
import { supabase } from "../supabaseClient";
import { FaUser, FaCalendarAlt, FaClock, FaTicketAlt, FaCheckCircle, FaExclamationTriangle, FaUserCircle, FaEnvelope } from "react-icons/fa";
import EmailModal from "../components/EmailModal";
import "./Admin.css";

export default function Admin() {
  const [tickets, setTickets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState("All");
  const [showUserMenu, setShowUserMenu] = useState(false);
  const [selectedTicket, setSelectedTicket] = useState(null);
  const [showEmailModal, setShowEmailModal] = useState(false);
  const [emailModalTicket, setEmailModalTicket] = useState(null);
  const [emailModalTemplate, setEmailModalTemplate] = useState("approval");

  useEffect(() => {
    // Check if user is admin
    supabase.auth.getSession().then(async ({ data: { session } }) => {
      if (!session?.user) return;

      const { data: profile } = await supabase
        .from("profiles")
        .select("role")
        .eq("id", session.user.id)
        .single();

      if (profile?.role !== "admin") {
        // Redirect non-admins
        window.location.href = "/chat";
        return;
      }

      // Subscribe to tickets in real-time
      const channel = supabase
        .channel("tickets-changes")
        .on("postgres_changes", { event: "*", schema: "public", table: "tickets" }, () => {
          fetchTickets();
        })
        .subscribe();

      fetchTickets();

      return () => {
        supabase.removeChannel(channel);
      };
    });
  }, []);

  const fetchTickets = async () => {
    try {
      const { data, error } = await supabase
        .from("tickets")
        .select("*")
        .order("created_at", { ascending: false });

      if (error) throw error;
      setTickets(data || []);
      setLoading(false);
    } catch (error) {
      console.error("Error fetching tickets:", error);
      setLoading(false);
    }
  };

  const filteredTickets = filter === "All" ? tickets : tickets.filter((t) => t.status === filter);

  const openCount = tickets.filter((t) => t.status === "Open").length;
  const inProgressCount = tickets.filter((t) => t.status === "In Progress").length;
  const closedCount = tickets.filter((t) => t.status === "Closed").length;
  const overdueCount = tickets.filter((t) => t.deadline && new Date(t.deadline) < new Date()).length;

  const getStatusBorderColor = (status) => {
    switch (status) {
      case "Open": return "#3b82f6";
      case "In Progress": return "#f59e0b";
      case "Closed": return "#10b981";
      case "Overdue": return "#ef4444";
      default: return "#6b7280";
    }
  };

  const formatDate = (dateString) => {
    if (!dateString) return "N/A";
    try {
      const date = new Date(dateString);
      return date.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
    } catch {
      return dateString;
    }
  };

  const formatTime = (timeString) => {
    if (!timeString) return "";
    return timeString;
  };

  const handleApproveTicket = async (e, ticket) => {
    e.stopPropagation();
    setEmailModalTicket(ticket);
    setEmailModalTemplate("approval");
    setShowEmailModal(true);
  };

  const handleRejectTicket = async (e, ticket) => {
    e.stopPropagation();
    setEmailModalTicket(ticket);
    setEmailModalTemplate("rejection");
    setShowEmailModal(true);
  };

  const handleEmailSent = () => {
    setTickets([...tickets]);
    fetchTickets();
  };

  if (loading) {
    return (
      <div className="dashboard">
        <div className="content">
          <div className="loading-container">
            <div className="loading-spinner"></div>
            <p>Loading tickets...</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="dashboard">
      <nav className="navbar">
        <div className="nav-left">
          <h1>Admin Dashboard</h1>
        </div>
        <div className="nav-right">
          <div className="user-menu" onClick={() => setShowUserMenu(!showUserMenu)}>
            <span className="user-email">{/* email populated in modal if needed */}</span>
            <FaUserCircle className="avatar" />
            {showUserMenu && (
              <div className="user-dropdown">
                <button
                  className="btn-logout"
                  onClick={async (e) => {
                    e.stopPropagation();
                    try {
                      await supabase.auth.signOut();
                      window.location.href = "/login";
                    } catch (error) {
                      console.error("Logout error:", error);
                    }
                  }}
                >
                  Logout
                </button>
              </div>
            )}
          </div>
        </div>
      </nav>

      <div className="content">
        <div className="stats">
          <div className="stat-card">
            <div className="stat-icon open">
              <FaTicketAlt />
            </div>
            <div className="stat-content">
              <h3>{openCount}</h3>
              <p>Open Tickets</p>
            </div>
          </div>
          <div className="stat-card">
            <div className="stat-icon progress">
              <FaClock />
            </div>
            <div className="stat-content">
              <h3>{inProgressCount}</h3>
              <p>In Progress</p>
            </div>
          </div>
          <div className="stat-card">
            <div className="stat-icon closed">
              <FaCheckCircle />
            </div>
            <div className="stat-content">
              <h3>{closedCount}</h3>
              <p>Closed</p>
            </div>
          </div>
          <div className="stat-card">
            <div className="stat-icon overdue">
              <FaExclamationTriangle />
            </div>
            <div className="stat-content">
              <h3>{overdueCount}</h3>
              <p>Overdue</p>
            </div>
          </div>
        </div>

        <div className="filters">
          <span className={filter === "All" ? "active" : ""} onClick={() => setFilter("All")}>All</span>
          <span className={filter === "Open" ? "active" : ""} onClick={() => setFilter("Open")}>Open</span>
          <span className={filter === "In Progress" ? "active" : ""} onClick={() => setFilter("In Progress")}>In Progress</span>
          <span className={filter === "Closed" ? "active" : ""} onClick={() => setFilter("Closed")}>Closed</span>
        </div>

        <div className="tickets">
          {filteredTickets.length === 0 ? (
            <div className="empty-state">
              <h3>No tickets found</h3>
              <p>There are no tickets matching your filter.</p>
            </div>
          ) : (
            filteredTickets.map((t) => (
              <div className="ticket-card" key={t.id} style={{ borderLeftColor: getStatusBorderColor(t.status) }} onClick={() => setSelectedTicket(t)}>
                <div className="ticket-header">
                  <h4>{t.issue_title || "Untitled Issue"}</h4>
                  <span className={`status-badge ${t.status ? t.status.replace(" ", "").toLowerCase() : ""}`}>{t.status}</span>
                </div>
                <div className="ticket-body">
                  <div className="ticket-user">
                    <FaUser className="ticket-icon" />
                    <span>{t.first_name} {t.last_name}</span>
                  </div>
                  <p className="ticket-desc">{t.issue_description}</p>
                </div>
                <div className="ticket-footer">
                  <div className="ticket-dates">
                    <span className="ticket-date">
                      <FaCalendarAlt className="ticket-icon" />
                      {formatDate(t.created_at)}
                    </span>
                    {t.scheduled_time && (
                      <span className="ticket-due">
                        <FaClock className="ticket-icon" />
                        Due: {formatTime(t.scheduled_time)}
                      </span>
                    )}
                  </div>
                  <div className="ticket-actions">
                    <button className="btn-approve" onClick={(e) => handleApproveTicket(e, t)}>
                      <FaEnvelope className="btn-icon" /> Approve
                    </button>
                    <button className="btn-reject" onClick={(e) => handleRejectTicket(e, t.id)}>Reject</button>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Ticket Detail Modal */}
      {selectedTicket && !showEmailModal && (
        <div className="modal-overlay" onClick={() => setSelectedTicket(null)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div className="modal-title">
                <h3>{selectedTicket.issue_title || "Ticket Details"}</h3>
                <span className={`status-badge ${selectedTicket.status ? selectedTicket.status.replace(" ", "").toLowerCase() : ""}`}>{selectedTicket.status}</span>
              </div>
              <button className="btn-close" onClick={() => setSelectedTicket(null)}>&times;</button>
            </div>
            <div className="modal-body">
              <div className="detail-section">
                <h4>Customer Information</h4>
                <div className="detail-grid">
                  <div className="detail-item">
                    <label>Full Name</label>
                    <span>{selectedTicket.first_name} {selectedTicket.last_name}</span>
                  </div>
                  <div className="detail-item">
                    <label>Contact Number</label>
                    <span>{selectedTicket.contact_no || "Not provided"}</span>
                  </div>
                  <div className="detail-item full-width">
                    <label>Address</label>
                    <span>{selectedTicket.address || "Not provided"}</span>
                  </div>
                </div>
              </div>
              <div className="detail-section">
                <h4>Issue Details</h4>
                <div className="detail-grid">
                  <div className="detail-item full-width">
                    <label>Description</label>
                    <p className="detail-desc">{selectedTicket.issue_description}</p>
                  </div>
                </div>
              </div>
              <div className="detail-section">
                <h4>Timeline</h4>
                <div className="detail-grid">
                  <div className="detail-item">
                    <label>Created</label>
                    <span>{formatDate(selectedTicket.created_at)}</span>
                  </div>
                  <div className="detail-item">
                    <label>Scheduled Time</label>
                    <span>{selectedTicket.scheduled_time || "Not set"}</span>
                  </div>
                  <div className="detail-item">
                    <label>Deadline</label>
                    <span className={new Date(selectedTicket.deadline) < new Date() ? "overdue" : ""}>{formatDate(selectedTicket.deadline)}</span>
                  </div>
                </div>
              </div>
            </div>
            <div className="modal-footer">
              <button className="btn-approve" onClick={(e) => handleApproveTicket(e, selectedTicket)}>
                <FaEnvelope className="btn-icon" /> Compose Reply
              </button>
              <button className="btn-reject" onClick={(e) => handleRejectTicket(e, selectedTicket.id)}>Reject</button>
            </div>
          </div>
        </div>
      )}

      {/* Email Modal */}
      <EmailModal
        isOpen={showEmailModal}
        onClose={() => { setShowEmailModal(false); setEmailModalTicket(null); setEmailModalTemplate("approval"); }}
        ticket={emailModalTicket}
        onSend={handleEmailSent}
        templateType={emailModalTemplate}
      />
    </div>
  );
}

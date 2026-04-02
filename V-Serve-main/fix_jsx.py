import os

content = r'''import { useState, useEffect } from "react";
import { db, auth } from "../firebaseConfig";
import { collection, onSnapshot } from "firebase/firestore";
import { FaUser, FaCalendarAlt, FaClock, FaTicketAlt, FaCheckCircle, FaExclamationTriangle, FaUserCircle } from "react-icons/fa";
import "./Admin.css";

export default function Admin() {
  const [tickets, setTickets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState("All");

  useEffect(() => {
    const unsubscribe = onSnapshot(collection(db, "tickets"), (snapshot) => {
      const ticketList = snapshot.docs.map((doc) => ({
        id: doc.id,
        ...doc.data(),
      }));
      setTickets(ticketList);
      setLoading(false);
    });

    return () => unsubscribe();
  }, []);

  const filteredTickets = filter === "All" ? tickets : tickets.filter((t) => t.status === filter);

  const openCount = tickets.filter((t) => t.status === "Open").length;
  const inProgressCount = tickets.filter((t) => t.status === "In Progress").length;
  const closedCount = tickets.filter((t) => t.status === "Closed").length;
  const overdueCount = tickets.filter((t) => t.due && new Date(t.due) < new Date()).length;

  const getStatusBorderColor = (status) => {
    switch (status) {
      case "Open":
        return "#3b82f6";
      case "In Progress":
        return "#f59e0b";
      case "Closed":
        return "#10b981";
      case "Overdue":
        return "#ef4444";
      default:
        return "#6b7280";
    }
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
          <span className="user-email">{auth.currentUser?.email || "admin@example.com"}</span>
          <FaUserCircle className="avatar" />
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
              <div className="ticket-card" key={t.id} style={{ borderLeftColor: getStatusBorderColor(t.status) }}>
                <div className="ticket-header">
                  <h4>{t.title}</h4>
                  <span className={`status-badge ${t.status.replace(" ", "").toLowerCase()}`}>{t.status}</span>
                </div>
                <div className="ticket-body">
                  <div className="ticket-user">
                    <FaUser className="ticket-icon" />
                    <span>{t.user}</span>
                  </div>
                  <p className="ticket-desc">{t.desc}</p>
                </div>
                <div className="ticket-footer">
                  <div className="ticket-dates">
                    <span className="ticket-date">
                      <FaCalendarAlt className="ticket-icon" />
                      {t.date}
                    </span>
                    {t.due && (
                      <span className="ticket-due">
                        <FaClock className="ticket-icon" />
                        Due: {t.due}
                      </span>
                    )}
                  </div>
                  <div className="ticket-actions">
                    <button className="btn-approve">Approve</button>
                    <button className="btn-reject">Reject</button>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
'''

with open('app/vserve/src/pages/admin.jsx', 'w', encoding='utf-8') as f:
    f.write(content)
print('Done')
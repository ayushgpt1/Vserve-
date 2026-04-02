content = r'''/* Global Styles */
*, *::before, *::after {
  box-sizing: border-box;
}

body {
  font-family: 'Inter', system-ui, -apple-system, sans-serif;
  background: #f1f5f9;
  margin: 0;
  padding: 0;
  color: #1e293b;
  line-height: 1.5;
}

.dashboard {
  min-height: 100vh;
  background: #f1f5f9;
  width: 100%;
}

/* Navigation Bar */
.navbar {
  background: #ffffff;
  border-bottom: 1px solid #e2e8f0;
  padding: 1rem 2rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
  position: sticky;
  top: 0;
  z-index: 100;
}

.nav-left h1 {
  margin: 0;
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
}

.nav-right {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.user-email {
  font-size: 0.875rem;
  color: #64748b;
  font-weight: 500;
}

.avatar {
  font-size: 1.75rem;
  color: #94a3b8;
}

/* Content Container */
.content {
  max-width: 1440px;
  margin: 0 auto;
  padding: 2rem;
  width: 100%;
}

/* Loading State */
.loading-container {
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  min-height: 50vh;
  background: #ffffff;
  border-radius: 16px;
  padding: 3rem;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.loading-spinner {
  width: 48px;
  height: 48px;
  border: 4px solid #e2e8f0;
  border-top-color: #3b82f6;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  margin-bottom: 1rem;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* Statistics Cards */
.stats {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 1.5rem;
  margin-bottom: 2rem;
}

.stat-card {
  background: #ffffff;
  border-radius: 16px;
  padding: 1.5rem;
  display: flex;
  align-items: center;
  gap: 1rem;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08), 0 1px 2px rgba(0, 0, 0, 0.04);
  transition: all 0.2s ease;
}

.stat-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
}

.stat-icon {
  width: 3.5rem;
  height: 3.5rem;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.5rem;
  color: #ffffff;
  flex-shrink: 0;
}

.stat-icon.open { background: linear-gradient(135deg, #3b82f6, #2563eb); }
.stat-icon.progress { background: linear-gradient(135deg, #f59e0b, #d97706); }
.stat-icon.closed { background: linear-gradient(135deg, #10b981, #059669); }
.stat-icon.overdue { background: linear-gradient(135deg, #ef4444, #dc2626); }

.stat-content h3 {
  margin: 0;
  font-size: 1.75rem;
  font-weight: 700;
  color: #0f172a;
}

.stat-content p {
  margin: 0.25rem 0 0;
  font-size: 0.8125rem;
  color: #64748b;
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

/* Filters */
.filters {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 2rem;
  background: #ffffff;
  border-radius: 12px;
  padding: 0.375rem;
  width: fit-content;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}

.filters span {
  padding: 0.625rem 1.25rem;
  cursor: pointer;
  font-weight: 500;
  color: #64748b;
  border-radius: 8px;
  font-size: 0.875rem;
  transition: all 0.2s ease;
  user-select: none;
}

.filters span:hover {
  background: #f1f5f9;
  color: #334155;
}

.filters .active {
  background: #3b82f6;
  color: #ffffff;
  font-weight: 600;
}

/* Empty State */
.empty-state {
  text-align: center;
  padding: 4rem 2rem;
  background: #ffffff;
  border-radius: 16px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}

.empty-state h3 {
  margin: 0 0 0.5rem;
  color: #334155;
  font-size: 1.25rem;
  font-weight: 600;
}

.empty-state p {
  margin: 0;
  color: #94a3b8;
  font-size: 0.9375rem;
}

/* Tickets Grid */
.tickets {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 1.5rem;
}

/* Ticket Card */
.ticket-card {
  background: #ffffff;
  border-radius: 16px;
  border-left: 4px solid #64748b;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08), 0 1px 2px rgba(0, 0, 0, 0.04);
  padding: 1.5rem;
  display: flex;
  flex-direction: column;
  transition: all 0.2s ease;
  min-width: 0;
}

.ticket-card:hover {
  transform: translateY(-3px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.1);
}

.ticket-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 1rem;
  gap: 0.75rem;
}

.ticket-header h4 {
  margin: 0;
  font-size: 1.125rem;
  font-weight: 600;
  color: #0f172a;
  flex: 1;
  line-height: 1.4;
  word-break: break-word;
}

/* Status Badge */
.status-badge {
  display: inline-flex;
  align-items: center;
  padding: 0.25rem 0.75rem;
  border-radius: 9999px;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: capitalize;
  white-space: nowrap;
  flex-shrink: 0;
}

.status-badge.open {
  background: #dbeafe;
  color: #1d4ed8;
}

.status-badge.inprogress {
  background: #fef3c7;
  color: #b45309;
}

.status-badge.closed {
  background: #d1fae5;
  color: #047857;
}

/* Ticket Body */
.ticket-body {
  flex: 1;
  margin-bottom: 1rem;
}

.ticket-user {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-bottom: 0.75rem;
  font-size: 0.875rem;
  color: #475569;
  font-weight: 500;
}

.ticket-user .ticket-icon {
  color: #94a3b8;
  font-size: 0.875rem;
}

.ticket-desc {
  margin: 0;
  font-size: 0.875rem;
  color: #64748b;
  line-height: 1.6;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

/* Ticket Footer */
.ticket-footer {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  padding-top: 1rem;
  border-top: 1px solid #f1f5f9;
  margin-top: auto;
}

.ticket-dates {
  display: flex;
  gap: 1rem;
  flex-wrap: wrap;
}

.ticket-date,
.ticket-due {
  display: flex;
  align-items: center;
  gap: 0.375rem;
  font-size: 0.75rem;
  color: #94a3b8;
}

.ticket-due {
  color: #ef4444;
  font-weight: 500;
}

.ticket-icon {
  font-size: 0.75rem;
  color: inherit;
  opacity: 0.7;
}

/* Buttons */
.ticket-actions {
  display: flex;
  gap: 0.5rem;
}

.btn-approve {
  background: linear-gradient(135deg, #3b82f6, #2563eb);
  color: #ffffff;
  border: none;
  padding: 0.5rem 1rem;
  border-radius: 8px;
  font-size: 0.8125rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
  flex: 1;
}

.btn-approve:hover {
  background: linear-gradient(135deg, #2563eb, #1d4ed8);
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(59, 130, 246, 0.3);
}

.btn-reject {
  background: transparent;
  color: #ef4444;
  border: 1.5px solid #ef4444;
  padding: 0.5rem 1rem;
  border-radius: 8px;
  font-size: 0.8125rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
  flex: 1;
}

.btn-reject:hover {
  background: #fef2f2;
  transform: translateY(-1px);
}

/* Responsive - Tablet */
@media (max-width: 1024px) {
  .tickets {
    grid-template-columns: repeat(2, 1fr);
  }
  
  .stats {
    grid-template-columns: repeat(2, 1fr);
  }
}

/* Responsive - Mobile */
@media (max-width: 768px) {
  .content {
    padding: 1rem;
  }
  
  .tickets {
    grid-template-columns: 1fr;
    gap: 1rem;
  }
  
  .stats {
    grid-template-columns: 1fr;
  }
  
  .navbar {
    padding: 1rem;
    flex-direction: column;
    gap: 0.75rem;
  }
  
  .filters {
    width: 100%;
    overflow-x: auto;
    justify-content: flex-start;
  }
  
  .filters span {
    padding: 0.5rem 1rem;
    white-space: nowrap;
  }
  
  .ticket-header h4 {
    font-size: 1rem;
  }
}
'''

with open('app/vserve/src/pages/admin.css', 'w', encoding='utf-8') as f:
    f.write(content)
print('CSS updated')
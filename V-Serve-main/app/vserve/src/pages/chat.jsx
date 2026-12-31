import React, { useState, useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";
import { supabase } from "../supabaseClient";
import SpeechRecognition, { useSpeechRecognition } from 'react-speech-recognition';
import "./chat.css";

const db = supabase;

// ── DateTime Picker Component ──────────────────────────────────────────────
const DateTimePicker = ({ onConfirm }) => {
  const today = new Date();
  const [viewYear, setViewYear] = useState(today.getFullYear());
  const [viewMonth, setViewMonth] = useState(today.getMonth()); // 0-indexed
  const [selectedDate, setSelectedDate] = useState(null);
  const [hour, setHour] = useState(10);
  const [minute, setMinute] = useState(0);
  const [ampm, setAmpm] = useState("AM");

  const monthNames = ["January","February","March","April","May","June",
                      "July","August","September","October","November","December"];

  const daysInMonth = new Date(viewYear, viewMonth + 1, 0).getDate();
  const firstDayOfMonth = new Date(viewYear, viewMonth, 1).getDay(); // 0=Sun

  const prevMonth = () => {
    if (viewMonth === 0) { setViewMonth(11); setViewYear(y => y - 1); }
    else setViewMonth(m => m - 1);
  };
  const nextMonth = () => {
    if (viewMonth === 11) { setViewMonth(0); setViewYear(y => y + 1); }
    else setViewMonth(m => m + 1);
  };

  const handleConfirm = () => {
    if (!selectedDate) return;
    const pad = n => String(n).padStart(2, "0");
    const formatted = `${viewYear}-${pad(viewMonth + 1)}-${pad(selectedDate)} ${pad(hour)}:${pad(minute)} ${ampm}`;
    onConfirm(formatted);
  };

  const isPast = (day) => {
    const d = new Date(viewYear, viewMonth, day);
    d.setHours(0,0,0,0);
    const t = new Date(); t.setHours(0,0,0,0);
    return d < t;
  };

  const cells = [];
  for (let i = 0; i < firstDayOfMonth; i++) cells.push(null);
  for (let d = 1; d <= daysInMonth; d++) cells.push(d);

  return (
    <div className="dtp-overlay">
      <div className="dtp-card">
        <p className="dtp-title">Select Date & Time</p>

        {/* Month nav */}
        <div className="dtp-month-nav">
          <button onClick={prevMonth}>‹</button>
          <span>{monthNames[viewMonth]} {viewYear}</span>
          <button onClick={nextMonth}>›</button>
        </div>

        {/* Weekday headers */}
        <div className="dtp-grid">
          {["Su","Mo","Tu","We","Th","Fr","Sa"].map(d => (
            <div key={d} className="dtp-weekday">{d}</div>
          ))}
          {cells.map((day, i) => (
            <div
              key={i}
              className={`dtp-day ${!day ? "empty" : ""} ${day && isPast(day) ? "past" : ""} ${day === selectedDate ? "selected" : ""}`}
              onClick={() => day && !isPast(day) && setSelectedDate(day)}
            >
              {day || ""}
            </div>
          ))}
        </div>

        {/* Time picker */}
        <div className="dtp-time">
          <select value={hour} onChange={e => setHour(Number(e.target.value))}>
            {Array.from({length: 12}, (_, i) => i + 1).map(h => (
              <option key={h} value={h}>{String(h).padStart(2,"0")}</option>
            ))}
          </select>
          <span>:</span>
          <select value={minute} onChange={e => setMinute(Number(e.target.value))}>
            {[0,15,30,45].map(m => (
              <option key={m} value={m}>{String(m).padStart(2,"0")}</option>
            ))}
          </select>
          <select value={ampm} onChange={e => setAmpm(e.target.value)}>
            <option>AM</option>
            <option>PM</option>
          </select>
        </div>

        <button
          className="dtp-confirm"
          disabled={!selectedDate}
          onClick={handleConfirm}
        >
          Confirm
        </button>
      </div>
    </div>
  );
};
// ──────────────────────────────────────────────────────────────────────────

const Chat = () => {
  const [message, setMessage] = useState("");
  const [inputFocused, setInputFocused] = useState(false);
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [chats, setChats] = useState([]);
  const [userId, setUserId] = useState(null);
  const [currentChatId, setCurrentChatId] = useState(null);
  const [editingChatId, setEditingChatId] = useState(null);
  const [newChatName, setNewChatName] = useState("");
  const [menuOpen, setMenuOpen] = useState(null);
  const [showDatePicker, setShowDatePicker] = useState(false);
  const menuRef = useRef(null);
  const navigate = useNavigate();

  const { transcript, listening, resetTranscript, browserSupportsSpeechRecognition } = useSpeechRecognition();

  useEffect(() => {
    if (!browserSupportsSpeechRecognition) console.warn("Browser does not support speech recognition.");
  }, [browserSupportsSpeechRecognition]);

  useEffect(() => {
    const handleClickOutside = (e) => {
      if (menuRef.current && !menuRef.current.contains(e.target)) setMenuOpen(null);
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  // Auth state + load user chats
  useEffect(() => {
    const { data: authSubscription } = supabase.auth.onAuthStateChange(async (event, session) => {
      if (!session?.user) {
        navigate("/login");
        return;
      }
      setUserId(session.user.id);
      await fetchChatHistory(session.user.id);
    });

    // Check existing session
    supabase.auth.getSession().then(({ data: { session } }) => {
      if (session?.user) {
        setUserId(session.user.id);
        fetchChatHistory(session.user.id);
      } else {
        navigate("/login");
      }
    });

    return () => {
      authSubscription?.subscription?.unsubscribe?.();
    };
  }, [navigate]);

  const fetchChatHistory = async (uid) => {
    try {
      const { data: chatsData, error } = await supabase
        .from("chats")
        .select("*, messages(*)")
        .eq("user_id", uid)
        .order("updated_at", { ascending: false });

      if (error) throw error;

      const userChats = chatsData || [];
      setChats(userChats);
      if (userChats.length > 0) {
        setCurrentChatId(userChats[0].chat_id);
        setMessages(userChats[0].messages || []);
      }
    } catch (error) {
      console.error("Error fetching chats:", error);
    }
  };

  const handleNewChat = async () => {
    if (!userId) return;

    const newChatId = Date.now().toString();
    setCurrentChatId(newChatId);
    setMessages([]);
    setShowDatePicker(false);

    try {
      const { error } = await supabase.from("chats").insert([
        {
          chat_id: newChatId,
          user_id: userId,
          title: "New Chat",
        },
      ]);

      if (error) throw error;
      await fetchChatHistory(userId);
    } catch (error) {
      console.error("Error creating new chat:", error);
    }
  };

  // Core send — accepts an optional override string (used by date picker)
  const sendMessage = async (overrideText) => {
    const textToSend = (overrideText ?? message).trim();
    if (!textToSend) { alert("Please enter a message"); return; }
    if (!userId) { alert("User not authenticated."); navigate("/login"); return; }

    setLoading(true);
    setShowDatePicker(false);

    try {
      const { data: { session } } = await supabase.auth.getSession();
      const token = session?.access_token;
      if (!token) throw new Error("User not authenticated");

      const response = await axios.post(
        "http://127.0.0.1:5000/chat",
        { query: textToSend },
        { headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" }, withCredentials: true }
      );

      const botText = response.data.response;

      // Show date picker if backend signals it needs a time
      if (botText.includes("<needs_time>")) {
        setShowDatePicker(true);
      }

      // Strip all control tags before displaying
      const cleanBot = botText.replace(/<needs_details>|<needs_time>|<needs_ticket>/g, "").trim();

      const userMessage = { text: textToSend, role: "user" };
      const botMessage = { text: cleanBot, role: "assistant" };
      const updatedMessages = [...messages, userMessage, botMessage];
      setMessages(updatedMessages);

      // Persist to Supabase: ensure chat exists, then upsert messages
      let chatId = currentChatId;
      if (!chatId) {
        chatId = Date.now().toString();
        const { error: insertError } = await supabase.from("chats").insert([
          {
            chat_id: chatId,
            user_id: userId,
            title: textToSend.slice(0, 20) || "Untitled Chat",
          },
        ]);
        if (insertError) throw insertError;
        setCurrentChatId(chatId);
      }

      // Upsert chat title/timestamp
      await supabase
        .from("chats")
        .upsert({
          chat_id: chatId,
          user_id: userId,
          title: textToSend.slice(0, 20) || "Untitled Chat",
          updated_at: new Date().toISOString(),
        });

      // Insert messages
      const messageRows = [
        {
          chat_id: chatId,
          role: "user",
          content: textToSend,
        },
        {
          chat_id: chatId,
          role: "assistant",
          content: cleanBot,
        },
      ];
      const { error: msgError } = await supabase.from("messages").insert(messageRows);
      if (msgError) throw msgError;

      setChats(prev =>
        prev.map((c) =>
          c.chat_id === chatId
            ? { ...c, messages: updatedMessages, updated_at: new Date().toISOString() }
            : c
        )
      );
      setMessage("");
    } catch (error) {
      console.error("Message send error:", error);
      if (axios.isAxiosError(error)) {
        alert(error.response ? `Failed: ${error.response.data.error || "Server error"}` : "Cannot reach server.");
      } else {
        alert("Failed to send message. Please try again.");
      }
    } finally {
      setLoading(false);
    }
  };

  const handleSendMessage = () => sendMessage();

  // Called by DateTimePicker when user confirms a date/time
  const handleDateTimeConfirm = (formatted) => {
    setMessage(formatted);
    sendMessage(formatted);
  };

  const handleSignOut = async () => {
    try { await supabase.auth.signOut(); navigate("/login"); }
    catch (error) { console.error("Sign out failed:", error); }
  };

  const handleDeleteChat = async (chatId) => {
    try {
      await supabase.from("messages").delete().eq("chat_id", chatId);
      await supabase.from("chats").delete().eq("chat_id", chatId);
      setChats(prev => prev.filter(c => c.chat_id !== chatId));
      if (currentChatId === chatId) { setCurrentChatId(null); setMessages([]); }
    } catch (error) {
      console.error("Error deleting chat:", error);
    }
  };

  const handleEditChatName = (chatId, title) => { setEditingChatId(chatId); setNewChatName(title); setMenuOpen(null); };

  const saveChatName = async (chatId) => {
    const updatedChats = chats.map(c => c.chat_id === chatId ? { ...c, title: newChatName } : c);
    await supabase.from("chats").update({ title: newChatName }).eq("chat_id", chatId);
    setChats(updatedChats);
    setEditingChatId(null);
  };

  const toggleVoiceInput = () => {
    if (listening) { SpeechRecognition.stopListening(); resetTranscript(); }
    else SpeechRecognition.startListening({ continuous: true });
  };

  useEffect(() => { if (transcript) setMessage(transcript); }, [transcript]);

  return (
    <div className="chat-container">
      <div className="side-panel">
        <h3>Your Chats</h3>
        <button className="new-chat-btn" onClick={handleNewChat}>
          <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <line x1="12" y1="5" x2="12" y2="19"></line><line x1="5" y1="12" x2="19" y2="12"></line>
          </svg>
          New Chat
        </button>

        <div className="chat-list">
          {chats.map((chat) => (
            <div key={chat.chat_id} className={`chat-item ${chat.chat_id === currentChatId ? "active" : ""}`}>
              {editingChatId === chat.chat_id ? (
                <input type="text" value={newChatName} onChange={e => setNewChatName(e.target.value)}
                  onBlur={() => saveChatName(chat.chat_id)} onKeyDown={e => e.key === "Enter" && saveChatName(chat.chat_id)}
                  autoFocus className="chat-input" />
              ) : (
                <span onClick={() => { setCurrentChatId(chat.chat_id); setMessages(chat.messages || []); setShowDatePicker(false); }}>
                  {chat.title}
                </span>
              )}
              <div className="menu-container" ref={menuRef}>
                <button className="menu-button" onClick={e => { e.stopPropagation(); setMenuOpen(menuOpen === chat.chat_id ? null : chat.chat_id); }}>⋮</button>
                {menuOpen === chat.chat_id && (
                  <div className="dropdown-menu">
                    <button onClick={() => handleEditChatName(chat.chat_id, chat.title)}>Rename</button>
                    <button onClick={() => handleDeleteChat(chat.chat_id)}>Delete</button>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>

        <button className="sign-out-btn" onClick={handleSignOut}>Sign Out</button>
      </div>

      <div className="chat-area">
        <h2>Chat Assistant</h2>
        <div className="messages">
          {messages.map((msg, index) => (
            <div key={index} className={msg.role === "user" ? "user-message" : "assistant-message"}>
              {msg.content || msg.text}
            </div>
          ))}
        </div>

        {/* Calendar pops up above the input when needs_time is detected */}
        {showDatePicker && <DateTimePicker onConfirm={handleDateTimeConfirm} />}

        <div className="input-container">
          <div style={{ position: 'relative', flex: 1, display: 'flex', alignItems: 'center' }}>
            <button
              type="button"
              onClick={toggleVoiceInput}
              disabled={loading}
              style={{
                position: 'absolute',
                left: '0.5rem',
                zIndex: 10,
                background: 'transparent',
                border: `1px solid ${listening ? '#2563eb' : '#6b7280'}`,
                borderRadius: '50%',
                width: '32px',
                height: '32px',
                minWidth: '32px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                cursor: loading ? 'not-allowed' : 'pointer',
                opacity: loading ? 0.4 : 1,
                color: listening ? '#2563eb' : '#ec4899',
                padding: 0,
              }}
            >
              {listening ? (
                <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M12 1v22M17 5h-1.5a3.5 3.5 0 0 0 0 7H17a3.5 3.5 0 0 1 0 7h-1.5M7 5H5.5a3.5 3.5 0 0 0 0 7H7a3.5 3.5 0 0 1 0 7H5.5"/>
                </svg>
              ) : (
                <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/>
                  <path d="M19 10v2a7 7 0 0 1-14 0v-2"/>
                  <line x1="12" y1="19" x2="12" y2="22"/>
                  <line x1="8" y1="22" x2="16" y2="22"/>
                </svg>
              )}
            </button>
            <textarea
              style={{
                flex: 1,
                minHeight: '24px',
                maxHeight: '120px',
                background: 'transparent',
                border: `1px solid ${inputFocused ? '#2563eb' : '#374151'}`,
                borderRadius: '0.5rem',
                outline: 'none',
                color: '#f3f4f6',
                fontSize: '0.875rem',
                lineHeight: '1.5',
                resize: 'none',
                padding: '0.5rem 0.5rem 0.5rem 2.75rem',
                width: '100%',
                boxSizing: 'border-box',
              }}
              value={message}
              onFocus={() => setInputFocused(true)}
              onBlur={() => setInputFocused(false)}
              onChange={e => setMessage(e.target.value)}
              onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); handleSendMessage(); } }}
              placeholder="Type your message here..."
              rows="1"
            />
          </div>
          <button onClick={handleSendMessage} disabled={loading || !message.trim()} style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', minHeight: '24px', width: '44px', minWidth: '44px' }}>
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <line x1="5" y1="12" x2="19" y2="12" />
              <polyline points="12 5 19 12 12 19" />
            </svg>
          </button>
        </div>
      </div>
    </div>
  );
};

export default Chat;

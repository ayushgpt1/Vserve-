import React, { useState, useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";
import { auth } from "../firebaseConfig";
import { onAuthStateChanged, signOut } from "firebase/auth";
import { doc, getDoc, updateDoc, arrayUnion, getFirestore, setDoc } from "firebase/firestore";
import SpeechRecognition, { useSpeechRecognition } from 'react-speech-recognition';
import "./chat.css";

const db = getFirestore();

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
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [chats, setChats] = useState([]);
  const [userId, setUserId] = useState(null);
  const [currentChatId, setCurrentChatId] = useState(null);
  const [editingChatId, setEditingChatId] = useState(null);
  const [newChatName, setNewChatName] = useState("");
  const [menuOpen, setMenuOpen] = useState(null);
  const [showDatePicker, setShowDatePicker] = useState(false); // ← NEW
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

  useEffect(() => {
    const unsubscribe = onAuthStateChanged(auth, async (user) => {
      if (!user) { navigate("/login"); return; }
      setUserId(user.uid);
      fetchChatHistory(user.uid);
    });
    return () => unsubscribe();
  }, [navigate]);

  const fetchChatHistory = async (uid) => {
    try {
      const docRef = doc(db, "chat_saves", uid);
      const docSnap = await getDoc(docRef);
      if (docSnap.exists()) {
        const userChats = Array.isArray(docSnap.data().chats) ? docSnap.data().chats : [];
        setChats(userChats);
        if (userChats.length > 0) {
          setCurrentChatId(userChats[0].id);
          setMessages(userChats[0].messages || []);
        }
      }
    } catch (error) { console.error("Error fetching chats:", error); }
  };

  const handleNewChat = async () => {
    const newChatId = Date.now().toString();
    setCurrentChatId(newChatId);
    setMessages([]);
    setShowDatePicker(false);
    try {
      const docRef = doc(db, "chat_saves", userId);
      const docSnap = await getDoc(docRef);
      if (!docSnap.exists()) await setDoc(docRef, { chats: [] });
      await updateDoc(docRef, { chats: arrayUnion({ id: newChatId, title: "New Chat", messages: [] }) });
      fetchChatHistory(userId);
    } catch (error) { console.error("Error creating new chat:", error); }
  };

  // Core send — accepts an optional override string (used by date picker)
  const sendMessage = async (overrideText) => {
    const textToSend = (overrideText ?? message).trim();
    if (!textToSend) { alert("Please enter a message"); return; }
    if (!userId) { alert("User not authenticated."); navigate("/login"); return; }

    setLoading(true);
    setShowDatePicker(false);

    try {
      const token = await auth.currentUser?.getIdToken();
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

      // Persist to Firestore
      const docRef = doc(db, "chat_saves", userId);
      const docSnap = await getDoc(docRef);
      const userChats = docSnap.exists() && Array.isArray(docSnap.data().chats) ? docSnap.data().chats : [];

      let updatedChats;
      if (!currentChatId) {
        const chatId = Date.now().toString();
        const newChat = { id: chatId, title: textToSend.slice(0, 20) || "Untitled Chat", messages: updatedMessages };
        updatedChats = [...userChats, newChat];
        setCurrentChatId(chatId);
      } else {
        updatedChats = userChats.map(c => c.id === currentChatId ? { ...c, messages: updatedMessages } : c);
      }

      await updateDoc(docRef, { chats: updatedChats });
      setChats(updatedChats);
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
    setMessage(formatted);        // show it in the textarea briefly
    sendMessage(formatted);       // send it immediately
  };

  const handleSignOut = async () => {
    try { await signOut(auth); navigate("/login"); }
    catch (error) { console.error("Sign out failed:", error); }
  };

  const handleDeleteChat = async (chatId) => {
    try {
      const docRef = doc(db, "chat_saves", userId);
      const docSnap = await getDoc(docRef);
      if (docSnap.exists()) {
        const updatedChats = docSnap.data().chats.filter(c => c.id !== chatId);
        await updateDoc(docRef, { chats: updatedChats });
        setChats(updatedChats);
        if (currentChatId === chatId) { setCurrentChatId(null); setMessages([]); }
      }
    } catch (error) { console.error("Error deleting chat:", error); }
  };

  const handleEditChatName = (chatId, title) => { setEditingChatId(chatId); setNewChatName(title); setMenuOpen(null); };

  const saveChatName = async (chatId) => {
    const updatedChats = chats.map(c => c.id === chatId ? { ...c, title: newChatName } : c);
    await updateDoc(doc(db, "chat_saves", userId), { chats: updatedChats });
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
            <div key={chat.id} className={`chat-item ${chat.id === currentChatId ? "active" : ""}`}>
              {editingChatId === chat.id ? (
                <input type="text" value={newChatName} onChange={e => setNewChatName(e.target.value)}
                  onBlur={() => saveChatName(chat.id)} onKeyDown={e => e.key === "Enter" && saveChatName(chat.id)}
                  autoFocus className="chat-input" />
              ) : (
                <span onClick={() => { setCurrentChatId(chat.id); setMessages(chat.messages || []); setShowDatePicker(false); }}>
                  {chat.title}
                </span>
              )}
              <div className="menu-container" ref={menuRef}>
                <button className="menu-button" onClick={e => { e.stopPropagation(); setMenuOpen(menuOpen === chat.id ? null : chat.id); }}>⋮</button>
                {menuOpen === chat.id && (
                  <div className="dropdown-menu">
                    <button onClick={() => handleEditChatName(chat.id, chat.title)}>Rename</button>
                    <button onClick={() => handleDeleteChat(chat.id)}>Delete</button>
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
              {msg.text}
            </div>
          ))}
        </div>

        {/* Calendar pops up above the input when needs_time is detected */}
        {showDatePicker && <DateTimePicker onConfirm={handleDateTimeConfirm} />}

        <div className="input-container">
          <textarea
            value={message}
            onChange={e => setMessage(e.target.value)}
            onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); handleSendMessage(); } }}
            placeholder="Type your message here..."
            rows="1"
          />
          <button onClick={handleSendMessage} disabled={loading || !message.trim()}>⬆️</button>
          <button onClick={toggleVoiceInput} disabled={loading}>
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
        </div>
      </div>
    </div>
  );
};

export default Chat;
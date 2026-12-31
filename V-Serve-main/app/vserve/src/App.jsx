import React, { useEffect, useState } from "react";
import { BrowserRouter as Router, Routes, Route, Navigate } from "react-router-dom";
import Login from "./pages/login";
import Chat from "./pages/chat";
import AdminPage from "./pages/admin";
import { supabase } from "./supabaseClient";

// ProtectedRoute component to handle role-based access
const ProtectedRoute = ({ user, role, allowedRole, children }) => {
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  if (role !== allowedRole) {
    return <Navigate to="/chat" replace />;
  }
  return children;
};

// Home page — redirect based on auth state
const HomeRedirect = ({ user, role }) => {
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  return <Navigate to={role === "admin" ? "/admin" : "/chat"} replace />;
};

function App() {
  const [user, setUser] = useState(null);
  const [role, setRole] = useState(null);
  const [initialized, setInitialized] = useState(false);

  useEffect(() => {
    let mounted = true;

    const initAuth = async () => {
      try {
        const { data: { session }, error: sessionError } = await supabase.auth.getSession();

        if (sessionError) {
          console.error("Session error:", sessionError);
        }

        if (session?.user) {
          setUser(session.user);
          // Fetch role from profiles table
          const { data: profile } = await supabase
            .from("profiles")
            .select("role")
            .eq("id", session.user.id)
            .single();
          setRole(profile?.role || "user");
        } else {
          setUser(null);
          setRole(null);
        }
      } catch (err) {
        console.error("Auth init error:", err);
        setUser(null);
        setRole(null);
      } finally {
        if (mounted) {
          setInitialized(true);
        }
      }
    };

    initAuth();

    // Listen for auth state changes (login, logout, OAuth callback)
    const { data: authSubscription } = supabase.auth.onAuthStateChange(async (event, session) => {
      console.log("Auth event:", event, session?.user?.email);

      if (!mounted) return;

      if (session?.user) {
        setUser(session.user);
        const { data: profile } = await supabase
          .from("profiles")
          .select("role")
          .eq("id", session.user.id)
          .single();
        setRole(profile?.role || "user");
      } else {
        setUser(null);
        setRole(null);
      }
    });

    return () => {
      mounted = false;
      authSubscription?.subscription?.unsubscribe?.();
    };
  }, []);

  // Show nothing while checking auth
  if (!initialized) {
    return null;
  }

  return (
    <Router>
      <Routes>
        {/* Public Routes */}
        <Route
          path="/login"
          element={<Login />}
        />

        {/* Home — redirects based on auth */}
        <Route
          path="/"
          element={<HomeRedirect user={user} role={role} />}
        />

        {/* Protected Routes */}
        <Route
          path="/admin"
          element={
            <ProtectedRoute user={user} role={role} allowedRole="admin">
              <AdminPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/chat"
          element={
            <ProtectedRoute user={user} role={role} allowedRole="user">
              <Chat />
            </ProtectedRoute>
          }
        />

        {/* Catch-all */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Router>
  );
}

export default App;

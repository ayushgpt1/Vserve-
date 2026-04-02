import React, { useState, useEffect } from "react";
import { auth } from "../firebaseConfig";
import {
  signInWithPopup,
  GoogleAuthProvider,
  createUserWithEmailAndPassword,
  signInWithEmailAndPassword,
} from "firebase/auth";
import { useNavigate } from "react-router-dom";
import "./login.css";
import { doc, setDoc, getDoc, getFirestore } from "firebase/firestore";

const db = getFirestore();

const Login = () => {
  const [isSignUp, setIsSignUp] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [address, setAddress] = useState("");
  const [contactNo, setContactNo] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const navigate = useNavigate();

  // Reset form fields when toggling
  const toggleForm = () => {
    setIsSignUp(!isSignUp);
    setEmail("");
    setPassword("");
    setConfirmPassword("");
    setFirstName("");
    setLastName("");
    setAddress("");
    setContactNo("");
    setError(null);
  };

  const signInWithGoogle = async () => {
    try {
      setLoading(true);
      setError(null);
      const provider = new GoogleAuthProvider();
      const result = await signInWithPopup(auth, provider);

      const userRef = doc(db, "chat_saves", result.user.uid);
      const userSnap = await getDoc(userRef);

      if (!userSnap.exists()) {
        await setDoc(userRef, {
          email: result.user.email,
          role: "user",
          createdAt: new Date(),
        });
      }

      const userRole = (await getDoc(userRef)).data().role;
      navigate(userRole === "admin" ? "/admin" : "/chat");
    } catch (error) {
      setError(error.message);
    } finally {
      setLoading(false);
    }
  };

  const validateEmail = (email) => {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
  };

  const handleAuth = async () => {
    try {
      setLoading(true);
      setError(null);

      // Email validation
      if (!email.trim()) {
        setError("Email is required!");
        return;
      }

      if (!validateEmail(email)) {
        setError("Please enter a valid email address!");
        return;
      }

      // Password validation
      if (!password.trim()) {
        setError("Password is required!");
        return;
      }

      if (password.length < 6) {
        setError("Password must be at least 6 characters long!");
        return;
      }

      let userCredential;
      if (isSignUp) {
        if (password !== confirmPassword) {
          setError("Passwords do not match!");
          return;
        }

        // Additional signup validations
        if (!firstName.trim() || !lastName.trim() || !address.trim() || !contactNo.trim()) {
          setError("All fields are required for sign up!");
          return;
        }

        userCredential = await createUserWithEmailAndPassword(auth, email, password);
        await setDoc(doc(db, "chat_saves", userCredential.user.uid), {
          email: userCredential.user.email,
          firstName: firstName,
          lastName: lastName,
          address: address,
          contactNo: contactNo,
          role: "user",
          createdAt: new Date(),
        });
      } else {
        userCredential = await signInWithEmailAndPassword(auth, email, password);
      }

      const userDoc = await getDoc(doc(db, "chat_saves", userCredential.user.uid));
      const userRole = userDoc.exists() ? userDoc.data().role : "user";

      navigate(userRole === "admin" ? "/admin" : "/chat");
    } catch (error) {
      // Handle specific Firebase errors
      if (error.code === 'auth/user-not-found') {
        setError("No account found with this email. Please sign up first.");
      } else if (error.code === 'auth/wrong-password') {
        setError("Incorrect password. Please try again.");
      } else if (error.code === 'auth/email-already-in-use') {
        setError("An account with this email already exists. Please sign in instead.");
      } else if (error.code === 'auth/weak-password') {
        setError("Password is too weak. Please choose a stronger password.");
      } else if (error.code === 'auth/invalid-email') {
        setError("Invalid email format. Please enter a valid email address.");
      } else if (error.code === 'auth/too-many-requests') {
        setError("Too many failed attempts. Please try again later.");
      } else {
        setError(error.message || "An error occurred. Please try again.");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-container">
      {/* LEFT SIDE */}
      <div className="auth-left">
        <div className="auth-form">
          <h2>{isSignUp ? "Create your account" : "Sign in to your account"}</h2>
          <p>
            {isSignUp
              ? "Get started with your free account today."
              : "Welcome back! Please enter your credentials."}
          </p>

          {error && <div className="error-box">{error}</div>}
          {loading && <p>Loading...</p>}

          <button className="google-btn" onClick={signInWithGoogle} disabled={loading}>
            <img src="https://img.icons8.com/color/16/google-logo.png" alt="Google" />
            Sign in with Google
          </button>

          <div className="divider">OR</div>

          {isSignUp && (
            <div className="row">
              <input
                type="text"
                placeholder="First Name"
                value={firstName}
                onChange={(e) => setFirstName(e.target.value)}
                disabled={loading}
              />
              <input
                type="text"
                placeholder="Last Name"
                value={lastName}
                onChange={(e) => setLastName(e.target.value)}
                disabled={loading}
              />
            </div>
          )}

          <label>Email Address</label>
          <div className="input-group">
            <span>📧</span>
            <input
              type="email"
              placeholder="you@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              disabled={loading}
            />
          </div>

          <label>Password</label>
          <div className="input-group">
            <span>🔒</span>
            <input
              type="password"
              placeholder="••••••••"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              disabled={loading}
            />
            <span className="eye">👁</span>
          </div>

          {isSignUp && (
            <>
              <input
                type="password"
                placeholder="Confirm Password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                disabled={loading}
              />
              <input
                type="text"
                placeholder="Address"
                value={address}
                onChange={(e) => setAddress(e.target.value)}
                disabled={loading}
              />
              <input
                type="text"
                placeholder="Contact Number"
                value={contactNo}
                onChange={(e) => setContactNo(e.target.value)}
                disabled={loading}
              />
            </>
          )}

          <button
            className="submit-btn"
            onClick={handleAuth}
            disabled={loading || (isSignUp && (!email || !password || !confirmPassword || !firstName || !address || !contactNo))}
          >
            {isSignUp ? "Create Account" : "Sign In"}
          </button>

          <p className="toggle">
            {isSignUp ? "Already have an account?" : "Don't have an account?"}
            <span onClick={toggleForm}>
              {isSignUp ? " Sign in" : " Sign up"}
            </span>
          </p>
        </div>
      </div>

      {/* RIGHT SIDE */}
      <div className="auth-right">
        <div className="overlay">
          <h2>{isSignUp ? "Join us today!" : "Welcome back!"}</h2>
          <p>
            {isSignUp
              ? "Start delivering exceptional customer service with our platform."
              : "Access your dashboard and manage customer interactions seamlessly."}
          </p>
        </div>
      </div>
    </div>
  );
};

export default Login;
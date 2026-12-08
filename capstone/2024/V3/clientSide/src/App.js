import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Link, Navigate } from 'react-router-dom';
import VideoUploader from './components/videoUploader/VideoUploader';
import VideoList from './components/videoPlayer/VideoList';
import './App.css';
import './components/videoUploader/VideoUploader.css';
import './components/videoPlayer/VideoList.css';

function App() {
  const [loggedIn, setLoggedIn] = useState(false);

  // Check for login status on initial load
  useEffect(() => {
    const storedUser = localStorage.getItem('fakeflix_user');
    if (storedUser) {
      setLoggedIn(true);
    }
  }, []);

  const handleLogin = () => {
    // Simulate successful login
    setLoggedIn(true);
  };

  return (
    <Router>
      <div className="App">
        <nav>
          <ul>
            <li>
              <Link to="/">Home</Link>
            </li>
              <>
                {/* Render these links only if logged in */}
                <li>
                  <Link to="/fakeflix">FakeFlix</Link>
                </li>
                <li>
                  <Link to="/video-list">VideoList</Link>
                </li>
              </>
          </ul>
        </nav>

        <Routes>
          <Route
            path="/"
            element={
                <Navigate to="/fakeflix" />              
            }
          />
          <Route path="/fakeflix" element={<VideoUploader />} />
          <Route path="/video-list" element={<VideoList />} />
        </Routes>
      </div>
    </Router>
  );
}

export default App;

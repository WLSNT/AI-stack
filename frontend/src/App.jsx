import { useState, useEffect } from 'react';
import Sidebar from './components/Sidebar';
import ChatInterface from './components/ChatInterface';
import LiveActivityPanel from './components/LiveActivityPanel';
import SettingsModal from './components/SettingsModal';
import TeamStreamView from './components/TeamStreamView';
import './App.css';

function App() {
  const [currentSessionId, setCurrentSessionId] = useState(null);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);
  const [viewMode, setViewMode] = useState('chat'); // 'chat' or 'stream'
  const [theme, setTheme] = useState(() => localStorage.getItem('theme') || 'dark');
  const [config, setConfig] = useState({
    manager_model: 'GPT-5.1',
    employee_model: 'Claude-Sonnet-4-Search',
    prompter_model: 'GPT-5-mini',
    manager_thinking_budget: 500,
    employee_thinking_budget: 500,
    prompter_thinking_budget: 500,
    max_iterations: 2
  });

  const handleNewChat = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/sessions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: 'New Chat',
          config: config
        })
      });
      const newSession = await response.json();
      setCurrentSessionId(newSession.id);
      setRefreshKey(prev => prev + 1); // Trigger sidebar refresh
    } catch (error) {
      console.error('Failed to create session:', error);
    }
  };

  const handleSaveConfig = (newConfig) => {
    setConfig(newConfig);
  };

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('theme', theme);
  }, [theme]);

  const toggleTheme = () => {
    setTheme(prev => prev === 'dark' ? 'light' : 'dark');
  };

  return (
    <div className="app">
      <Sidebar
        key={refreshKey}
        onSelectSession={setCurrentSessionId}
        currentSessionId={currentSessionId}
        onNewChat={handleNewChat}
        onRefresh={() => setRefreshKey(prev => prev + 1)}
      />

      <div className="main-content">
        <div className="top-bar glass">
          <h1>Teamly</h1>
          <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
            <div className="view-toggle">
              <button
                className={`btn-toggle ${viewMode === 'chat' ? 'active' : ''}`}
                onClick={() => setViewMode('chat')}
              >
                💬 Chat
              </button>
              <button
                className={`btn-toggle ${viewMode === 'stream' ? 'active' : ''}`}
                onClick={() => setViewMode('stream')}
              >
                📡 Stream
              </button>
            </div>
            <button className="btn-secondary" onClick={() => setIsSettingsOpen(true)}>
              ⚙️ Settings
            </button>
            <button className="btn-secondary" onClick={toggleTheme} title="Toggle Theme">
              {theme === 'dark' ? '☀️' : '🌙'}
            </button>
          </div>
        </div>

        {viewMode === 'stream' ? (
          <TeamStreamView sessionId={currentSessionId} />
        ) : (
          <>
            {currentSessionId ? (
              <ChatInterface sessionId={currentSessionId} />
            ) : (
              <div className="welcome-screen">
                <div className="welcome-content">
                  <h2>Welcome to Teamly</h2>
                  <p>Your AI Team, Orchestrated.</p>
                  <button className="btn-primary" onClick={handleNewChat}>
                    Start New Chat
                  </button>
                </div>
              </div>
            )}
          </>
        )}
      </div>

      {currentSessionId && viewMode === 'chat' && <LiveActivityPanel sessionId={currentSessionId} />}

      <SettingsModal
        isOpen={isSettingsOpen}
        onClose={() => setIsSettingsOpen(false)}
        config={config}
        onSave={handleSaveConfig}
      />
    </div>
  );
}

export default App;

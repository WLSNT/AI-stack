import { useState, useEffect, useRef } from 'react';
import './Sidebar.css';

export default function Sidebar({ onSelectSession, currentSessionId, onNewChat, onRefresh }) {
    const [sessions, setSessions] = useState([]);
    const [loading, setLoading] = useState(true);
    const [menuOpenId, setMenuOpenId] = useState(null);
    const [editingId, setEditingId] = useState(null);
    const [editName, setEditName] = useState('');

    const menuRef = useRef(null);

    useEffect(() => {
        fetchSessions();

        // Close menu when clicking outside
        const handleClickOutside = (event) => {
            if (menuRef.current && !menuRef.current.contains(event.target)) {
                setMenuOpenId(null);
            }
        };
        document.addEventListener('mousedown', handleClickOutside);
        return () => document.removeEventListener('mousedown', handleClickOutside);
    }, [onRefresh]); // Re-fetch when onRefresh triggers (e.g. from parent)

    const fetchSessions = async () => {
        try {
            const response = await fetch('http://localhost:8000/api/sessions');
            const data = await response.json();
            setSessions(data);
        } catch (error) {
            console.error('Failed to fetch sessions:', error);
        } finally {
            setLoading(false);
        }
    };

    const handlePin = async (e, session) => {
        e.stopPropagation();
        setMenuOpenId(null);
        try {
            await fetch(`http://localhost:8000/api/sessions/${session.id}`, {
                method: 'PATCH',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ is_pinned: !session.is_pinned })
            });
            fetchSessions();
        } catch (err) {
            console.error('Pin failed:', err);
        }
    };

    const handleDelete = async (e, session) => {
        e.stopPropagation();
        setMenuOpenId(null);
        if (!confirm('Are you sure you want to delete this chat?')) return;

        try {
            await fetch(`http://localhost:8000/api/sessions/${session.id}`, {
                method: 'DELETE'
            });
            if (currentSessionId === session.id) {
                onSelectSession(null);
            }
            fetchSessions();
        } catch (err) {
            console.error('Delete failed:', err);
        }
    };

    const handleRenameStart = (e, session) => {
        e.stopPropagation();
        setMenuOpenId(null);
        setEditingId(session.id);
        setEditName(session.name);
    };

    const handleRenameSave = async (e) => {
        if (e.key === 'Enter') {
            try {
                await fetch(`http://localhost:8000/api/sessions/${editingId}`, {
                    method: 'PATCH',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ name: editName })
                });
                setEditingId(null);
                fetchSessions();
            } catch (err) {
                console.error('Rename failed:', err);
            }
        } else if (e.key === 'Escape') {
            setEditingId(null);
        }
    };

    const toggleMenu = (e, id) => {
        e.stopPropagation();
        setMenuOpenId(menuOpenId === id ? null : id);
    };

    return (
        <div className="sidebar glass">
            <div className="sidebar-header">
                <h2>Teamly</h2>
                <button className="btn-primary" onClick={onNewChat}>
                    + New Chat
                </button>
            </div>

            <div className="session-list">
                {loading ? (
                    <div className="loading pulse">Loading...</div>
                ) : (
                    sessions.map((session) => (
                        <div
                            key={session.id}
                            className={`session-item ${currentSessionId === session.id ? 'active' : ''} ${menuOpenId === session.id ? 'menu-open' : ''}`}
                            onClick={() => onSelectSession(session.id)}
                        >
                            {editingId === session.id ? (
                                <input
                                    className="inline-rename-input"
                                    value={editName}
                                    onChange={(e) => setEditName(e.target.value)}
                                    onKeyDown={handleRenameSave}
                                    onBlur={() => setEditingId(null)}
                                    autoFocus
                                    onClick={(e) => e.stopPropagation()}
                                />
                            ) : (
                                <>
                                    <div className="session-info">
                                        <div className="session-name">
                                            {session.is_pinned && <span className="pinned-icon">📌</span>}
                                            {session.name}
                                        </div>
                                        <div className="session-date">
                                            {new Date(session.created_at).toLocaleDateString()}
                                        </div>
                                    </div>

                                    <button
                                        className={`more-btn ${menuOpenId === session.id ? 'active' : ''}`}
                                        onClick={(e) => toggleMenu(e, session.id)}
                                    >
                                        ⋮
                                    </button>

                                    {menuOpenId === session.id && (
                                        <div className="dropdown-menu" ref={menuRef}>
                                            <div className="dropdown-item" onClick={(e) => handlePin(e, session)}>
                                                {session.is_pinned ? 'Unpin' : 'Pin'}
                                            </div>
                                            <div className="dropdown-item" onClick={(e) => handleRenameStart(e, session)}>
                                                Rename
                                            </div>
                                            <div className="dropdown-item delete" onClick={(e) => handleDelete(e, session)}>
                                                Delete
                                            </div>
                                        </div>
                                    )}
                                </>
                            )}
                        </div>
                    ))
                )}
            </div>
        </div>
    );
}

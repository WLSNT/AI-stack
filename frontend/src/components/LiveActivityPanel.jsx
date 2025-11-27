import { useState, useEffect } from 'react';
import './LiveActivityPanel.css';

export default function LiveActivityPanel({ sessionId }) {
    const [logs, setLogs] = useState([]);
    const [ws, setWs] = useState(null);
    const [expandedLogs, setExpandedLogs] = useState(new Set());

    useEffect(() => {
        if (!sessionId) return;

        // Fetch existing logs
        fetchLogs();

        // Connect WebSocket for live updates
        const websocket = new WebSocket(`ws://localhost:8000/ws/chat/${sessionId}`);

        websocket.onmessage = (event) => {
            const data = JSON.parse(event.data);
            if (data.type === 'log') {
                setLogs(prev => [...prev, data.data]);
            }
        };

        setWs(websocket);

        return () => {
            websocket.close();
        };
    }, [sessionId]);

    const fetchLogs = async () => {
        try {
            const response = await fetch(`http://localhost:8000/api/sessions/${sessionId}`);
            const data = await response.json();
            setLogs(data.logs || []);
        } catch (error) {
            console.error('Failed to fetch logs:', error);
        }
    };

    const getAgentColor = (agent) => {
        const colors = {
            'Manager': '#6366f1',
            'E1': '#10b981',
            'E2': '#f59e0b',
            'E3': '#ec4899',
            'System': '#8b5cf6',
            'User': '#3b82f6'
        };
        return colors[agent] || '#9ca3af';
    };

    const toggleExpand = (logId) => {
        setExpandedLogs(prev => {
            const newSet = new Set(prev);
            if (newSet.has(logId)) {
                newSet.delete(logId);
            } else {
                newSet.add(logId);
            }
            return newSet;
        });
    };

    return (
        <div className="live-activity-panel glass">
            <div className="panel-header">
                <h3>Team Activity</h3>
                <div className="live-indicator pulse">
                    <span className="dot"></span>
                    Live
                </div>
            </div>

            <div className="logs-container">
                {logs.length === 0 ? (
                    <div className="empty-state">
                        <div className="empty-icon">📡</div>
                        <p>Team activity will appear here</p>
                    </div>
                ) : (
                    logs.map((log, idx) => {
                        const isExpanded = expandedLogs.has(log.id || idx);
                        const isLong = log.content.length > 300;
                        const displayContent = isExpanded || !isLong
                            ? log.content
                            : log.content.substring(0, 300) + '...';

                        return (
                            <div key={log.id || idx} className="log-entry fade-in">
                                <div className="log-timestamp">
                                    {new Date(log.timestamp).toLocaleTimeString()}
                                </div>
                                <div className="log-flow">
                                    <span
                                        className="agent-badge"
                                        style={{ background: getAgentColor(log.source) }}
                                    >
                                        {log.source}
                                    </span>
                                    <span className="arrow">→</span>
                                    <span
                                        className="agent-badge"
                                        style={{ background: getAgentColor(log.target) }}
                                    >
                                        {log.target}
                                    </span>
                                </div>
                                <div className="log-content">
                                    <pre className="log-text">{displayContent}</pre>
                                    {isLong && (
                                        <button
                                            className="expand-btn"
                                            onClick={() => toggleExpand(log.id || idx)}
                                        >
                                            {isExpanded ? '▲ Show less' : '▼ Show more'}
                                        </button>
                                    )}
                                </div>
                            </div>
                        );
                    })
                )}
            </div>
        </div>
    );
}

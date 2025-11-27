import { useState, useEffect, useRef } from 'react';
import './TeamStreamView.css';

export default function TeamStreamView({ sessionId }) {
    const [logs, setLogs] = useState([]);
    const [isConnected, setIsConnected] = useState(false);
    const wsRef = useRef(null);
    const logsEndRef = useRef(null);

    useEffect(() => {
        if (!sessionId) return;

        // Fetch existing logs
        fetch(`http://localhost:8000/api/sessions/${sessionId}`)
            .then(res => res.json())
            .then(data => {
                setLogs(data.logs || []);
            })
            .catch(err => console.error('Failed to fetch logs:', err));

        // Connect to WebSocket for live updates
        const ws = new WebSocket(`ws://localhost:8000/ws/chat/${sessionId}`);
        wsRef.current = ws;

        ws.onopen = () => {
            setIsConnected(true);
            console.log('Stream connected');
        };

        ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            console.log('[TeamStreamView] Received:', data);
            if (data.type === 'log') {
                console.log('[TeamStreamView] Adding log:', data.data);
                setLogs(prev => [...prev, data.data]);
            }
        };

        ws.onclose = () => {
            setIsConnected(false);
            console.log('Stream disconnected');
        };

        ws.onerror = (error) => {
            console.error('WebSocket error:', error);
        };

        return () => {
            ws.close();
        };
    }, [sessionId]);

    useEffect(() => {
        // Auto-scroll to bottom
        logsEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [logs]);

    const getSourceColor = (source) => {
        const colors = {
            'Manager': '#6366f1',
            'E1': '#10b981',
            'E2': '#f59e0b',
            'E3': '#ec4899',
            'System': '#8b5cf6',
            'User': '#3b82f6',
            'PromptCreator': '#14b8a6'
        };
        return colors[source] || '#6b7280';
    };

    const getTargetColor = (target) => {
        const colors = {
            'Manager': '#6366f1',
            'E1': '#10b981',
            'E2': '#f59e0b',
            'E3': '#ec4899',
            'System': '#8b5cf6',
            'User': '#3b82f6',
            'Team': '#a855f7'
        };
        return colors[target] || '#6b7280';
    };

    if (!sessionId) {
        return (
            <div className="stream-view">
                <div className="stream-empty">
                    <h2>No Active Session</h2>
                    <p>Select a chat session to view the team activity stream</p>
                </div>
            </div>
        );
    }

    return (
        <div className="stream-view">
            <div className="stream-header">
                <h2>Team Activity Stream</h2>
                <div className="stream-status">
                    <span className={`status-indicator ${isConnected ? 'connected' : 'disconnected'}`}></span>
                    <span>{isConnected ? 'Live' : 'Disconnected'}</span>
                </div>
            </div>

            <div className="stream-logs">
                {logs.length === 0 ? (
                    <div className="stream-empty">
                        <p>Waiting for team activity...</p>
                    </div>
                ) : (
                    logs.map((log, index) => (
                        <div key={index} className="stream-log-item">
                            <div className="log-header">
                                <span
                                    className="log-source"
                                    style={{ color: getSourceColor(log.source) }}
                                >
                                    {log.source}
                                </span>
                                <span className="log-arrow">→</span>
                                <span
                                    className="log-target"
                                    style={{ color: getTargetColor(log.target) }}
                                >
                                    {log.target}
                                </span>
                                <span className="log-timestamp">
                                    {new Date(log.timestamp).toLocaleTimeString()}
                                </span>
                            </div>
                            <div className="log-content">
                                {log.content}
                            </div>
                        </div>
                    ))
                )}
                <div ref={logsEndRef} />
            </div>
        </div>
    );
}

import { useState, useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeSlug from 'rehype-slug';
import TableOfContents from './TableOfContents';
import './ChatInterface.css';

export default function ChatInterface({ sessionId }) {
    const [messages, setMessages] = useState([]);
    const [teamActivity, setTeamActivity] = useState([]); // Ghost bubbles
    const [input, setInput] = useState('');
    const [isLoading, setIsLoading] = useState(false);
    const [ws, setWs] = useState(null);
    const messagesEndRef = useRef(null);

    // Get the latest assistant message for TOC
    const latestAssistantMessage = messages
        .slice()
        .reverse()
        .find(m => m.role === 'assistant' || m.role === 'Teamly AI');

    useEffect(() => {
        if (!sessionId) return;

        // Fetch existing messages
        fetchMessages();

        // Connect WebSocket
        const websocket = new WebSocket(`ws://localhost:8000/ws/chat/${sessionId}`);

        websocket.onmessage = (event) => {
            const data = JSON.parse(event.data);
            console.log('[WebSocket] Received:', data);
            if (data.type === 'message') {
                console.log('[WebSocket] Adding message to chat:', data.data);
                setMessages(prev => [...prev, data.data]);
                setTeamActivity([]); // Clear ghost bubbles when final message arrives
                setIsLoading(false);
            } else if (data.type === 'log') {
                console.log('[WebSocket] Adding log to activity:', data.data);
                // Show team activity as ghost bubbles
                setTeamActivity(prev => [...prev, data.data]);
            }
        };

        websocket.onerror = (error) => {
            console.error('WebSocket error:', error);
            setIsLoading(false);
        };

        setWs(websocket);

        return () => {
            websocket.close();
        };
    }, [sessionId]);

    useEffect(() => {
        scrollToBottom();
    }, [messages, teamActivity]);

    const fetchMessages = async () => {
        try {
            const response = await fetch(`http://localhost:8000/api/sessions/${sessionId}`);
            const data = await response.json();
            setMessages(data.messages || []);
        } catch (error) {
            console.error('Failed to fetch messages:', error);
        }
    };

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

    const handleSend = () => {
        if (!input.trim() || !ws || isLoading) return;

        const userMessage = { role: 'user', content: input };
        setMessages(prev => [...prev, userMessage]);
        setInput('');
        setIsLoading(true);
        setTeamActivity([]); // Clear previous activity

        ws.send(JSON.stringify({ message: input }));
    };

    const handleKeyPress = (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSend();
        }
    };

    const handleStop = async () => {
        if (!sessionId || !isLoading) return;

        console.log('[ChatInterface] Stopping generation...');
        try {
            await fetch(`http://localhost:8000/api/sessions/${sessionId}/stop`, {
                method: 'POST'
            });
            // We don't close the WS here, we let the backend confirm or just reset UI
            setIsLoading(false);
            setTeamActivity([]);
        } catch (error) {
            console.error('Failed to stop generation:', error);
        }
    };

    const handleSummarize = async () => {
        if (messages.length === 0 || isLoading) return;
        setIsLoading(true);
        try {
            const context = messages.map(m => `${m.role}: ${m.content}`).join('\n');
            const response = await fetch('http://localhost:8000/api/summarize', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: context })
            });
            const data = await response.json();
            // Add summary as an assistant message
            setMessages(prev => [...prev, { role: 'assistant', content: `**Summary:**\n${data.message}` }]);
        } catch (error) {
            console.error('Summarize failed:', error);
        } finally {
            setIsLoading(false);
        }
    };

    const handleClearContext = async () => {
        if (!confirm('Are you sure you want to clear the chat context? This cannot be undone.')) return;
        try {
            await fetch(`http://localhost:8000/api/sessions/${sessionId}/messages`, {
                method: 'DELETE'
            });
            setMessages([]);
            setTeamActivity([]);
        } catch (error) {
            console.error('Clear context failed:', error);
        }
    };

    return (
        <div className="chat-layout">
            <div className="chat-interface">
                <div className="chat-header">
                    <div className="chat-title">Current Chat</div>
                    <div className="header-actions">
                        <button className="action-btn" onClick={handleStop} disabled={!isLoading} style={{ backgroundColor: isLoading ? '#ef4444' : '#6b7280' }}>
                            {isLoading ? '⏹ Stop Generation' : '⏹ Stop'}
                        </button>
                        <button className="action-btn" onClick={handleSummarize} disabled={isLoading || messages.length === 0}>
                            Summarize Content
                        </button>
                        <button className="action-btn" onClick={handleClearContext} disabled={isLoading || messages.length === 0}>
                            Clear Context
                        </button>
                    </div>
                </div>

                <div className="messages-container">
                    {messages.map((msg, idx) => (
                        <div key={idx} className={`message ${msg.role}`}>
                            <div className="message-avatar">
                                {msg.role === 'user' ? '👤' : '🤖'}
                            </div>
                            <div className="message-content">
                                <div className="message-role">
                                    {msg.role === 'user' ? 'You' : 'Teamly AI'}
                                </div>
                                <div className="message-text markdown-body">
                                    <ReactMarkdown
                                        remarkPlugins={[remarkGfm]}
                                        rehypePlugins={[rehypeSlug]}
                                    >
                                        {msg.content}
                                    </ReactMarkdown>
                                </div>
                            </div>
                        </div>
                    ))}

                    {/* Ghost bubbles showing team activity */}
                    {teamActivity.length > 0 && (
                        <div className="ghost-bubbles-container">
                            {teamActivity.slice(-3).map((activity, idx) => (
                                <div key={`ghost-${idx}`} className="ghost-bubble">
                                    <div className="ghost-header">
                                        <span className="ghost-source">{activity.source}</span>
                                        <span className="ghost-arrow">→</span>
                                        <span className="ghost-target">{activity.target}</span>
                                    </div>
                                    <div className="ghost-preview">
                                        {activity.content.length > 60
                                            ? activity.content.substring(0, 60) + '...'
                                            : activity.content}
                                    </div>
                                </div>
                            ))}
                        </div>
                    )}

                    {isLoading && (
                        <div className="message assistant">
                            <div className="message-avatar">🤖</div>
                            <div className="message-content">
                                <div className="typing-indicator">
                                    <span></span>
                                    <span></span>
                                    <span></span>
                                </div>
                            </div>
                        </div>
                    )}
                    <div ref={messagesEndRef} />
                </div>

                <div className="input-container">
                    <div className="input-wrapper">
                        <textarea
                            className="chat-input"
                            value={input}
                            onChange={(e) => setInput(e.target.value)}
                            onKeyPress={handleKeyPress}
                            placeholder="Ask your Teamly AI..."
                            rows="1"
                            disabled={isLoading}
                        />
                        <button
                            className="send-btn-icon"
                            onClick={handleSend}
                            disabled={isLoading || !input.trim()}
                        >
                            ➤
                        </button>
                    </div>
                </div>
            </div>

            {/* Table of Contents Sidebar */}
            {latestAssistantMessage && (
                <TableOfContents content={latestAssistantMessage.content} />
            )}
        </div>
    );
}

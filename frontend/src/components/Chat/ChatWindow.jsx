import { useState, useRef, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import MessageBubble from './MessageBubble';
import ChatInput from './ChatInput';
import { chat } from '../../api/client';
import { Brain, Settings2, Sparkles } from 'lucide-react';
import './Chat.css';

export default function ChatWindow() {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [mode, setMode] = useState('rag'); // 'rag', 'tfidf', 'hybrid'
  const [useAgent, setUseAgent] = useState(false);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    if (sessionId) {
      loadSession(sessionId);
    } else {
      setMessages([{
        role: 'assistant',
        content: "Hello! I'm your Enterprise Knowledge Assistant. How can I help you today?",
        id: 'welcome'
      }]);
    }
  }, [sessionId]);

  const loadSession = async (id) => {
    try {
      const res = await chat.getSession(id);
      setMessages(res.data.messages || []);
      setMode(res.data.retrieval_mode || 'rag');
      setUseAgent(res.data.is_agent_enabled || false);
    } catch (err) {
      console.error("Failed to load session", err);
    }
  };

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, loading]);

  const handleSendMessage = async (text) => {
    if (!text.trim()) return;

    let currentSessionId = sessionId;
    
    // Optimistic UI update
    const newUserMsg = { role: 'user', content: text, id: Date.now() };
    setMessages(prev => [...prev, newUserMsg]);
    setLoading(true);

    try {
      if (!currentSessionId) {
        // Create new session
        const res = await chat.createSession({ 
          title: text.substring(0, 30) + '...',
          retrieval_mode: mode,
          is_agent_enabled: useAgent
        });
        currentSessionId = res.data.id;
        navigate(`/chat/${currentSessionId}`, { replace: true });
      }

      // Send message
      const res = await chat.sendMessage(currentSessionId, { content: text });
      
      setMessages(prev => [...prev, res.data]);
    } catch (err) {
      console.error("Failed to send message", err);
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: "Sorry, I encountered an error while processing your request.",
        id: Date.now(),
        isError: true
      }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="chat-container">
      <div className="chat-header glass">
        <div className="flex items-center gap-2">
          <Brain className="text-primary" />
          <span className="font-bold">Knowledge Assistant</span>
        </div>
        
        <div className="chat-controls">
          <div className="select-wrapper">
            <Settings2 size={16} />
            <select value={mode} onChange={(e) => setMode(e.target.value)} className="mode-select">
              <option value="rag">RAG (Chroma + Embeddings)</option>
              <option value="tfidf">Baseline (TF-IDF)</option>
              <option value="hybrid">Hybrid Retrieval</option>
            </select>
          </div>
          
          <label className="agent-toggle">
            <input 
              type="checkbox" 
              checked={useAgent} 
              onChange={(e) => setUseAgent(e.target.checked)} 
            />
            <span className={`toggle-slider ${useAgent ? 'active' : ''}`}>
              <Sparkles size={14} className={useAgent ? 'text-white' : 'text-muted'} />
              Agent Mode
            </span>
          </label>
        </div>
      </div>
      
      <div className="messages-area">
        {messages.map((msg, index) => (
          <MessageBubble key={msg.id || index} message={msg} />
        ))}
        
        {loading && (
          <div className="message-wrapper assistant">
            <div className="message-bubble loading-bubble">
              <div className="typing-indicator">
                <span></span><span></span><span></span>
              </div>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>
      
      <div className="input-area">
        <ChatInput onSend={handleSendMessage} disabled={loading} />
        <div className="input-footer text-muted">
          AI can make mistakes. Consider verifying important information with source documents.
        </div>
      </div>
    </div>
  );
}

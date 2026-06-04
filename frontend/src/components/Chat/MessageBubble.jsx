import ReactMarkdown from 'react-markdown';
import { CheckCircle2, Clock, FileText, ChevronDown, ChevronRight, User, Brain } from 'lucide-react';
import { useState } from 'react';

export default function MessageBubble({ message }) {
  const isUser = message.role === 'user';
  const isError = message.isError;
  const hasSources = message.sources && message.sources.length > 0;
  
  return (
    <div className={`message-wrapper ${isUser ? 'user' : 'assistant'} animate-slide-up`}>
      <div className="message-avatar">
        {isUser ? <User size={18} /> : <Brain size={18} />}
      </div>
      
      <div className="message-content">
        <div className={`message-bubble ${isUser ? 'user-bubble' : 'assistant-bubble'} ${isError ? 'error-bubble' : ''}`}>
          <ReactMarkdown>{message.content}</ReactMarkdown>
        </div>
        
        {!isUser && !isError && (
          <div className="message-meta">
            {message.confidence_score && (
              <span className={`confidence-badge ${message.confidence_score > 0.8 ? 'high' : 'medium'}`}>
                <CheckCircle2 size={12} /> {(message.confidence_score * 100).toFixed(0)}% Confidence
              </span>
            )}
            
            {message.generation_time_ms && (
              <span className="timing-badge">
                <Clock size={12} /> {message.generation_time_ms}ms
              </span>
            )}
          </div>
        )}

        {hasSources && (
          <div className="sources-container">
            <div className="sources-title">Sources</div>
            <div className="sources-grid">
              {message.sources.map((source, idx) => (
                <SourceCard key={idx} source={source} />
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

function SourceCard({ source }) {
  const [expanded, setExpanded] = useState(false);
  
  return (
    <div className="source-card glass-subtle">
      <div className="source-header" onClick={() => setExpanded(!expanded)}>
        <FileText size={14} className="text-primary" />
        <span className="source-title">{source.document_title || 'Unknown Document'}</span>
        <span className="source-page">Page {source.page_number || source.metadata?.page || '?'}</span>
        {expanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
      </div>
      
      {expanded && (
        <div className="source-body">
          {source.content_preview || source.content}
        </div>
      )}
    </div>
  );
}

import { FileText, MessageSquare, Clock } from 'lucide-react';
import { useState, useEffect } from 'react';
import api from '../api/client';
import { Link } from 'react-router-dom';

export default function DashboardPage() {
  const [stats, setStats] = useState({ documents: 0, chunks: 0, sessions: 0, avg_time: 0 });
  const [recentSessions, setRecentSessions] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // In a real app we'd have a specific /dashboard endpoint
    // For now we'll fetch from various endpoints
    const fetchDashboard = async () => {
      try {
        const [docsRes, sessionsRes] = await Promise.all([
          api.get('/documents/'),
          api.get('/chat/sessions/')
        ]);
        
        setStats({
          documents: docsRes.data.length,
          chunks: docsRes.data.reduce((acc, doc) => acc + (doc.current_version?.chunk_count || 0), 0),
          sessions: sessionsRes.data.length,
          avg_time: 1245 // mock ms
        });
        
        setRecentSessions(sessionsRes.data.slice(0, 5));
      } catch (err) {
        console.error("Failed to load dashboard", err);
      } finally {
        setLoading(false);
      }
    };
    fetchDashboard();
  }, []);

  if (loading) return <div className="p-8">Loading dashboard...</div>;

  return (
    <div className="p-8" style={{ padding: '2rem' }}>
      <h1 className="mb-6">Dashboard</h1>
      
      <div className="grid" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '1.5rem', marginBottom: '2rem' }}>
        <div className="card glass-subtle p-6" style={{ padding: '1.5rem' }}>
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-muted m-0">Total Documents</h3>
            <div className="p-2 rounded" style={{ background: 'var(--primary-glow)', color: 'var(--primary)' }}>
              <FileText size={20} />
            </div>
          </div>
          <div className="text-3xl font-bold">{stats.documents}</div>
        </div>
        
        <div className="card glass-subtle p-6" style={{ padding: '1.5rem' }}>
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-muted m-0">Knowledge Chunks</h3>
            <div className="p-2 rounded" style={{ background: 'var(--accent-glow)', color: 'var(--accent)' }}>
              <DatabaseIcon size={20} />
            </div>
          </div>
          <div className="text-3xl font-bold">{stats.chunks}</div>
        </div>
        
        <div className="card glass-subtle p-6" style={{ padding: '1.5rem' }}>
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-muted m-0">Chat Sessions</h3>
            <div className="p-2 rounded" style={{ background: 'rgba(0, 184, 148, 0.2)', color: 'var(--success)' }}>
              <MessageSquare size={20} />
            </div>
          </div>
          <div className="text-3xl font-bold">{stats.sessions}</div>
        </div>
        
        <div className="card glass-subtle p-6" style={{ padding: '1.5rem' }}>
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-muted m-0">Avg Response Time</h3>
            <div className="p-2 rounded" style={{ background: 'rgba(253, 203, 110, 0.2)', color: 'var(--warning)' }}>
              <Clock size={20} />
            </div>
          </div>
          <div className="text-3xl font-bold">{stats.avg_time}ms</div>
        </div>
      </div>
      
      <div className="grid" style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '1.5rem' }}>
        <div className="card glass">
          <div className="card-header">Recent Chat Sessions</div>
          <div className="card-body" style={{ padding: 0 }}>
            {recentSessions.length === 0 ? (
              <div style={{ padding: '2rem', textAlign: 'center', color: 'var(--text-muted)' }}>
                No chat sessions yet.
              </div>
            ) : (
              <ul style={{ listStyle: 'none', margin: 0, padding: 0 }}>
                {recentSessions.map(session => (
                  <li key={session.id} style={{ borderBottom: '1px solid var(--border-color)' }}>
                    <Link to={`/chat/${session.id}`} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '1rem 1.5rem', transition: 'background 0.2s' }} className="hover-bg">
                      <div className="flex items-center gap-3">
                        <MessageSquare size={18} className="text-primary" />
                        <span>{session.title || 'New Chat'}</span>
                      </div>
                      <span className="text-muted text-sm">{new Date(session.updated_at || session.created_at).toLocaleDateString()}</span>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
        
        <div className="card glass">
          <div className="card-header">Quick Actions</div>
          <div className="card-body flex flex-col gap-3">
            <Link to="/chat" className="btn btn-primary w-full">Start New Chat</Link>
            <Link to="/documents" className="btn btn-secondary w-full">Upload Document</Link>
            <Link to="/evaluation" className="btn btn-secondary w-full">Run Evaluation</Link>
          </div>
        </div>
      </div>
    </div>
  );
}

function DatabaseIcon({ size }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <ellipse cx="12" cy="5" rx="9" ry="3"></ellipse>
      <path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"></path>
      <path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"></path>
    </svg>
  );
}

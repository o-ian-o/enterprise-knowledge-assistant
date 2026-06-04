import { useState, useEffect } from 'react';
import { Upload, File, FileText, Trash2, RefreshCw } from 'lucide-react';
import { documents } from '../api/client';
import './Documents.css';

export default function DocumentsPage() {
  const [docs, setDocs] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDocs();
  }, []);

  const fetchDocs = async () => {
    try {
      const res = await documents.getAll();
      setDocs(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="p-8" style={{ padding: '2rem' }}>
      <div className="flex justify-between items-center mb-6" style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '1.5rem' }}>
        <h1>Document Knowledge Base</h1>
        <button className="btn btn-primary" onClick={() => alert('Upload modal would open here')}>
          <Upload size={18} /> Upload Document
        </button>
      </div>

      {loading ? (
        <div>Loading documents...</div>
      ) : docs.length === 0 ? (
        <div className="empty-state glass">
          <FileText size={48} className="text-muted mb-4" />
          <h3>No documents yet</h3>
          <p className="text-muted">Upload your first document to start building the knowledge base.</p>
        </div>
      ) : (
        <div className="docs-grid">
          {docs.map(doc => (
            <div key={doc.id} className="card doc-card">
              <div className="doc-icon">
                <File size={32} className="text-primary" />
              </div>
              <div className="doc-info">
                <h4>{doc.title}</h4>
                <div className="doc-meta">
                  <span className={`status-badge ${doc.status}`}>{doc.status}</span>
                  <span>{doc.current_version?.chunk_count || 0} chunks</span>
                </div>
              </div>
              <div className="doc-actions">
                <button className="btn btn-ghost text-muted"><RefreshCw size={16} /></button>
                <button className="btn btn-ghost text-error"><Trash2 size={16} /></button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

import { useAuth } from '../contexts/AuthContext';
import { User, Shield, Bell } from 'lucide-react';

export default function SettingsPage() {
  const { user } = useAuth();
  
  return (
    <div className="p-8 max-w-4xl" style={{ padding: '2rem', maxWidth: '800px' }}>
      <h1 className="mb-6">Settings</h1>
      
      <div className="card glass mb-6">
        <div className="card-header flex items-center gap-2">
          <User size={20} /> Profile Settings
        </div>
        <div className="card-body">
          <div className="form-group mb-4">
            <label className="text-muted text-sm block mb-1">Email</label>
            <input type="email" className="input" value={user?.email || ''} readOnly />
          </div>
          <div className="form-group mb-4">
            <label className="text-muted text-sm block mb-1">Username</label>
            <input type="text" className="input" defaultValue={user?.username || ''} />
          </div>
          <button className="btn btn-primary">Save Changes</button>
        </div>
      </div>
      
      <div className="card glass mb-6">
        <div className="card-header flex items-center gap-2">
          <Shield size={20} /> AI Configuration
        </div>
        <div className="card-body flex flex-col gap-4">
          <div className="flex justify-between items-center border-b border-color pb-4" style={{ borderBottom: '1px solid var(--border-color)' }}>
            <div>
              <h4>Default Retrieval Mode</h4>
              <p className="text-muted text-sm">Set the default method for querying documents.</p>
            </div>
            <select className="input" style={{ width: 'auto' }}>
              <option value="rag">RAG (Vector Search)</option>
              <option value="tfidf">TF-IDF (Baseline)</option>
              <option value="hybrid">Hybrid</option>
            </select>
          </div>
          <div className="flex justify-between items-center">
            <div>
              <h4>Agent Tool Calling</h4>
              <p className="text-muted text-sm">Allow AI to take actions (send emails, create tickets).</p>
            </div>
            <label className="switch">
              <input type="checkbox" defaultChecked />
              <span className="slider round"></span>
            </label>
          </div>
        </div>
      </div>
    </div>
  );
}

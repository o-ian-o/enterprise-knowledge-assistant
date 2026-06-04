import { NavLink } from 'react-router-dom';
import { MessageSquare, FileText, BarChart2, Settings, Brain, ChevronLeft, ChevronRight, LayoutDashboard } from 'lucide-react';
import { useAuth } from '../../contexts/AuthContext';

export default function Sidebar({ isOpen, toggle }) {
  const { user } = useAuth();
  
  const navItems = [
    { to: "/dashboard", icon: LayoutDashboard, label: "Dashboard" },
    { to: "/chat", icon: MessageSquare, label: "Chat" },
    { to: "/documents", icon: FileText, label: "Documents" },
    { to: "/evaluation", icon: BarChart2, label: "Evaluation" },
    { to: "/settings", icon: Settings, label: "Settings" }
  ];

  return (
    <aside className={`sidebar glass ${isOpen ? 'open' : 'closed'}`}>
      <div className="sidebar-header">
        {isOpen ? (
          <div className="flex items-center gap-2 logo-container animate-fade-in">
            <Brain size={24} className="text-gradient" />
            <span className="logo-text font-bold">Enterprise AI</span>
          </div>
        ) : (
          <Brain size={24} className="text-gradient mx-auto" />
        )}
        <button onClick={toggle} className="toggle-btn" type="button">
          {isOpen ? <ChevronLeft size={16} /> : <ChevronRight size={16} />}
        </button>
      </div>
      
      <nav className="sidebar-nav">
        {navItems.map((item) => (
          <NavLink 
            key={item.to} 
            to={item.to} 
            className={({isActive}) => `nav-link ${isActive ? 'active' : ''}`}
            title={!isOpen ? item.label : undefined}
          >
            <item.icon size={20} className="nav-icon" />
            {isOpen && <span className="nav-label">{item.label}</span>}
          </NavLink>
        ))}
      </nav>
      
      <div className="sidebar-footer">
        <div className="user-profile">
          <div className="avatar">{user?.username?.charAt(0).toUpperCase() || 'U'}</div>
          {isOpen && (
            <div className="user-info">
              <div className="username">{user?.username}</div>
              <div className="role text-muted">{user?.role || 'User'}</div>
            </div>
          )}
        </div>
      </div>
    </aside>
  );
}

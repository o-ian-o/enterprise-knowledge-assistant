import { Menu, LogOut, User } from 'lucide-react';
import { useAuth } from '../../contexts/AuthContext';
import { useLocation } from 'react-router-dom';

export default function Header({ toggleSidebar }) {
  const { logout } = useAuth();
  const location = useLocation();
  
  // Format title from path
  const path = location.pathname.split('/')[1] || 'Home';
  const title = path.charAt(0).toUpperCase() + path.slice(1);

  return (
    <header className="header glass">
      <div className="header-left">
        <button onClick={toggleSidebar} className="menu-btn d-mobile" type="button">
          <Menu size={20} />
        </button>
        <h2 className="page-title">{title}</h2>
      </div>
      
      <div className="header-right">
        <div className="header-actions">
          <button onClick={logout} className="btn btn-ghost btn-sm" title="Logout" type="button">
            <LogOut size={18} />
          </button>
        </div>
      </div>
    </header>
  );
}

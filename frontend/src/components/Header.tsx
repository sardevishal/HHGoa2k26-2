// VaaniRAG — Header Component
import { Zap } from 'lucide-react';
import { Link, useLocation } from 'react-router-dom';

export function Header() {
  const location = useLocation();

  return (
    <header className="fixed top-0 left-0 right-0 z-50">
      <div
        style={{
          background: 'rgba(8, 12, 20, 0.85)',
          backdropFilter: 'blur(20px)',
          borderBottom: '1px solid rgba(148, 163, 184, 0.08)',
        }}
        className="px-6 py-4"
      >
        <div className="max-w-6xl mx-auto flex items-center justify-between">
          {/* Logo */}
          <Link to="/" className="flex items-center gap-2 group">
            <div
              style={{ background: 'var(--gradient-brand)' }}
              className="w-8 h-8 rounded-lg flex items-center justify-center"
            >
              <Zap size={16} className="text-white" />
            </div>
            <span
              style={{ fontFamily: "'Space Grotesk', sans-serif" }}
              className="text-lg font-bold gradient-text"
            >
              VaaniRAG
            </span>
          </Link>

          {/* Nav */}
          <nav className="flex items-center gap-1">
            <NavLink to="/" active={location.pathname === '/'}>
              Ask
            </NavLink>
            <NavLink to="/performance" active={location.pathname === '/performance'}>
              Performance
            </NavLink>
          </nav>
        </div>
      </div>
    </header>
  );
}

function NavLink({
  to,
  active,
  children,
}: {
  to: string;
  active: boolean;
  children: React.ReactNode;
}) {
  return (
    <Link
      to={to}
      style={{
        color: active ? 'var(--text-primary)' : 'var(--text-secondary)',
        background: active ? 'rgba(99, 102, 241, 0.15)' : 'transparent',
        borderRadius: '8px',
        padding: '6px 14px',
        fontSize: '14px',
        fontWeight: active ? 600 : 400,
        transition: 'all 0.2s ease',
        textDecoration: 'none',
        border: active ? '1px solid rgba(99,102,241,0.3)' : '1px solid transparent',
      }}
    >
      {children}
    </Link>
  );
}

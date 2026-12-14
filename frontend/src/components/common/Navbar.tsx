import React from 'react';
import { useAuth } from '../../context/AuthContext';
import { Ship, LogOut, User as UserIcon, Shield, Compass } from 'lucide-react';
import { Link } from 'react-router-dom';

export const Navbar: React.FC = () => {
  const { user, logout, isAdmin } = useAuth();

  return (
    <header className="bg-harbor-900 border-b border-harbor-800 text-paper-100 sticky top-0 z-40 shadow-sm">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-16 items-center">
          {/* Brand Logo with Harbor Heritage Styling */}
          <Link to="/" className="flex items-center space-x-3 group">
            <div className="w-10 h-10 rounded-lg bg-harbor-800 border border-brass-500/40 flex items-center justify-center text-brass-400 shadow-inner group-hover:border-brass-400 transition-colors">
              <Compass className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <span className="font-extrabold text-lg tracking-wider text-white font-display">
                  FREIGHTQUOTE
                </span>
                <span className="text-[10px] bg-brass-500/20 text-brass-300 font-semibold px-2 py-0.5 rounded border border-brass-500/30 uppercase tracking-widest font-mono">
                  MARITIME DESK
                </span>
              </div>
              <p className="text-[10px] text-harbor-300 font-mono tracking-wider">
                HARBOR ROUTE INTELLIGENCE &bull; EST. COMMERCIAL
              </p>
            </div>
          </Link>

          {/* User Status & Controls */}
          {user && (
            <div className="flex items-center space-x-4">
              <div className="hidden sm:flex items-center space-x-2 bg-harbor-800/90 px-3.5 py-1.5 rounded-lg border border-harbor-700">
                {isAdmin ? (
                  <Shield className="w-4 h-4 text-brass-400" />
                ) : (
                  <Ship className="w-4 h-4 text-seagreen-400" />
                )}
                <div className="text-left text-xs">
                  <div className="font-semibold text-paper-50">{user.full_name}</div>
                  <div className="text-[10px] text-harbor-300 font-mono">
                    {user.role} &bull; {user.company_name || user.email}
                  </div>
                </div>
              </div>

              <button
                onClick={logout}
                className="inline-flex items-center space-x-1.5 px-3 py-1.5 text-xs font-medium text-harbor-200 hover:text-white bg-harbor-800 hover:bg-harbor-700/80 rounded-lg transition-colors border border-harbor-700"
                title="Sign out of console"
              >
                <LogOut className="w-4 h-4" />
                <span className="hidden sm:inline">Sign Out</span>
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};

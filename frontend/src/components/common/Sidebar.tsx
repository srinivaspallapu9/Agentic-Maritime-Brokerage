import React from 'react';
import { NavLink } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import {
  LayoutDashboard,
  Compass,
  FileText,
  Boxes,
  Users,
  Database,
  History,
  UserCheck,
  PlusCircle,
  Ship,
  Anchor,
  Sliders,
} from 'lucide-react';

export const Sidebar: React.FC = () => {
  const { isAdmin } = useAuth();

  const customerLinks = [
    { to: '/customer/dashboard', label: 'Overview', icon: LayoutDashboard },
    { to: '/customer/new-shipment', label: 'New Cargo Demand', icon: PlusCircle },
    { to: '/customer/route-agent', label: 'Route Intelligence Desk', icon: Compass },
    { to: '/customer/shipments', label: 'My Shipments', icon: Boxes },
    { to: '/customer/quotations', label: 'Freight Quotations', icon: FileText },
    { to: '/customer/profile', label: 'Shipper Profile', icon: UserCheck },
  ];

  const adminLinks = [
    { to: '/admin/dashboard', label: 'Operations Deck', icon: LayoutDashboard },
    { to: '/admin/customers', label: 'Shippers Directory', icon: Users },
    { to: '/admin/datasets', label: 'Route Datasets', icon: Database },
    { to: '/admin/pricing', label: 'Pricing & Margins', icon: Sliders },
    { to: '/admin/shipments', label: 'All Cargo Demands', icon: Boxes },
    { to: '/admin/quotations', label: 'Brokerage Quotations', icon: FileText },
    { to: '/admin/audit-logs', label: 'Compliance Audit', icon: History },
  ];

  const links = isAdmin ? adminLinks : customerLinks;

  return (
    <aside className="w-64 bg-harbor-900 border-r border-harbor-800 flex flex-col flex-shrink-0 min-h-[calc(100vh-4rem)] shadow-inner">
      <div className="p-4">
        <div className="text-[10px] font-bold text-harbor-400 uppercase tracking-widest px-3 mb-2 font-mono flex items-center justify-between">
          <span>{isAdmin ? 'OPERATIONS DESK' : 'SHIPPER WORKSPACE'}</span>
          <Anchor className="w-3 h-3 text-brass-400/70" />
        </div>
        <nav className="space-y-1">
          {links.map((link) => {
            const Icon = link.icon;
            return (
              <NavLink
                key={link.to}
                to={link.to}
                className={({ isActive }) =>
                  `flex items-center space-x-3 px-3 py-2.5 rounded-lg text-xs font-semibold tracking-wide transition-all duration-150 ${
                    isActive
                      ? 'bg-harbor-800 text-brass-300 border-l-2 border-brass-400 shadow-sm'
                      : 'text-harbor-200 hover:bg-harbor-800/60 hover:text-white'
                  }`
                }
              >
                <Icon className="w-4 h-4 flex-shrink-0" />
                <span>{link.label}</span>
              </NavLink>
            );
          })}
        </nav>
      </div>

      <div className="mt-auto p-4 border-t border-harbor-800 text-xs text-harbor-300 bg-harbor-950/40">
        <div className="flex items-center space-x-2">
          <Ship className="w-4 h-4 text-seagreen-400" />
          <span className="font-semibold text-paper-100">Global Carrier Matrix</span>
        </div>
        <div className="text-[10px] text-harbor-400 mt-1 font-mono">
          Nautical Engine: Active (v1.0)
        </div>
      </div>
    </aside>
  );
};

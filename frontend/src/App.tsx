import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { Layout } from './components/common/Layout';

// Auth Pages
import { LoginPage } from './pages/auth/LoginPage';
import { SignupPage } from './pages/auth/SignupPage';

// Customer Pages
import { CustomerDashboard } from './pages/customer/CustomerDashboard';
import { NewShipmentPage } from './pages/customer/NewShipmentPage';
import { RouteAgentPage } from './pages/customer/RouteAgentPage';
import { MyShipmentsPage } from './pages/customer/MyShipmentsPage';
import { MyQuotationsPage } from './pages/customer/MyQuotationsPage';
import { ProfilePage } from './pages/customer/ProfilePage';

// Admin Pages
import { AdminDashboard } from './pages/admin/AdminDashboard';
import { CustomersPage } from './pages/admin/CustomersPage';
import { RouteDatasetsPage } from './pages/admin/RouteDatasetsPage';
import { PricingManagementPage } from './pages/admin/PricingManagementPage';
import { AdminShipmentsPage } from './pages/admin/AdminShipmentsPage';
import { AdminQuotationsPage } from './pages/admin/AdminQuotationsPage';
import { AuditLogsPage } from './pages/admin/AuditLogsPage';

// Route Protectors
const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, isAdmin, loading } = useAuth();
  if (loading) {
    return <div className="min-h-screen flex items-center justify-center text-xs font-mono text-slate-400">Loading Brokerage Session...</div>;
  }
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return isAdmin ? <Navigate to="/admin/dashboard" replace /> : <>{children}</>;
};

const AdminRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, isAdmin, loading } = useAuth();
  if (loading) {
    return <div className="min-h-screen flex items-center justify-center text-xs font-mono text-slate-400">Loading Brokerage Session...</div>;
  }
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }
  return isAdmin ? <>{children}</> : <Navigate to="/customer/dashboard" replace />;
};

const RootRedirect: React.FC = () => {
  const { isAuthenticated, isAdmin, loading } = useAuth();
  if (loading) return null;
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return isAdmin ? <Navigate to="/admin/dashboard" replace /> : <Navigate to="/customer/dashboard" replace />;
};

export const App: React.FC = () => {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          {/* Public Authentication */}
          <Route path="/login" element={<LoginPage />} />
          <Route path="/signup" element={<SignupPage />} />

          {/* Customer Portal */}
          <Route
            path="/customer"
            element={
              <ProtectedRoute>
                <Layout />
              </ProtectedRoute>
            }
          >
            <Route index element={<Navigate to="/customer/dashboard" replace />} />
            <Route path="dashboard" element={<CustomerDashboard />} />
            <Route path="new-shipment" element={<NewShipmentPage />} />
            <Route path="route-agent" element={<RouteAgentPage />} />
            <Route path="shipments" element={<MyShipmentsPage />} />
            <Route path="quotations" element={<MyQuotationsPage />} />
            <Route path="profile" element={<ProfilePage />} />
          </Route>

          {/* Admin Operations Portal */}
          <Route
            path="/admin"
            element={
              <AdminRoute>
                <Layout />
              </AdminRoute>
            }
          >
            <Route index element={<Navigate to="/admin/dashboard" replace />} />
            <Route path="dashboard" element={<AdminDashboard />} />
            <Route path="customers" element={<CustomersPage />} />
            <Route path="datasets" element={<RouteDatasetsPage />} />
            <Route path="pricing" element={<PricingManagementPage />} />
            <Route path="shipments" element={<AdminShipmentsPage />} />
            <Route path="quotations" element={<AdminQuotationsPage />} />
            <Route path="audit-logs" element={<AuditLogsPage />} />
          </Route>

          {/* Root & Fallback */}
          <Route path="/" element={<RootRedirect />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
};

export default App;

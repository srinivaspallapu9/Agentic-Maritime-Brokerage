import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import api from '../../services/api';
import { Compass, Lock, Mail, AlertCircle, Shield, Ship, Anchor, ArrowRight, CheckCircle2 } from 'lucide-react';
import { Button } from '../../components/common/Button';

export const LoginPage: React.FC = () => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

  const handleAuthenticate = async (authEmail: string, authPass: string) => {
    if (loading) return;
    setError(null);
    setLoading(true);

    try {
      const res = await api.post('/auth/login', { email: authEmail, password: authPass });
      login(res.data);
      if (res.data.role === 'ADMIN') {
        navigate('/admin/dashboard');
      } else {
        navigate('/customer/dashboard');
      }
    } catch (err: any) {
      if (err.response?.status === 401) {
        setError('Incorrect email or password');
      } else if (err.response?.status === 403) {
        setError('This account is inactive or not authorized to sign in');
      } else if (!err.response) {
        setError('Could not connect to the brokerage service. Check connection and retry.');
      } else {
        setError('The service is temporarily unavailable. Please try again later.');
      }
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (loading) return;
    if (!email.trim() || !password) {
      setError('Enter both your work email and password');
      return;
    }
    if (!EMAIL_REGEX.test(email.trim())) {
      setError('Enter a valid work email address');
      return;
    }
    handleAuthenticate(email.trim(), password);
  };

  const handleQuickLogin = (role: 'admin' | 'customer') => {
    const qEmail = role === 'admin' ? 'admin@freightquote.ai' : 'customer@demo.com';
    const qPass = role === 'admin' ? 'AdminPass123!' : 'CustomerPass123!';
    setEmail(qEmail);
    setPassword(qPass);
    handleAuthenticate(qEmail, qPass);
  };

  return (
    <div className="min-h-screen bg-harbor-950 flex flex-col lg:flex-row overflow-hidden font-sans">
      {/* Left: Authentic Maritime Photography & Cartographic Visual Showcase */}
      <div className="lg:w-7/12 relative hidden lg:flex flex-col justify-between p-12 overflow-hidden bg-harbor-900 border-r border-harbor-800">
        {/* Authentic Container Shipping & Harbor Photography Background with Subtle Zoom */}
        <div 
          className="absolute inset-0 bg-cover bg-center transition-transform duration-1000 ease-out transform scale-105 hover:scale-100 opacity-30 mix-blend-luminosity"
          style={{
            backgroundImage: `url('https://images.unsplash.com/photo-1578575437130-527eed3abbec?auto=format&fit=crop&w=2000&q=80')`,
          }}
        />

        {/* Nautical Cartographic Graticule & Bathymetry Vector Overlay */}
        <div className="absolute inset-0 bg-nautical-chart pointer-events-none opacity-80" />

        {/* Top Header on Left Hero */}
        <div className="relative z-10 flex items-center space-x-3">
          <div className="w-10 h-10 rounded-lg bg-harbor-800/90 border border-brass-500/50 flex items-center justify-center text-brass-400 shadow-md">
            <Compass className="w-5 h-5" />
          </div>
          <div>
            <span className="font-extrabold text-xl tracking-wider text-white font-display">
              FREIGHTQUOTE AI
            </span>
            <div className="text-[10px] text-brass-400 font-mono tracking-widest uppercase">
              HARBOR LOGISTICS &bull; COMMERCIAL MARITIME BROKERAGE
            </div>
          </div>
        </div>

        {/* Middle Visual Cartography Showcase */}
        <div className="relative z-10 my-auto py-12 max-w-lg">
          <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-harbor-800/80 border border-brass-500/40 text-brass-300 text-xs font-mono mb-6">
            <Anchor className="w-3.5 h-3.5 text-brass-400" />
            <span>OPERATIONAL CORRIDOR MATRIX EST. 2026</span>
          </div>
          
          <h1 className="text-3xl xl:text-4xl font-extrabold text-white tracking-tight leading-tight">
            Deterministic Route Intelligence & Carrier Quotation Engine
          </h1>
          <p className="mt-4 text-sm text-harbor-200 leading-relaxed">
            Direct access to verified international maritime schedules. Mathematical multi-factor trade-offs across cost, transit speed, and transshipment handling.
          </p>

          {/* Coordinate Readout Badge */}
          <div className="mt-8 grid grid-cols-2 gap-4 border-t border-harbor-700/60 pt-6 font-mono text-xs text-harbor-300">
            <div>
              <div className="text-[10px] text-harbor-400 uppercase tracking-widest">MAJOR CORRIDOR ORIGIN</div>
              <div className="text-paper-100 font-semibold mt-0.5">13°05'N, 80°17'E (Chennai)</div>
            </div>
            <div>
              <div className="text-[10px] text-harbor-400 uppercase tracking-widest">EUROPEAN TERMINAL</div>
              <div className="text-paper-100 font-semibold mt-0.5">51°55'N, 04°29'E (Rotterdam)</div>
            </div>
          </div>
        </div>

        {/* Bottom Status bar on Left */}
        <div className="relative z-10 flex items-center justify-between text-xs font-mono text-harbor-400 border-t border-harbor-800 pt-4">
          <div className="flex items-center space-x-2">
            <span className="w-2 h-2 rounded-full bg-seagreen-400 animate-pulse"></span>
            <span>All Global Shipping Lanes Verified</span>
          </div>
          <div>ISO 9001 / BIMCO Compliant</div>
        </div>
      </div>

      {/* Right: Elegant Asymmetric Form Pane */}
      <div className="lg:w-5/12 flex items-center justify-center p-6 sm:p-12 bg-paper-100 relative">
        <div className="w-full max-w-md space-y-6 animate-slide-up">
          {/* Mobile Header */}
          <div className="lg:hidden text-center mb-6">
            <div className="inline-flex w-12 h-12 rounded-xl bg-harbor-900 border border-brass-500/40 items-center justify-center text-brass-400 mb-2 shadow">
              <Compass className="w-6 h-6" />
            </div>
            <h2 className="text-2xl font-extrabold text-harbor-900 font-display">FREIGHTQUOTE AI</h2>
            <p className="text-xs text-harbor-600 font-mono mt-0.5">Maritime Route Intelligence Platform</p>
          </div>

          <div className="bg-white p-8 rounded-2xl border border-stonegrey-300 shadow-xl shadow-harbor-900/5">
            <div className="mb-6">
              <h2 className="text-xl font-bold text-harbor-900 tracking-tight">Console Authentication</h2>
              <p className="text-xs text-harbor-500 mt-1">
                Enter your authorized commercial shipper or brokerage credentials
              </p>
            </div>

            <form role="form" aria-label="Brokerage sign in" onSubmit={handleSubmit} noValidate className="space-y-4">
              {error && (
                <div role="alert" className="bg-rose-50 border border-rose-200 p-3 rounded-lg flex items-start space-x-2 text-rose-800 text-xs animate-fade-in">
                  <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5 text-rose-600" />
                  <span>{error}</span>
                </div>
              )}

              <div>
                <label htmlFor="email" className="block text-xs font-bold text-harbor-800 uppercase tracking-wider mb-1.5 font-mono">
                  Work Email Address
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-harbor-400">
                    <Mail className="w-4 h-4" />
                  </div>
                  <input
                    id="email"
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="shipper@maritime.com"
                    className="w-full pl-10 pr-3.5 py-2.5 bg-paper-50 border border-stonegrey-300 rounded-lg text-sm text-harbor-900 placeholder-harbor-400 focus:outline-none focus:ring-2 focus:ring-brass-500 focus:border-brass-500 focus:bg-white transition-all duration-150"
                  />
                </div>
              </div>

              <div>
                <label htmlFor="password" className="block text-xs font-bold text-harbor-800 uppercase tracking-wider mb-1.5 font-mono">
                  Password
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-harbor-400">
                    <Lock className="w-4 h-4" />
                  </div>
                  <input
                    id="password"
                    type="password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••"
                    className="w-full pl-10 pr-3.5 py-2.5 bg-paper-50 border border-stonegrey-300 rounded-lg text-sm text-harbor-900 placeholder-harbor-400 focus:outline-none focus:ring-2 focus:ring-brass-500 focus:border-brass-500 focus:bg-white transition-all duration-150"
                  />
                </div>
              </div>

              <Button
                type="submit"
                variant="brass"
                className="w-full text-xs font-bold uppercase tracking-wider py-3 mt-1"
                loading={loading}
              >
                {loading ? 'Signing in...' : 'Sign In to Brokerage'}
              </Button>
            </form>

            {/* First-Click Quick Authentication Shortcuts */}
            <div className="mt-6 pt-5 border-t border-stonegrey-200">
              <div className="text-[11px] font-mono uppercase tracking-wider text-harbor-500 text-center mb-2.5">
                Instant Verification Credentials
              </div>
              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  onClick={() => handleQuickLogin('customer')}
                  disabled={loading}
                  className="flex items-center justify-center space-x-1.5 px-3 py-2 bg-paper-100 hover:bg-paper-200 border border-stonegrey-300 rounded-lg text-xs font-semibold text-harbor-800 hover:border-seagreen-500 transition-all duration-150 shadow-sm"
                >
                  <Ship className="w-3.5 h-3.5 text-seagreen-600" />
                  <span>Customer Shippers</span>
                </button>
                <button
                  type="button"
                  onClick={() => handleQuickLogin('admin')}
                  disabled={loading}
                  className="flex items-center justify-center space-x-1.5 px-3 py-2 bg-paper-100 hover:bg-paper-200 border border-stonegrey-300 rounded-lg text-xs font-semibold text-harbor-800 hover:border-brass-500 transition-all duration-150 shadow-sm"
                >
                  <Shield className="w-3.5 h-3.5 text-brass-600" />
                  <span>Admin Operations</span>
                </button>
              </div>
            </div>

            <div className="mt-6 text-center text-xs text-harbor-600">
              New maritime customer?{' '}
              <Link to="/signup" className="text-brass-600 hover:text-brass-700 font-bold underline underline-offset-2">
                Register Shipper Account
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import api from '../../services/api';
import { Compass, User, Mail, Lock, Building, Phone, Globe, AlertCircle, CheckCircle2, Ship } from 'lucide-react';
import { Button } from '../../components/common/Button';

export const SignupPage: React.FC = () => {
  const [formData, setFormData] = useState({
    email: '',
    password: '',
    full_name: '',
    company_name: '',
    phone_number: '',
    country: '',
  });
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setFormData((prev) => ({
      ...prev,
      [e.target.name]: e.target.value,
    }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);

    try {
      await api.post('/auth/signup', formData);
      setSuccess(true);
      setTimeout(() => {
        navigate('/login');
      }, 1800);
    } catch (err: any) {
      setError(
        err.response?.data?.detail || 'Registration failed. Please verify credentials.'
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-harbor-950 flex flex-col lg:flex-row overflow-hidden font-sans">
      {/* Left: Authentic Maritime Imagery & Brand Panel */}
      <div className="lg:w-6/12 relative hidden lg:flex flex-col justify-between p-12 overflow-hidden bg-harbor-900 border-r border-harbor-800">
        <div 
          className="absolute inset-0 bg-cover bg-center opacity-30 mix-blend-luminosity"
          style={{
            backgroundImage: `url('https://images.unsplash.com/photo-1542314831-068cd1dbfeeb?auto=format&fit=crop&w=2000&q=80')`,
          }}
        />
        <div className="absolute inset-0 bg-nautical-chart pointer-events-none opacity-80" />

        <div className="relative z-10 flex items-center space-x-3">
          <div className="w-10 h-10 rounded-lg bg-harbor-800 border border-brass-500/50 flex items-center justify-center text-brass-400">
            <Compass className="w-5 h-5" />
          </div>
          <div>
            <span className="font-extrabold text-xl tracking-wider text-white font-display">
              FREIGHTQUOTE AI
            </span>
            <div className="text-[10px] text-brass-400 font-mono tracking-widest uppercase">
              REGISTER SHIPPER CONSOLE
            </div>
          </div>
        </div>

        <div className="relative z-10 my-auto py-8 max-w-md">
          <h1 className="text-3xl font-extrabold text-white tracking-tight leading-tight">
            Seamless Cargo Demands & Instant Carrier Quotations
          </h1>
          <p className="mt-3 text-sm text-harbor-200 leading-relaxed">
            Register your enterprise maritime profile to unlock instant route optimization, compare transit days with cost tradeoffs, and export verified PDF freight quotes.
          </p>
        </div>

        <div className="relative z-10 text-xs font-mono text-harbor-400 border-t border-harbor-800 pt-4">
          Autonomous Freight Brokerage Engine &bull; Version 1.0
        </div>
      </div>

      {/* Right: Registration Form */}
      <div className="lg:w-6/12 flex items-center justify-center p-6 sm:p-12 bg-paper-100 relative">
        <div className="w-full max-w-md space-y-6 animate-slide-up">
          <div className="bg-white p-8 rounded-2xl border border-stonegrey-300 shadow-xl shadow-harbor-900/5">
            <div className="mb-6">
              <h2 className="text-xl font-bold text-harbor-900 tracking-tight">Create Shipper Account</h2>
              <p className="text-xs text-harbor-500 mt-1">
                Establish corporate coordinates for container logistics requests
              </p>
            </div>

            {success ? (
              <div className="text-center py-8">
                <CheckCircle2 className="w-12 h-12 text-seagreen-600 mx-auto mb-3" />
                <h3 className="text-base font-bold text-harbor-900">Shipper Account Initialized</h3>
                <p className="text-xs text-harbor-600 mt-1">Navigating to secure login console...</p>
              </div>
            ) : (
              <form className="space-y-4" onSubmit={handleSubmit}>
                {error && (
                  <div className="bg-rose-50 border border-rose-200 p-3 rounded-lg flex items-start space-x-2 text-rose-800 text-xs">
                    <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5 text-rose-600" />
                    <span>{error}</span>
                  </div>
                )}

                <div>
                  <label className="block text-xs font-bold text-harbor-800 uppercase tracking-wider mb-1 font-mono">
                    Full Name *
                  </label>
                  <div className="relative">
                    <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-harbor-400">
                      <User className="w-4 h-4" />
                    </div>
                    <input
                      type="text"
                      name="full_name"
                      required
                      value={formData.full_name}
                      onChange={handleChange}
                      placeholder="e.g. Captain Jonathan Vance"
                      className="w-full pl-9 pr-3 py-2 bg-paper-50 border border-stonegrey-300 rounded-lg text-sm text-harbor-900 focus:outline-none focus:ring-2 focus:ring-brass-500 focus:bg-white"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-bold text-harbor-800 uppercase tracking-wider mb-1 font-mono">
                    Company / Organization
                  </label>
                  <div className="relative">
                    <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-harbor-400">
                      <Building className="w-4 h-4" />
                    </div>
                    <input
                      type="text"
                      name="company_name"
                      value={formData.company_name}
                      onChange={handleChange}
                      placeholder="e.g. Pacific Cargo Transshipment Ltd"
                      className="w-full pl-9 pr-3 py-2 bg-paper-50 border border-stonegrey-300 rounded-lg text-sm text-harbor-900 focus:outline-none focus:ring-2 focus:ring-brass-500 focus:bg-white"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-bold text-harbor-800 uppercase tracking-wider mb-1 font-mono">
                    Email Address *
                  </label>
                  <div className="relative">
                    <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-harbor-400">
                      <Mail className="w-4 h-4" />
                    </div>
                    <input
                      type="email"
                      name="email"
                      required
                      value={formData.email}
                      onChange={handleChange}
                      placeholder="shipper@domain.com"
                      className="w-full pl-9 pr-3 py-2 bg-paper-50 border border-stonegrey-300 rounded-lg text-sm text-harbor-900 focus:outline-none focus:ring-2 focus:ring-brass-500 focus:bg-white"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-bold text-harbor-800 uppercase tracking-wider mb-1 font-mono">
                    Security Passkey *
                  </label>
                  <div className="relative">
                    <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-harbor-400">
                      <Lock className="w-4 h-4" />
                    </div>
                    <input
                      type="password"
                      name="password"
                      required
                      minLength={8}
                      value={formData.password}
                      onChange={handleChange}
                      placeholder="At least 8 characters"
                      className="w-full pl-9 pr-3 py-2 bg-paper-50 border border-stonegrey-300 rounded-lg text-sm text-harbor-900 focus:outline-none focus:ring-2 focus:ring-brass-500 focus:bg-white"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="block text-xs font-bold text-harbor-800 uppercase tracking-wider mb-1 font-mono">
                      Phone Number
                    </label>
                    <input
                      type="text"
                      name="phone_number"
                      value={formData.phone_number}
                      onChange={handleChange}
                      placeholder="+1-555-0199"
                      className="w-full px-3 py-2 bg-paper-50 border border-stonegrey-300 rounded-lg text-sm text-harbor-900 focus:outline-none focus:ring-2 focus:ring-brass-500 focus:bg-white"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-bold text-harbor-800 uppercase tracking-wider mb-1 font-mono">
                      Country
                    </label>
                    <input
                      type="text"
                      name="country"
                      value={formData.country}
                      onChange={handleChange}
                      placeholder="Singapore"
                      className="w-full px-3 py-2 bg-paper-50 border border-stonegrey-300 rounded-lg text-sm text-harbor-900 focus:outline-none focus:ring-2 focus:ring-brass-500 focus:bg-white"
                    />
                  </div>
                </div>

                <Button
                  type="submit"
                  variant="brass"
                  className="w-full text-xs font-bold uppercase tracking-wider py-3 mt-2"
                  loading={loading}
                >
                  Register Shipper Account
                </Button>

                <div className="pt-2 text-center text-xs text-harbor-600">
                  Already registered?{' '}
                  <Link to="/login" className="text-brass-600 hover:text-brass-700 font-bold underline underline-offset-2">
                    Sign in here
                  </Link>
                </div>
              </form>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

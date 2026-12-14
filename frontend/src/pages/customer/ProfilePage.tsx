import React, { useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import api from '../../services/api';
import { Card } from '../../components/common/Card';
import { Button } from '../../components/common/Button';
import { User, Building, Mail, Phone, Globe, Shield, CheckCircle2, AlertCircle, Anchor } from 'lucide-react';

export const ProfilePage: React.FC = () => {
  const { user, refreshUser } = useAuth();
  const [formData, setFormData] = useState({
    full_name: user?.full_name || '',
    company_name: user?.company_name || '',
    phone: user?.phone || '',
    country: user?.country || '',
    preferred_currency: user?.preferred_currency || 'USD',
  });

  const [saving, setSaving] = useState(false);
  const [detecting, setDetecting] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleDetectLocation = () => {
    setError(null);
    if (!navigator.geolocation) {
      setError('Geolocation is not supported by your browser.');
      return;
    }
    setDetecting(true);
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        try {
          const res = await api.post('/customer/location-currency', {
            latitude: pos.coords.latitude,
            longitude: pos.coords.longitude,
          });
          setFormData((prev) => ({
            ...prev,
            country: res.data.country || prev.country,
            preferred_currency: res.data.preferred_currency || prev.preferred_currency,
          }));
          await refreshUser();
          setSaved(true);
          setTimeout(() => setSaved(false), 3000);
        } catch {
          setError('Could not detect currency from location; falling back to manual settings.');
        } finally {
          setDetecting(false);
        }
      },
      () => {
        setDetecting(false);
        setError('Location permission denied. You may enter your country or currency below.');
      }
    );
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setSaved(false);

    try {
      await api.put('/customer/profile', formData);
      await refreshUser();
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to update company profile.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6 font-sans">
      <div className="border-b border-stonegrey-300 pb-5">
        <div className="flex items-center space-x-2 text-brass-700 text-xs font-mono font-bold uppercase tracking-widest mb-1">
          <Anchor className="w-3.5 h-3.5 text-brass-600" />
          <span>SHIPPER ACCOUNT COORDINATES</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-harbor-900 tracking-tight">
          Company & Shipper Profile
        </h1>
        <p className="text-xs text-harbor-500 mt-1 font-mono">
          Manage your enterprise maritime billing coordinates and commercial logistics profile.
        </p>
      </div>

      <Card>
        <form onSubmit={handleSubmit} className="space-y-5">
          {saved && (
            <div className="bg-seagreen-50 border border-seagreen-200 p-3.5 rounded-lg flex items-center space-x-2 text-seagreen-800 text-xs font-mono">
              <CheckCircle2 className="w-4 h-4 text-seagreen-600 flex-shrink-0" />
              <span>Shipper profile details updated successfully.</span>
            </div>
          )}

          {error && (
            <div className="bg-rose-50 border border-rose-200 p-3.5 rounded-lg flex items-center space-x-2 text-rose-800 text-xs font-mono">
              <AlertCircle className="w-4 h-4 text-rose-600 flex-shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <div>
            <label className="block text-xs font-bold text-harbor-800 uppercase tracking-wider mb-1 font-mono">
              Email Address (Account Identifier)
            </label>
            <input
              type="text"
              disabled
              value={user?.email || ''}
              className="w-full px-3 py-2 bg-paper-100 border border-stonegrey-300 rounded-lg text-sm text-harbor-500 font-mono cursor-not-allowed"
            />
          </div>

          <div>
            <label className="block text-xs font-bold text-harbor-800 uppercase tracking-wider mb-1 font-mono">
              Contact / Manager Full Name
            </label>
            <input
              type="text"
              required
              value={formData.full_name}
              onChange={(e) => setFormData({ ...formData, full_name: e.target.value })}
              className="w-full px-3 py-2 bg-white border border-stonegrey-300 rounded-lg text-sm text-harbor-900 focus:outline-none focus:ring-2 focus:ring-brass-500"
            />
          </div>

          <div>
            <label className="block text-xs font-bold text-harbor-800 uppercase tracking-wider mb-1 font-mono">
              Company Name
            </label>
            <input
              type="text"
              value={formData.company_name}
              onChange={(e) => setFormData({ ...formData, company_name: e.target.value })}
              className="w-full px-3 py-2 bg-white border border-stonegrey-300 rounded-lg text-sm text-harbor-900 focus:outline-none focus:ring-2 focus:ring-brass-500"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-bold text-harbor-800 uppercase tracking-wider mb-1 font-mono">
                Phone Number
              </label>
              <input
                type="text"
                value={formData.phone}
                onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                className="w-full px-3 py-2 bg-white border border-stonegrey-300 rounded-lg text-sm text-harbor-900 focus:outline-none focus:ring-2 focus:ring-brass-500 font-mono"
              />
            </div>
            <div>
              <label className="block text-xs font-bold text-harbor-800 uppercase tracking-wider mb-1 font-mono">
                Country
              </label>
              <input
                type="text"
                value={formData.country}
                onChange={(e) => setFormData({ ...formData, country: e.target.value })}
                className="w-full px-3 py-2 bg-white border border-stonegrey-300 rounded-lg text-sm text-harbor-900 focus:outline-none focus:ring-2 focus:ring-brass-500 font-mono"
              />
            </div>
            <div>
              <label className="block text-xs font-bold text-harbor-800 uppercase tracking-wider mb-1 font-mono">
                Display Currency
              </label>
              <input
                type="text"
                maxLength={3}
                value={formData.preferred_currency}
                onChange={(e) => setFormData({ ...formData, preferred_currency: e.target.value.toUpperCase() })}
                className="w-full px-3 py-2 bg-white border border-stonegrey-300 rounded-lg text-sm text-harbor-900 focus:outline-none focus:ring-2 focus:ring-brass-500 font-mono uppercase"
              />
            </div>
          </div>

          <div className="pt-3 border-t border-stonegrey-200 flex flex-wrap items-center justify-between gap-3">
            <Button type="button" variant="secondary" loading={detecting} onClick={handleDetectLocation}>
              <Globe className="w-4 h-4 mr-1.5" />
              Detect Country & Currency
            </Button>
            <Button type="submit" variant="primary" loading={saving} className="font-bold uppercase tracking-wider text-xs">
              Save Profile Changes
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
};

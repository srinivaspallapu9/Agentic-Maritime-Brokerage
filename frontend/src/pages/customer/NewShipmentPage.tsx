import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../../services/api';
import { Card } from '../../components/common/Card';
import { Button } from '../../components/common/Button';
import { Anchor, ArrowRight, AlertCircle, Ship } from 'lucide-react';

export const NewShipmentPage: React.FC = () => {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [availablePorts, setAvailablePorts] = useState<{ origins: string[]; destinations: string[] }>({
    origins: [],
    destinations: [],
  });

  const [formData, setFormData] = useState({
    origin: '',
    destination: '',
    cargo_type: 'General Merchandise',
    container_type: '20FT Standard',
    container_quantity: 1,
    cargo_weight: 12000.0,
    departure_date: new Date().toISOString().split('T')[0],
    priority: 'BALANCED',
    special_instructions: '',
  });

  useEffect(() => {
    const fetchPorts = async () => {
      try {
        const res = await api.get('/routes/ports');
        setAvailablePorts(res.data);
        if (res.data.origins.length > 0) {
          setFormData((prev) => ({
            ...prev,
            origin: prev.origin || res.data.origins[0],
            destination: prev.destination || (res.data.destinations[0] || 'Rotterdam'),
          }));
        }
      } catch (err) {
        console.error('Failed to load ports', err);
      }
    };
    fetchPorts();
  }, []);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => {
    const { name, value } = e.target;
    setFormData((prev) => ({
      ...prev,
      [name]: name === 'container_quantity' ? parseInt(value) || 1 : name === 'cargo_weight' ? parseFloat(value) || 0 : value,
    }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (formData.origin.toLowerCase().trim() === formData.destination.toLowerCase().trim()) {
      setError('Origin and Destination ports must be different.');
      return;
    }

    setLoading(true);
    try {
      const res = await api.post('/customer/shipments', formData);
      const newShipment = res.data;
      navigate(`/customer/route-agent?shipment_id=${newShipment.id}`);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to create shipment demand.');
      setLoading(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6 font-sans">
      <div className="border-b border-stonegrey-300 pb-5">
        <div className="flex items-center space-x-2 text-brass-700 text-xs font-mono font-bold uppercase tracking-widest mb-1">
          <Anchor className="w-3.5 h-3.5 text-brass-600" />
          <span>MARITIME FREIGHT ORDER SPECIFICATION</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-harbor-900 tracking-tight">
          Register New Cargo Demand
        </h1>
        <p className="text-xs text-harbor-500 mt-1 font-mono">
          Specify origin, destination, container configurations, and optimization weights.
        </p>
      </div>

      <Card>
        <form onSubmit={handleSubmit} className="space-y-6">
          {error && (
            <div className="bg-rose-50 border border-rose-200 p-3.5 rounded-lg flex items-start space-x-2 text-rose-800 text-xs font-mono">
              <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5 text-rose-600" />
              <span>{error}</span>
            </div>
          )}

          {/* Port Corridor */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 bg-paper-100 p-4 rounded-xl border border-stonegrey-300">
            <div>
              <label className="block text-xs font-bold text-harbor-800 uppercase tracking-wider mb-1.5 font-mono">
                Port of Origin *
              </label>
              <input
                type="text"
                name="origin"
                required
                list="origins-list"
                value={formData.origin}
                onChange={handleChange}
                placeholder="e.g. Chennai"
                className="w-full px-3 py-2 bg-white border border-stonegrey-300 rounded-lg text-sm text-harbor-900 focus:outline-none focus:ring-2 focus:ring-brass-500"
              />
              <datalist id="origins-list">
                {availablePorts.origins.map((p) => (
                  <option key={p} value={p} />
                ))}
              </datalist>
            </div>

            <div>
              <label className="block text-xs font-bold text-harbor-800 uppercase tracking-wider mb-1.5 font-mono">
                Port of Destination *
              </label>
              <input
                type="text"
                name="destination"
                required
                list="destinations-list"
                value={formData.destination}
                onChange={handleChange}
                placeholder="e.g. Rotterdam"
                className="w-full px-3 py-2 bg-white border border-stonegrey-300 rounded-lg text-sm text-harbor-900 focus:outline-none focus:ring-2 focus:ring-brass-500"
              />
              <datalist id="destinations-list">
                {availablePorts.destinations.map((p) => (
                  <option key={p} value={p} />
                ))}
              </datalist>
            </div>
          </div>

          {/* Cargo Details */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-bold text-harbor-800 uppercase tracking-wider mb-1.5 font-mono">
                Cargo Classification
              </label>
              <select
                name="cargo_type"
                value={formData.cargo_type}
                onChange={handleChange}
                className="w-full px-3 py-2 bg-white border border-stonegrey-300 rounded-lg text-sm text-harbor-900 focus:outline-none focus:ring-2 focus:ring-brass-500 font-mono"
              >
                <option value="General Merchandise">General Merchandise</option>
                <option value="Dry Bulk">Dry Bulk</option>
                <option value="Refrigerated / Reefer">Refrigerated / Reefer</option>
                <option value="Hazardous / Chemicals">Hazardous / Chemicals</option>
                <option value="Industrial Machinery">Industrial Machinery</option>
                <option value="Consumer Electronics">Consumer Electronics</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-bold text-harbor-800 uppercase tracking-wider mb-1.5 font-mono">
                Container Type
              </label>
              <select
                name="container_type"
                value={formData.container_type}
                onChange={handleChange}
                className="w-full px-3 py-2 bg-white border border-stonegrey-300 rounded-lg text-sm text-harbor-900 focus:outline-none focus:ring-2 focus:ring-brass-500 font-mono"
              >
                <option value="20FT Standard">20FT Standard</option>
                <option value="40FT Standard">40FT Standard</option>
                <option value="40FT High Cube">40FT High Cube</option>
                <option value="40FT Reefer">40FT Reefer</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-bold text-harbor-800 uppercase tracking-wider mb-1.5 font-mono">
                Container Quantity (TEU)
              </label>
              <input
                type="number"
                name="container_quantity"
                min="1"
                max="500"
                value={formData.container_quantity}
                onChange={handleChange}
                className="w-full px-3 py-2 bg-white border border-stonegrey-300 rounded-lg text-sm text-harbor-900 focus:outline-none focus:ring-2 focus:ring-brass-500 font-mono"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-bold text-harbor-800 uppercase tracking-wider mb-1.5 font-mono">
                Total Weight (kg)
              </label>
              <input
                type="number"
                name="cargo_weight"
                min="100"
                value={formData.cargo_weight}
                onChange={handleChange}
                className="w-full px-3 py-2 bg-white border border-stonegrey-300 rounded-lg text-sm text-harbor-900 focus:outline-none focus:ring-2 focus:ring-brass-500 font-mono"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-harbor-800 uppercase tracking-wider mb-1.5 font-mono">
                Optimization Priority Preference
              </label>
              <select
                name="priority"
                value={formData.priority}
                onChange={handleChange}
                className="w-full px-3 py-2 bg-white border border-stonegrey-300 rounded-lg text-sm text-harbor-900 focus:outline-none focus:ring-2 focus:ring-brass-500 font-mono"
              >
                <option value="BALANCED">Balanced (Cost 40%, Transit 35%, Dist 15%, Stops 10%)</option>
                <option value="COST">Cost (Lowest Total Freight USD)</option>
                <option value="SPEED">Speed (Fastest Transit Days)</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-bold text-harbor-800 uppercase tracking-wider mb-1.5 font-mono">
              Special Handling Instructions (Optional)
            </label>
            <textarea
              name="special_instructions"
              rows={2}
              value={formData.special_instructions}
              onChange={handleChange}
              placeholder="e.g. Temperature monitoring required, cargo insured"
              className="w-full px-3 py-2 bg-white border border-stonegrey-300 rounded-lg text-sm text-harbor-900 focus:outline-none focus:ring-2 focus:ring-brass-500"
            />
          </div>

          <div className="pt-3 border-t border-stonegrey-200 flex justify-end space-x-3">
            <Button
              type="button"
              variant="outline"
              onClick={() => navigate('/customer/dashboard')}
            >
              Cancel
            </Button>
            <Button type="submit" variant="brass" loading={loading} className="font-bold uppercase tracking-wider text-xs">
              <span className="flex items-center space-x-1.5">
                <span>Save & Run Route Optimization</span>
                <ArrowRight className="w-4 h-4" />
              </span>
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
};

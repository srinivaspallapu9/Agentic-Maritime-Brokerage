import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api from '../../services/api';
import { Card } from '../../components/common/Card';
import { Button } from '../../components/common/Button';
import { Badge } from '../../components/common/Badge';
import { ShipmentRequest, Quotation } from '../../types';
import { Boxes, PlusCircle, Compass, ArrowRight, Anchor, Search, Filter, CheckCircle2, AlertCircle } from 'lucide-react';

export const MyShipmentsPage: React.FC = () => {
  const [shipments, setShipments] = useState<ShipmentRequest[]>([]);
  const [acceptedShipmentIds, setAcceptedShipmentIds] = useState<Set<string>>(new Set());
  const [confirmingId, setConfirmingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('');

  const fetchShipments = async () => {
    try {
      const [shipRes, quoteRes] = await Promise.all([
        api.get<ShipmentRequest[]>('/customer/shipments'),
        api.get<Quotation[]>('/customer/quotations'),
      ]);
      setShipments(shipRes.data);
      const acceptedIds = new Set(
        quoteRes.data.filter((q) => q.status === 'ACCEPTED').map((q) => q.shipment_id)
      );
      setAcceptedShipmentIds(acceptedIds);
    } catch (err) {
      console.error('Failed to load shipments', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchShipments();
  }, []);

  const handleConfirmBooking = async (shipmentId: string) => {
    setConfirmingId(shipmentId);
    setError(null);
    setNotice(null);
    try {
      await api.post(`/customer/shipments/${shipmentId}/confirm-booking`);
      setNotice('Shipment booking confirmed. Status updated to BOOKED.');
      await fetchShipments();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to confirm shipment booking.');
    } finally {
      setConfirmingId(null);
    }
  };

  const filteredShipments = shipments.filter((s) => {
    const matchesSearch =
      s.origin.toLowerCase().includes(searchQuery.toLowerCase()) ||
      s.destination.toLowerCase().includes(searchQuery.toLowerCase()) ||
      s.cargo_type.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesStatus = statusFilter ? s.status === statusFilter : true;
    return matchesSearch && matchesStatus;
  });

  return (
    <div className="space-y-6 font-sans">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-stonegrey-300 pb-5">
        <div>
          <div className="flex items-center space-x-2 text-brass-700 text-xs font-mono font-bold uppercase tracking-widest mb-1">
            <Anchor className="w-3.5 h-3.5 text-brass-600" />
            <span>COMMERCIAL CARGO REGISTRY</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-harbor-900 tracking-tight">
            My Maritime Shipment Requests
          </h1>
          <p className="text-xs text-harbor-500 mt-1 font-mono">
            Registered container shipping demands and their routing lifecycle status.
          </p>
        </div>
        <Link to="/customer/new-shipment">
          <Button variant="brass" size="sm" className="font-bold uppercase tracking-wider text-xs">
            <PlusCircle className="w-4 h-4 mr-1.5" />
            New Cargo Demand
          </Button>
        </Link>
      </div>

      {/* Filter and Search Bar */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-3">
        <div className="relative w-full sm:w-72">
          <Search className="w-4 h-4 text-harbor-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search port or cargo..."
            className="w-full pl-9 pr-3 py-2 bg-white border border-stonegrey-300 rounded-lg text-xs font-mono text-harbor-900 focus:outline-none focus:ring-2 focus:ring-brass-500"
          />
        </div>

        <div className="flex items-center space-x-2 w-full sm:w-auto">
          <Filter className="w-4 h-4 text-harbor-500" />
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-3 py-2 bg-white border border-stonegrey-300 rounded-lg text-xs font-mono font-medium text-harbor-800 focus:outline-none focus:ring-2 focus:ring-brass-500"
          >
            <option value="">All Statuses</option>
            <option value="PENDING">PENDING</option>
            <option value="QUOTED">QUOTED</option>
            <option value="BOOKED">BOOKED</option>
            <option value="IN_TRANSIT">IN_TRANSIT</option>
            <option value="DELIVERED">DELIVERED</option>
            <option value="CANCELLED">CANCELLED</option>
          </select>
        </div>
      </div>

      {error && (
        <div className="p-3 bg-red-50 border border-red-200 rounded-md text-xs text-red-700 font-mono flex items-center space-x-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {notice && (
        <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-md text-xs text-emerald-800 font-mono flex items-center space-x-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      <Card>
        {loading ? (
          <div className="py-12 text-center text-harbor-400 text-xs font-mono">Loading shipments...</div>
        ) : filteredShipments.length === 0 ? (
          <div className="py-12 text-center">
            <Boxes className="w-12 h-12 text-harbor-300 mx-auto mb-2" />
            <h3 className="text-sm font-bold text-harbor-800">No shipments registered yet</h3>
            <p className="text-xs text-harbor-500 mt-1 max-w-sm mx-auto font-mono">
              Create your first maritime shipment demand to trigger carrier route matching and intelligent quotation.
            </p>
            <Link to="/customer/new-shipment" className="inline-block mt-4">
              <Button variant="brass" size="sm" className="font-bold">Register Demand</Button>
            </Link>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-stonegrey-200 text-xs">
              <thead className="bg-paper-100 text-harbor-700 font-mono uppercase tracking-wider text-[11px]">
                <tr>
                  <th className="py-3 px-4 text-left">Shipment ID</th>
                  <th className="py-3 px-4 text-left">Corridor Lane</th>
                  <th className="py-3 px-4 text-left">Cargo Classification</th>
                  <th className="py-3 px-4 text-center">Containers</th>
                  <th className="py-3 px-4 text-center">Priority</th>
                  <th className="py-3 px-4 text-center">Status</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-stonegrey-100 font-medium text-harbor-800">
                {filteredShipments.map((s) => (
                  <tr key={s.id} className="hover:bg-paper-50/80 transition-colors">
                    <td className="py-3.5 px-4 font-mono font-bold text-harbor-900">
                      <span className="bg-paper-100 px-2 py-0.5 rounded border border-stonegrey-300">
                        {s.id.slice(0, 8)}...
                      </span>
                    </td>
                    <td className="py-3.5 px-4">
                      <div className="flex items-center space-x-1.5 font-bold text-harbor-900 font-mono">
                        <span>{s.origin}</span>
                        <ArrowRight className="w-3.5 h-3.5 text-brass-600" />
                        <span>{s.destination}</span>
                      </div>
                    </td>
                    <td className="py-3.5 px-4 text-harbor-600 font-mono">{s.cargo_type}</td>
                    <td className="py-3.5 px-4 text-center font-mono">
                      {s.container_quantity} x {s.container_type}
                    </td>
                    <td className="py-3.5 px-4 text-center">
                      <Badge variant="brass">{s.priority}</Badge>
                    </td>
                    <td className="py-3.5 px-4 text-center">
                      <Badge
                        variant={
                          s.status === 'DELIVERED' || s.status === 'BOOKED'
                            ? 'success'
                            : s.status === 'CANCELLED'
                            ? 'danger'
                            : s.status === 'QUOTED' || s.status === 'IN_TRANSIT'
                            ? 'brass'
                            : 'slate'
                        }
                      >
                        {s.status}
                      </Badge>
                    </td>
                    <td className="py-3.5 px-4 text-right space-x-1.5 whitespace-nowrap">
                      {s.status === 'QUOTED' && acceptedShipmentIds.has(s.id) && (
                        <Button
                          variant="primary"
                          size="sm"
                          loading={confirmingId === s.id}
                          onClick={() => handleConfirmBooking(s.id)}
                        >
                          <CheckCircle2 className="w-3.5 h-3.5 mr-1" />
                          Confirm Booking
                        </Button>
                      )}
                      {(s.status === 'PENDING' || s.status === 'QUOTED') && (
                        <Link to={`/customer/route-agent?shipment_id=${s.id}`}>
                          <Button variant="outline" size="sm" className="font-mono text-[10px]">
                            <Compass className="w-3.5 h-3.5 mr-1 text-brass-700" />
                            Optimize
                          </Button>
                        </Link>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
};

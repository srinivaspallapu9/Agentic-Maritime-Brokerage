import React, { useEffect, useState } from 'react';
import api from '../../services/api';
import { Card } from '../../components/common/Card';
import { Badge } from '../../components/common/Badge';
import { Button } from '../../components/common/Button';
import { ShipmentRequest } from '../../types';
import { ArrowRight, Filter, Anchor, Truck, CheckCircle2, XCircle } from 'lucide-react';

export const AdminShipmentsPage: React.FC = () => {
  const [shipments, setShipments] = useState<ShipmentRequest[]>([]);
  const [loading, setLoading] = useState(true);
  const [filterStatus, setFilterStatus] = useState<string>('');
  const [updatingId, setUpdatingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const fetchShipments = async () => {
    setLoading(true);
    try {
      const url = filterStatus
        ? `/admin/shipments?status_filter=${filterStatus}`
        : '/admin/shipments';
      const res = await api.get(url);
      setShipments(res.data);
    } catch (err) {
      console.error('Failed to load all shipments', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchShipments();
  }, [filterStatus]);

  const handleTransition = async (shipmentId: string, nextStatus: string) => {
    setUpdatingId(shipmentId);
    setError(null);
    try {
      await api.put(`/admin/shipments/${shipmentId}/status?new_status=${nextStatus}`);
      await fetchShipments();
    } catch (err: any) {
      setError(err.response?.data?.detail || `Failed to transition shipment to ${nextStatus}.`);
    } finally {
      setUpdatingId(null);
    }
  };

  return (
    <div className="space-y-6 font-sans">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-stonegrey-300 pb-5">
        <div>
          <div className="flex items-center space-x-2 text-brass-700 text-xs font-mono font-bold uppercase tracking-widest mb-1">
            <Anchor className="w-3.5 h-3.5 text-brass-600" />
            <span>GLOBAL FREIGHT REPOSITORIES</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-harbor-900 tracking-tight">
            All Cargo Shipment Demands
          </h1>
          <p className="text-xs text-harbor-500 mt-1 font-mono">
            Shipment lifecycle governance: PENDING &rarr; QUOTED &rarr; BOOKED &rarr; IN_TRANSIT &rarr; DELIVERED.
          </p>
        </div>

        <div className="flex items-center space-x-2">
          <Filter className="w-4 h-4 text-harbor-500" />
          <select
            value={filterStatus}
            onChange={(e) => setFilterStatus(e.target.value)}
            className="px-3 py-2 bg-white border border-stonegrey-300 rounded-lg text-xs font-mono font-medium text-harbor-800 focus:outline-none focus:ring-2 focus:ring-brass-500"
          >
            <option value="">All Operational Statuses</option>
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
        <div role="alert" className="bg-rose-50 border border-rose-200 p-3.5 rounded-lg text-rose-800 text-xs font-mono">
          {error}
        </div>
      )}

      <Card>
        {loading ? (
          <div className="py-12 text-center text-harbor-400 text-xs font-mono">Loading global shipments...</div>
        ) : shipments.length === 0 ? (
          <div className="py-12 text-center text-harbor-500 text-xs font-mono">No shipments matching criteria found.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-stonegrey-200 text-xs">
              <thead className="bg-paper-100 text-harbor-700 font-mono uppercase tracking-wider text-[11px]">
                <tr>
                  <th className="py-3 px-4 text-left">Shipment ID</th>
                  <th className="py-3 px-4 text-left">Shipper ID</th>
                  <th className="py-3 px-4 text-left">Corridor Lane</th>
                  <th className="py-3 px-4 text-left">Cargo Classification</th>
                  <th className="py-3 px-4 text-center">Containers</th>
                  <th className="py-3 px-4 text-center">Priority</th>
                  <th className="py-3 px-4 text-center">Status</th>
                  <th className="py-3 px-4 text-right">Lifecycle Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-stonegrey-100 font-medium text-harbor-800">
                {shipments.map((s) => (
                  <tr key={s.id} className="hover:bg-paper-50/80 transition-colors">
                    <td className="py-3.5 px-4 font-mono font-bold text-harbor-900">
                      <span className="bg-paper-100 px-2 py-0.5 rounded border border-stonegrey-300">
                        {s.id.slice(0, 8)}...
                      </span>
                    </td>
                    <td className="py-3.5 px-4 font-mono text-harbor-500">{s.customer_id.slice(0, 8)}...</td>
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
                      <Badge variant={s.status === 'DELIVERED' || s.status === 'BOOKED' ? 'success' : s.status === 'CANCELLED' ? 'danger' : 'slate'}>
                        {s.status}
                      </Badge>
                    </td>
                    <td className="py-3.5 px-4 text-right space-x-1.5 whitespace-nowrap">
                      {s.status === 'BOOKED' && (
                        <Button
                          size="sm"
                          variant="primary"
                          loading={updatingId === s.id}
                          onClick={() => handleTransition(s.id, 'IN_TRANSIT')}
                        >
                          <Truck className="w-3 h-3 mr-1" />
                          Dispatch
                        </Button>
                      )}
                      {s.status === 'IN_TRANSIT' && (
                        <Button
                          size="sm"
                          variant="primary"
                          loading={updatingId === s.id}
                          onClick={() => handleTransition(s.id, 'DELIVERED')}
                        >
                          <CheckCircle2 className="w-3 h-3 mr-1" />
                          Deliver
                        </Button>
                      )}
                      {(s.status === 'PENDING' || s.status === 'QUOTED' || s.status === 'BOOKED') && (
                        <Button
                          size="sm"
                          variant="danger"
                          loading={updatingId === s.id}
                          onClick={() => handleTransition(s.id, 'CANCELLED')}
                        >
                          <XCircle className="w-3 h-3 mr-1" />
                          Cancel
                        </Button>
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

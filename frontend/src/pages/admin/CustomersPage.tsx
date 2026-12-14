import React, { useEffect, useState } from 'react';
import api from '../../services/api';
import { Card } from '../../components/common/Card';
import { Button } from '../../components/common/Button';
import { Badge } from '../../components/common/Badge';
import { User } from '../../types';
import { Users, Shield, UserX, UserCheck, Anchor } from 'lucide-react';

export const CustomersPage: React.FC = () => {
  const [customers, setCustomers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [togglingId, setTogglingId] = useState<string | null>(null);

  const fetchCustomers = async () => {
    try {
      const res = await api.get('/admin/customers');
      setCustomers(res.data);
    } catch (err) {
      console.error('Failed to load customers', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchCustomers();
  }, []);

  const handleToggleStatus = async (customer: User) => {
    setTogglingId(customer.id);
    try {
      await api.put(`/admin/customers/${customer.id}/status?is_active=${!customer.is_active}`);
      await fetchCustomers();
    } catch (err) {
      console.error('Failed to update status', err);
    } finally {
      setTogglingId(null);
    }
  };

  return (
    <div className="space-y-6 font-sans">
      <div className="border-b border-stonegrey-300 pb-5">
        <div className="flex items-center space-x-2 text-brass-700 text-xs font-mono font-bold uppercase tracking-widest mb-1">
          <Anchor className="w-3.5 h-3.5 text-brass-600" />
          <span>ENTERPRISE CLIENT DIRECTORY</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-harbor-900 tracking-tight">
          Commercial Shippers Registry
        </h1>
        <p className="text-xs text-harbor-500 mt-1 font-mono">
          Corporate shipper identities, commercial credentials, and platform access authorization.
        </p>
      </div>

      <Card>
        {loading ? (
          <div className="py-12 text-center text-harbor-400 text-xs font-mono">Loading customer directory...</div>
        ) : customers.length === 0 ? (
          <div className="py-12 text-center text-harbor-500 text-xs font-mono">No registered customers found.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-stonegrey-200 text-xs">
              <thead className="bg-paper-100 text-harbor-700 font-mono uppercase tracking-wider text-[11px]">
                <tr>
                  <th className="py-3 px-4 text-left">Shipper Identity</th>
                  <th className="py-3 px-4 text-left">Enterprise Name</th>
                  <th className="py-3 px-4 text-left">Official Email</th>
                  <th className="py-3 px-4 text-left">Country</th>
                  <th className="py-3 px-4 text-center">Status</th>
                  <th className="py-3 px-4 text-right">Registered</th>
                  <th className="py-3 px-4 text-right">Authorization</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-stonegrey-100 font-medium text-harbor-800">
                {customers.map((c) => (
                  <tr key={c.id} className="hover:bg-paper-50/80 transition-colors">
                    <td className="py-3.5 px-4 font-bold text-harbor-900">{c.full_name}</td>
                    <td className="py-3.5 px-4 text-harbor-600 font-mono">{c.company_name || 'N/A'}</td>
                    <td className="py-3.5 px-4 font-mono text-harbor-600">{c.email}</td>
                    <td className="py-3.5 px-4 text-harbor-600">{c.country || '-'}</td>
                    <td className="py-3.5 px-4 text-center">
                      <Badge variant={c.is_active ? 'success' : 'danger'}>
                        {c.is_active ? 'Active' : 'Suspended'}
                      </Badge>
                    </td>
                    <td className="py-3.5 px-4 text-right text-harbor-500 font-mono">
                      {new Date(c.created_at).toLocaleDateString()}
                    </td>
                    <td className="py-3.5 px-4 text-right">
                      <Button
                        size="sm"
                        variant={c.is_active ? 'danger' : 'brass'}
                        loading={togglingId === c.id}
                        onClick={() => handleToggleStatus(c)}
                        className="font-bold uppercase tracking-wider text-[10px]"
                      >
                        {c.is_active ? (
                          <span className="flex items-center space-x-1">
                            <UserX className="w-3.5 h-3.5" />
                            <span>Suspend</span>
                          </span>
                        ) : (
                          <span className="flex items-center space-x-1">
                            <UserCheck className="w-3.5 h-3.5" />
                            <span>Activate</span>
                          </span>
                        )}
                      </Button>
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

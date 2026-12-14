import React, { useEffect, useState } from 'react';
import api from '../../services/api';
import { Card } from '../../components/common/Card';
import { Badge } from '../../components/common/Badge';
import { AuditLog } from '../../types';
import { History, ShieldCheck, Activity, Anchor } from 'lucide-react';

export const AuditLogsPage: React.FC = () => {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchAuditLogs = async () => {
      try {
        const res = await api.get('/admin/audit-logs');
        setLogs(res.data);
      } catch (err) {
        console.error('Failed to load audit logs', err);
      } finally {
        setLoading(false);
      }
    };
    fetchAuditLogs();
  }, []);

  return (
    <div className="space-y-6 font-sans">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-stonegrey-300 pb-5">
        <div>
          <div className="flex items-center space-x-2 text-brass-700 text-xs font-mono font-bold uppercase tracking-widest mb-1">
            <Anchor className="w-3.5 h-3.5 text-brass-600" />
            <span>REGULATORY LOGISTICS AUDIT TRAIL</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-harbor-900 tracking-tight">
            Compliance & System Audit Logs
          </h1>
          <p className="text-xs text-harbor-500 mt-1 font-mono">
            Immutable regulatory audit trail of broker events, security logins, route evaluations, and quotation releases.
          </p>
        </div>
        <div className="flex items-center space-x-1.5 text-xs text-seagreen-800 bg-seagreen-50 px-3 py-1.5 rounded-lg border border-seagreen-300 font-mono">
          <ShieldCheck className="w-4 h-4 text-seagreen-600" />
          <span>Audit Logging Active (ISO/BIMCO)</span>
        </div>
      </div>

      <Card>
        {loading ? (
          <div className="py-12 text-center text-harbor-400 text-xs font-mono">Loading audit trail...</div>
        ) : logs.length === 0 ? (
          <div className="py-12 text-center text-harbor-500 text-xs font-mono">No audit logs recorded yet.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-stonegrey-200 text-xs">
              <thead className="bg-paper-100 text-harbor-700 font-mono uppercase tracking-wider text-[11px]">
                <tr>
                  <th className="py-3 px-4 text-left">Timestamp</th>
                  <th className="py-3 px-4 text-left">Action Event</th>
                  <th className="py-3 px-4 text-left">Resource Type</th>
                  <th className="py-3 px-4 text-left">Resource ID</th>
                  <th className="py-3 px-4 text-left">User / Actor</th>
                  <th className="py-3 px-4 text-left">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-stonegrey-100 font-medium text-harbor-800">
                {logs.map((log) => (
                  <tr key={log.id} className="hover:bg-paper-50/80 transition-colors">
                    <td className="py-3 px-4 font-mono text-harbor-500 whitespace-nowrap">
                      {new Date(log.created_at).toLocaleString()}
                    </td>
                    <td className="py-3 px-4">
                      <span className="font-mono font-bold text-brass-800 bg-brass-50 px-2 py-0.5 rounded border border-brass-300 text-[11px]">
                        {log.action}
                      </span>
                    </td>
                    <td className="py-3 px-4 font-mono text-harbor-600">{log.resource_type}</td>
                    <td className="py-3 px-4 font-mono text-harbor-500">
                      {log.resource_id ? `${log.resource_id.slice(0, 8)}...` : '-'}
                    </td>
                    <td className="py-3 px-4 font-mono text-harbor-700">
                      {log.user_email || log.user_id || 'System'}
                    </td>
                    <td className="py-3 px-4 font-mono text-[11px] text-harbor-500 max-w-xs truncate">
                      {log.details || '-'}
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

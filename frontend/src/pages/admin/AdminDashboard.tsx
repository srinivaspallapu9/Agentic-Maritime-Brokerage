import React, { useCallback, useEffect, useState } from 'react';
import api from '../../services/api';
import { Card } from '../../components/common/Card';
import { Button } from '../../components/common/Button';
import { AdminMetrics, AuditLog } from '../../types';
import { useCountUp } from '../../hooks/useCountUp';
import {
  Users,
  Boxes,
  DollarSign,
  Database,
  Activity,
  Calendar,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
  Cell,
  LabelList,
} from 'recharts';

function MetricCounter({ value }: { value: number }) {
  const count = useCountUp(value, 600);
  return <span>{count.toLocaleString()}</span>;
}

const SHIPMENT_STATUS_ORDER = ['PENDING', 'QUOTED', 'BOOKED', 'IN_TRANSIT', 'DELIVERED', 'CANCELLED'];
const SHIPMENT_STATUS_COLORS: Record<string, string> = {
  PENDING: '#B18A58',
  QUOTED: '#527C78',
  BOOKED: '#243746',
  IN_TRANSIT: '#3B6E8C',
  DELIVERED: '#2E6B4E',
  CANCELLED: '#B5473C',
};

const QUOTATION_STATUS_ORDER = ['GENERATED', 'ACCEPTED', 'REJECTED', 'EXPIRED'];
const QUOTATION_STATUS_COLORS: Record<string, string> = {
  GENERATED: '#B18A58',
  ACCEPTED: '#527C78',
  REJECTED: '#B5473C',
  EXPIRED: '#837F75',
};

export const AdminDashboard: React.FC = () => {
  const [metrics, setMetrics] = useState<AdminMetrics | null>(null);
  const [recentLogs, setRecentLogs] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [dashboardError, setDashboardError] = useState<string | null>(null);
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');

  const fetchDashboardData = useCallback(async (fromDate: string, toDate: string) => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (fromDate) params.set('date_from', `${fromDate}T00:00:00Z`);
      if (toDate) params.set('date_to', `${toDate}T23:59:59Z`);
      const qs = params.toString() ? `?${params.toString()}` : '';

      const [metricRes, logsRes] = await Promise.all([
        api.get(`/admin/dashboard${qs}`),
        api.get('/admin/audit-logs?limit=5'),
      ]);
      setMetrics(metricRes.data);
      setRecentLogs(logsRes.data || []);
      setDashboardError(null);
    } catch (err) {
      console.error('Failed to load admin metrics', err);
      setDashboardError('Dashboard data could not be loaded. Check the connection and try again.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => { void fetchDashboardData('', ''); }, 0);
    return () => window.clearTimeout(timer);
  }, [fetchDashboardData]);

  const shipmentBreakdown = metrics?.shipment_breakdown || {};
  const shipmentChartData = SHIPMENT_STATUS_ORDER.map((status) => ({
    status,
    count: shipmentBreakdown[status] ?? 0,
  }));

  const quotationBreakdown = metrics?.quotation_breakdown || {};
  const quotationChartData = QUOTATION_STATUS_ORDER.map((status) => ({
    status,
    count: quotationBreakdown[status] ?? 0,
  }));

  return (
    <div className="space-y-6 font-sans">
      {/* Masthead Header + Date Filter */}
      <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-4 border-b border-stonegrey-300 pb-5">
        <div>
          <div className="flex items-center space-x-2 text-brass-700 text-xs font-mono font-bold uppercase tracking-widest mb-1">
            <Activity className="w-3.5 h-3.5 text-brass-600" />
            <span>BROKERAGE EXECUTIVE CONTROL DECK</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-harbor-900 tracking-tight">
            Maritime Operations & Intelligence Overview
          </h1>
          <p className="text-xs text-harbor-500 mt-1 font-mono">
            Live PostgreSQL shipment lifecycle, separate quotation pipeline, and USD financial ledger.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs font-mono">
          <div className="flex items-center space-x-1.5 bg-white border border-stonegrey-300 rounded-lg px-2.5 py-1.5">
            <Calendar className="w-3.5 h-3.5 text-harbor-500" />
            <input
              type="date"
              aria-label="Filter from date"
              value={dateFrom}
              onChange={(e) => setDateFrom(e.target.value)}
              className="text-xs text-harbor-800 bg-transparent focus:outline-none"
            />
            <span className="text-harbor-400">to</span>
            <input
              type="date"
              aria-label="Filter to date"
              value={dateTo}
              onChange={(e) => setDateTo(e.target.value)}
              className="text-xs text-harbor-800 bg-transparent focus:outline-none"
            />
          </div>
          <Button size="sm" variant="primary" onClick={() => fetchDashboardData(dateFrom, dateTo)}>
            Apply
          </Button>
          {(dateFrom || dateTo) && (
            <Button
              size="sm"
              variant="secondary"
              onClick={() => {
                setDateFrom('');
                setDateTo('');
                void fetchDashboardData('', '');
              }}
            >
              Reset
            </Button>
          )}
        </div>
      </div>

      {dashboardError && (
        <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          {dashboardError}
          <Button size="sm" variant="secondary" className="ml-3" onClick={() => fetchDashboardData(dateFrom, dateTo)}>
            Retry
          </Button>
        </div>
      )}

      {/* Top KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="p-4 border-stonegrey-300 bg-white shadow-sm">
          <div className="flex items-center justify-between">
            <div>
              <div className="text-[11px] font-bold text-harbor-500 uppercase tracking-wider font-mono">
                Registered Shippers
              </div>
              <div className="text-2xl font-black text-harbor-900 mt-1 font-sans">
                {loading ? '...' : <MetricCounter value={metrics?.total_customers || 0} />}
              </div>
              <div className="text-[10px] text-harbor-400 font-mono mt-0.5">Commercial Accounts</div>
            </div>
            <div className="p-3 bg-paper-100 text-harbor-800 rounded-xl border border-stonegrey-200">
              <Users className="w-5 h-5 text-harbor-700" />
            </div>
          </div>
        </Card>

        <Card className="p-4 border-stonegrey-300 bg-white shadow-sm">
          <div className="flex items-center justify-between">
            <div>
              <div className="text-[11px] font-bold text-harbor-500 uppercase tracking-wider font-mono">
                Cargo Demands
              </div>
              <div className="text-2xl font-black text-harbor-900 mt-1 font-sans">
                {loading ? '...' : <MetricCounter value={metrics?.total_shipments || 0} />}
              </div>
              <div className="text-[10px] text-harbor-400 font-mono mt-0.5">Shipment Requests</div>
            </div>
            <div className="p-3 bg-paper-100 text-harbor-800 rounded-xl border border-stonegrey-200">
              <Boxes className="w-5 h-5 text-seagreen-600" />
            </div>
          </div>
        </Card>

        <Card className="p-4 border-stonegrey-300 bg-white shadow-sm">
          <div className="flex items-center justify-between">
            <div>
              <div className="text-[11px] font-bold text-harbor-500 uppercase tracking-wider font-mono">
                Quoted Freight Pipeline
              </div>
              <div className="text-2xl font-black text-seagreen-700 mt-1 font-sans">
                ${metrics?.total_quoted_revenue_usd?.toLocaleString('en-US', { minimumFractionDigits: 2 }) || '0.00'}
              </div>
              <div className="text-[10px] text-harbor-400 font-mono mt-0.5">{metrics?.total_quotations || 0} Total Quotations (USD)</div>
            </div>
            <div className="p-3 bg-paper-100 text-harbor-800 rounded-xl border border-stonegrey-200">
              <DollarSign className="w-5 h-5 text-brass-600" />
            </div>
          </div>
        </Card>

        <Card className="p-4 border-stonegrey-300 bg-white shadow-sm">
          <div className="flex items-center justify-between">
            <div>
              <div className="text-[11px] font-bold text-harbor-500 uppercase tracking-wider font-mono">
                Active Dataset & Pricing
              </div>
              <div className="text-xl font-black text-harbor-900 mt-1 font-mono">
                {metrics?.active_dataset_version || 'None'} ({metrics?.active_routes_count || 0})
              </div>
              <div className="text-[10px] text-harbor-500 font-mono mt-0.5">
                {metrics?.verified_pricing_records_count ?? 0} Verified &bull; {metrics?.estimated_pricing_records_count ?? 0} Est.
              </div>
            </div>
            <div className="p-3 bg-paper-100 text-harbor-800 rounded-xl border border-stonegrey-200">
              <Database className="w-5 h-5 text-harbor-700" />
            </div>
          </div>
        </Card>
      </div>

      {/* Module 2 Cost & Profit Financial Analytics Row (USD) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="p-4 border-stonegrey-300 bg-white shadow-sm">
          <div className="text-[11px] font-bold text-harbor-500 uppercase tracking-wider font-mono">
            Modeled Operating Costs
          </div>
          <div className="text-xl font-black text-harbor-900 mt-1 font-mono">
            ${(metrics?.total_operating_cost_usd || 0).toLocaleString('en-US', { minimumFractionDigits: 2 })}
          </div>
          <div className="text-[10px] text-harbor-400 font-mono mt-0.5">Cumulative USD Cost Base</div>
        </Card>

        <Card className="p-4 border-stonegrey-300 bg-white shadow-sm">
          <div className="text-[11px] font-bold text-harbor-500 uppercase tracking-wider font-mono">
            Expected Brokerage Profit
          </div>
          <div className="text-xl font-black text-brass-700 mt-1 font-mono">
            ${(metrics?.total_expected_profit_usd || 0).toLocaleString('en-US', { minimumFractionDigits: 2 })}
          </div>
          <div className="text-[10px] text-harbor-400 font-mono mt-0.5">Selling Price Minus Cost</div>
        </Card>

        <Card className="p-4 border-stonegrey-300 bg-white shadow-sm">
          <div className="text-[11px] font-bold text-harbor-500 uppercase tracking-wider font-mono">
            Average Achieved Margin
          </div>
          <div className="text-xl font-black text-seagreen-700 mt-1 font-mono">
            {(metrics?.average_margin_percent || 0).toFixed(2)}%
          </div>
          <div className="text-[10px] text-harbor-400 font-mono mt-0.5">
            Policy Floor: {metrics?.min_margin_policy_percent ?? 5}% &bull; Ceiling: {metrics?.max_margin_policy_percent ?? 'None'}%
          </div>
        </Card>

        <Card className="p-4 border-stonegrey-300 bg-white shadow-sm">
          <div className="text-[11px] font-bold text-harbor-500 uppercase tracking-wider font-mono">
            Active Pricing Matrix
          </div>
          <div className="text-xl font-black text-harbor-900 mt-1 font-mono">
            {metrics?.active_pricing_records_count ?? 0} / {metrics?.active_routes_count ?? 0}
          </div>
          <div className="text-[10px] text-harbor-400 font-mono mt-0.5">
            Requires Review: {metrics?.records_requiring_review_count ?? 0}
          </div>
        </Card>
      </div>

      {/* Separated Pipelines Grid: Shipment Pipeline & Quotation Pipeline */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* 1. Shipment Pipeline by Status */}
        <Card title="Shipment Pipeline" subtitle="PostgreSQL shipment request counts strictly separated by operational lifecycle">
          <div className="grid grid-cols-3 sm:grid-cols-6 gap-2 mb-4 text-center font-mono">
            {SHIPMENT_STATUS_ORDER.map((st) => (
              <div key={st} className="p-2 bg-paper-50 border border-stonegrey-200 rounded-lg">
                <div className="text-[9px] text-harbor-500 truncate">{st}</div>
                <div className="text-sm font-bold text-harbor-900">{shipmentBreakdown[st] ?? 0}</div>
              </div>
            ))}
          </div>
          <div className="h-64" data-testid="shipment-pipeline-chart">
            {loading ? (
              <div role="status" className="h-full flex items-center justify-center text-xs text-harbor-400 font-mono">Loading shipment counts...</div>
            ) : dashboardError ? (
              <div className="h-full flex items-center justify-center text-xs text-rose-700 font-mono">Shipment pipeline unavailable.</div>
            ) : metrics?.total_shipments === 0 ? (
              <div className="h-full flex items-center justify-center text-xs text-harbor-400 font-mono">
                No active shipment records to display.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={shipmentChartData} margin={{ top: 20, right: 16, left: -12, bottom: 16 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#EAE8E3" />
                  <XAxis
                    dataKey="status"
                    interval={0}
                    tick={{ fontSize: 10, fill: '#243746', fontFamily: 'JetBrains Mono' }}
                    tickMargin={10}
                  />
                  <YAxis tick={{ fontSize: 11, fill: '#4A6B82', fontFamily: 'JetBrains Mono' }} allowDecimals={false} />
                  <Tooltip
                    formatter={(value) => `${value} shipment(s)`}
                    labelFormatter={(label) => String(label)}
                    contentStyle={{
                      backgroundColor: '#243746',
                      borderColor: '#324B5D',
                      borderRadius: '8px',
                      color: '#F4F2EC',
                      fontSize: '12px',
                      fontFamily: 'JetBrains Mono',
                    }}
                  />
                  <Bar dataKey="count" radius={[4, 4, 0, 0]} maxBarSize={56}>
                    {shipmentChartData.map((entry) => (
                      <Cell key={entry.status} fill={SHIPMENT_STATUS_COLORS[entry.status] || '#527C78'} />
                    ))}
                    <LabelList dataKey="count" position="top" style={{ fill: '#243746', fontSize: 11, fontFamily: 'JetBrains Mono', fontWeight: 700 }} />
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </Card>

        {/* 2. Quotation Pipeline by Status */}
        <Card title="Quotation Pipeline" subtitle="Commercial quotation lifecycle counts (never merged with shipments)">
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 mb-4 text-center font-mono">
            {QUOTATION_STATUS_ORDER.map((st) => (
              <div key={st} className="p-2 bg-paper-50 border border-stonegrey-200 rounded-lg">
                <div className="text-[9px] text-harbor-500">{st}</div>
                <div className="text-sm font-bold text-harbor-900">{quotationBreakdown[st] ?? 0}</div>
              </div>
            ))}
          </div>
          <div className="h-64" data-testid="quotation-pipeline-chart">
            {loading ? (
              <div role="status" className="h-full flex items-center justify-center text-xs text-harbor-400 font-mono">Loading quotation counts...</div>
            ) : dashboardError ? (
              <div className="h-full flex items-center justify-center text-xs text-rose-700 font-mono">Quotation pipeline unavailable.</div>
            ) : metrics?.total_quotations === 0 ? (
              <div className="h-full flex items-center justify-center text-xs text-harbor-400 font-mono">
                No quotations recorded yet.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={quotationChartData} margin={{ top: 20, right: 16, left: -12, bottom: 16 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#EAE8E3" />
                  <XAxis
                    dataKey="status"
                    interval={0}
                    tick={{ fontSize: 10, fill: '#243746', fontFamily: 'JetBrains Mono' }}
                    tickMargin={10}
                  />
                  <YAxis tick={{ fontSize: 11, fill: '#4A6B82', fontFamily: 'JetBrains Mono' }} allowDecimals={false} />
                  <Tooltip
                    formatter={(value) => `${value} quotation(s)`}
                    labelFormatter={(label) => String(label)}
                    contentStyle={{
                      backgroundColor: '#243746',
                      borderColor: '#324B5D',
                      borderRadius: '8px',
                      color: '#F4F2EC',
                      fontSize: '12px',
                      fontFamily: 'JetBrains Mono',
                    }}
                  />
                  <Bar dataKey="count" radius={[4, 4, 0, 0]} maxBarSize={56}>
                    {quotationChartData.map((entry) => (
                      <Cell key={entry.status} fill={QUOTATION_STATUS_COLORS[entry.status] || '#B18A58'} />
                    ))}
                    <LabelList dataKey="count" position="top" style={{ fill: '#243746', fontSize: 11, fontFamily: 'JetBrains Mono', fontWeight: 700 }} />
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </Card>
      </div>

      {/* Recent Operational Activity / Audit Logs */}
      <Card
        title="Recent Operational Activity"
        subtitle="Real-time compliance audit trail of broker events and user actions"
      >
        {recentLogs.length === 0 ? (
          <div className="py-8 text-center text-xs text-harbor-400 font-mono">
            No recent activity logged yet.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-stonegrey-200 text-xs font-sans">
              <thead className="bg-paper-100 text-harbor-700 font-mono uppercase tracking-wider text-[11px]">
                <tr>
                  <th className="py-2.5 px-4 text-left">Timestamp</th>
                  <th className="py-2.5 px-4 text-left">Action Event</th>
                  <th className="py-2.5 px-4 text-left">Resource Entity</th>
                  <th className="py-2.5 px-4 text-left">Actor / Email</th>
                  <th className="py-2.5 px-4 text-left">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-stonegrey-100 font-medium text-harbor-800">
                {recentLogs.map((log) => (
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
                    <td className="py-3 px-4 font-mono text-harbor-700">{log.user_email || 'System'}</td>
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

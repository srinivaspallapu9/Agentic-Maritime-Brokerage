import React, { useEffect, useState } from 'react';
import api from '../../services/api';
import { Card } from '../../components/common/Card';
import { Button } from '../../components/common/Button';
import { Badge } from '../../components/common/Badge';
import { AdminQuotationBreakdown } from '../../types';
import { Download, Anchor, Eye, X, Lock } from 'lucide-react';

export const AdminQuotationsPage: React.FC = () => {
  const [quotations, setQuotations] = useState<AdminQuotationBreakdown[]>([]);
  const [loading, setLoading] = useState(true);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);
  const [selectedBreakdown, setSelectedBreakdown] = useState<AdminQuotationBreakdown | null>(null);
  const [loadingBreakdown, setLoadingBreakdown] = useState(false);

  useEffect(() => {
    const fetchQuotations = async () => {
      try {
        const res = await api.get('/admin/quotations');
        setQuotations(res.data);
      } catch (err) {
        console.error('Failed to load admin quotations', err);
      } finally {
        setLoading(false);
      }
    };
    fetchQuotations();
  }, []);

  const handleInspectBreakdown = async (quoteId: string) => {
    setLoadingBreakdown(true);
    try {
      const res = await api.get(`/admin/quotations/${quoteId}/financial-breakdown`);
      setSelectedBreakdown(res.data);
    } catch (err) {
      console.error('Failed to load financial breakdown', err);
    } finally {
      setLoadingBreakdown(false);
    }
  };

  const handleDownloadPdf = async (quote: AdminQuotationBreakdown) => {
    setDownloadingId(quote.id);
    try {
      const response = await api.get(`/quotations/${quote.id}/pdf`, {
        responseType: 'blob',
      });
      const url = window.URL.createObjectURL(new Blob([response.data], { type: 'application/pdf' }));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `FreightQuote_${quote.quote_number}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.parentNode?.removeChild(link);
    } catch (err) {
      console.error('Failed to download PDF', err);
    } finally {
      setDownloadingId(null);
    }
  };

  return (
    <div className="space-y-6 font-sans">
      <div className="border-b border-stonegrey-300 pb-5">
        <div className="flex items-center space-x-2 text-brass-700 text-xs font-mono font-bold uppercase tracking-widest mb-1">
          <Anchor className="w-3.5 h-3.5 text-brass-600" />
          <span>OFFICIAL COMMERCIAL TARIFF & FINANCIAL LEDGER (USD)</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-harbor-900 tracking-tight">
          Brokerage Quotations & Financial Breakdown
        </h1>
        <p className="text-xs text-harbor-500 mt-1 font-mono">
          Internal USD operating costs, target margins, brokerage profits, and customer display currency snapshots.
        </p>
      </div>

      {selectedBreakdown && (
        <Card
          title={`Internal Financial Breakdown: ${selectedBreakdown.quote_number}`}
          subtitle={`Route ${selectedBreakdown.selected_route_id} (${selectedBreakdown.origin || '-'} -> ${selectedBreakdown.destination || '-'}) • Customer: ${selectedBreakdown.customer_email || selectedBreakdown.customer_id}`}
          action={
            <Button size="sm" variant="secondary" onClick={() => setSelectedBreakdown(null)}>
              <X className="w-3.5 h-3.5 mr-1" />
              Close
            </Button>
          }
        >
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs font-mono">
            <div className="p-4 bg-paper-50 rounded-xl border border-stonegrey-200 space-y-2">
              <div className="text-[10px] font-bold text-harbor-500 uppercase tracking-wider">Pricing Intelligence Agent (USD)</div>
              <div className="flex justify-between">
                <span>Pricing Record:</span>
                <span className="font-bold text-harbor-900">{selectedBreakdown.pricing_record_id || 'Legacy (Module 1)'}</span>
              </div>
              <div className="flex justify-between">
                <span>Base Freight / Unit:</span>
                <span>${selectedBreakdown.base_freight_usd.toLocaleString('en-US', { minimumFractionDigits: 2 })}</span>
              </div>
              <div className="flex justify-between">
                <span>Fuel / Port / Risk:</span>
                <span>
                  ${selectedBreakdown.fuel_surcharge_usd ?? 0} / ${selectedBreakdown.port_charge_usd ?? 0} / ${selectedBreakdown.risk_surcharge_usd ?? 0}
                </span>
              </div>
              <div className="flex justify-between">
                <span>Demand Factor:</span>
                <span>{selectedBreakdown.demand_factor !== null && selectedBreakdown.demand_factor !== undefined ? `${selectedBreakdown.demand_factor}x` : 'N/A'}</span>
              </div>
              <div className="flex justify-between pt-2 border-t border-stonegrey-200 font-bold text-harbor-900">
                <span>Adjusted Operating Cost:</span>
                <span>
                  {selectedBreakdown.operating_cost_usd !== null && selectedBreakdown.operating_cost_usd !== undefined
                    ? `$${selectedBreakdown.operating_cost_usd.toLocaleString('en-US', { minimumFractionDigits: 2 })}`
                    : 'N/A'}
                </span>
              </div>
            </div>

            <div className="p-4 bg-paper-50 rounded-xl border border-stonegrey-200 space-y-2">
              <div className="text-[10px] font-bold text-harbor-500 uppercase tracking-wider">Margin Optimization Agent (USD)</div>
              <div className="flex justify-between">
                <span>Target Margin:</span>
                <span className="font-bold">{selectedBreakdown.target_margin_percent ?? 'N/A'}%</span>
              </div>
              <div className="flex justify-between">
                <span>Actual Achieved Margin:</span>
                <span className="font-bold text-seagreen-700">{selectedBreakdown.actual_margin_percent ?? 'N/A'}%</span>
              </div>
              <div className="flex justify-between">
                <span>Expected Profit (USD):</span>
                <span className="font-bold text-brass-800">
                  {selectedBreakdown.expected_profit_usd !== null && selectedBreakdown.expected_profit_usd !== undefined
                    ? `$${selectedBreakdown.expected_profit_usd.toLocaleString('en-US', { minimumFractionDigits: 2 })}`
                    : 'N/A'}
                </span>
              </div>
              <div className="flex justify-between pt-2 border-t border-stonegrey-200 font-bold text-harbor-950">
                <span>Selling Price (USD):</span>
                <span>${(selectedBreakdown.selling_price_usd ?? selectedBreakdown.estimated_total_usd).toLocaleString('en-US', { minimumFractionDigits: 2 })}</span>
              </div>
              <div className="text-[11px] text-harbor-600 pt-1">
                Weight Validation: {selectedBreakdown.weight_validation_status || 'Standard'}
              </div>
            </div>

            <div className="p-4 bg-paper-50 rounded-xl border border-stonegrey-200 space-y-2">
              <div className="text-[10px] font-bold text-harbor-500 uppercase tracking-wider">Currency Conversion Snapshot</div>
              <div className="flex justify-between">
                <span>Display Currency:</span>
                <span className="font-bold">{selectedBreakdown.display_currency}</span>
              </div>
              <div className="flex justify-between">
                <span>FX Data Status:</span>
                <span className="font-bold text-harbor-900">{selectedBreakdown.fx_data_status || 'USD_BASE'}</span>
              </div>
              <div className="flex justify-between">
                <span>FX Rate (1 USD):</span>
                <span>{selectedBreakdown.exchange_rate ?? 1}</span>
              </div>
              <div className="flex justify-between">
                <span>Converted Customer Total:</span>
                <span className="font-bold text-seagreen-700">
                  {selectedBreakdown.display_currency}{' '}
                  {(selectedBreakdown.converted_amount ?? selectedBreakdown.estimated_total_usd).toLocaleString('en-US', { minimumFractionDigits: 2 })}
                </span>
              </div>
              <div className="text-[11px] text-harbor-500">
                Source: {selectedBreakdown.exchange_rate_source || 'USD Base'}
              </div>
              <div className="text-[11px] text-harbor-500">
                FX Timestamp: {selectedBreakdown.exchange_rate_timestamp ? new Date(selectedBreakdown.exchange_rate_timestamp).toLocaleString() : 'N/A'}
              </div>
              <div className="text-[11px] text-harbor-500">
                Snapshot Locked: {selectedBreakdown.is_snapshot_locked ? 'Yes (Accepted)' : 'Generated / Open'}
              </div>
            </div>
          </div>
          {selectedBreakdown.pricing_explanation && (
            <div className="mt-4 p-3 bg-paper-100 border border-stonegrey-200 rounded-lg text-xs font-mono text-harbor-700">
              {selectedBreakdown.pricing_explanation}
            </div>
          )}
        </Card>
      )}

      <Card>
        {loading ? (
          <div className="py-12 text-center text-harbor-400 text-xs font-mono">Loading all quotations...</div>
        ) : quotations.length === 0 ? (
          <div className="py-12 text-center text-harbor-500 text-xs font-mono">No quotations recorded yet.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-stonegrey-200 text-xs">
              <thead className="bg-paper-100 text-harbor-700 font-mono uppercase tracking-wider text-[11px]">
                <tr>
                  <th className="py-3 px-3 text-left">Quote #</th>
                  <th className="py-3 px-3 text-left">Route / Qty</th>
                  <th className="py-3 px-3 text-right">Operating Cost</th>
                  <th className="py-3 px-3 text-center">Margin</th>
                  <th className="py-3 px-3 text-right">Profit (USD)</th>
                  <th className="py-3 px-3 text-right">Selling Price (USD)</th>
                  <th className="py-3 px-3 text-right">Customer Display</th>
                  <th className="py-3 px-3 text-center">Status</th>
                  <th className="py-3 px-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-stonegrey-100 font-medium text-harbor-800">
                {quotations.map((q) => (
                  <tr key={q.id} className="hover:bg-paper-50/80 transition-colors">
                    <td className="py-3 px-3 font-mono font-bold text-brass-800 whitespace-nowrap">
                      <span className="bg-paper-100 px-2 py-0.5 rounded border border-stonegrey-300">
                        {q.quote_number}
                      </span>
                      {q.is_snapshot_locked && <Lock className="w-3 h-3 inline ml-1 text-seagreen-700" />}
                    </td>
                    <td className="py-3 px-3 font-mono">
                      <span className="font-semibold">{q.selected_route_id}</span> ({q.container_quantity} TEU)
                    </td>
                    <td className="py-3 px-3 text-right font-mono">
                      {q.operating_cost_usd !== null && q.operating_cost_usd !== undefined
                        ? `$${q.operating_cost_usd.toLocaleString('en-US', { minimumFractionDigits: 2 })}`
                        : '-'}
                    </td>
                    <td className="py-3 px-3 text-center font-mono">
                      {q.actual_margin_percent !== null && q.actual_margin_percent !== undefined
                        ? `${q.actual_margin_percent.toFixed(2)}%`
                        : '-'}
                    </td>
                    <td className="py-3 px-3 text-right font-mono font-semibold text-brass-800">
                      {q.expected_profit_usd !== null && q.expected_profit_usd !== undefined
                        ? `$${q.expected_profit_usd.toLocaleString('en-US', { minimumFractionDigits: 2 })}`
                        : '-'}
                    </td>
                    <td className="py-3 px-3 text-right font-mono font-bold text-harbor-950">
                      ${(q.selling_price_usd ?? q.estimated_total_usd).toLocaleString('en-US', { minimumFractionDigits: 2 })}
                    </td>
                    <td className="py-3 px-3 text-right font-mono text-seagreen-700">
                      {q.display_currency}{' '}
                      {(q.converted_amount ?? q.estimated_total_usd).toLocaleString('en-US', { minimumFractionDigits: 2 })}
                    </td>
                    <td className="py-3 px-3 text-center">
                      <Badge variant="success">{q.status}</Badge>
                    </td>
                    <td className="py-3 px-3 text-right space-x-1.5 whitespace-nowrap">
                      <Button
                        size="sm"
                        variant="primary"
                        loading={loadingBreakdown}
                        onClick={() => handleInspectBreakdown(q.id)}
                      >
                        <Eye className="w-3.5 h-3.5 mr-1" />
                        Breakdown
                      </Button>
                      <Button
                        size="sm"
                        variant="secondary"
                        loading={downloadingId === q.id}
                        onClick={() => handleDownloadPdf(q)}
                      >
                        <Download className="w-3.5 h-3.5 mr-1" />
                        PDF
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

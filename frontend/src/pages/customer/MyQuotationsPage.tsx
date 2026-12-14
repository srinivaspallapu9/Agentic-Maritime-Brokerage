import React, { useCallback, useEffect, useState } from 'react';
import api from '../../services/api';
import { Card } from '../../components/common/Card';
import { Button } from '../../components/common/Button';
import { Badge } from '../../components/common/Badge';
import { Quotation } from '../../types';
import { FileText, Download, Anchor, CheckCircle2 } from 'lucide-react';

export const MyQuotationsPage: React.FC = () => {
  const [quotations, setQuotations] = useState<Quotation[]>([]);
  const [loading, setLoading] = useState(true);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);
  const [acceptingId, setAcceptingId] = useState<string | null>(null);

  const fetchQuotes = useCallback(async () => {
    try {
      const res = await api.get('/customer/quotations');
      setQuotations(res.data);
    } catch (err) {
      console.error('Failed to load quotations', err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => { void fetchQuotes(); }, 0);
    return () => window.clearTimeout(timer);
  }, [fetchQuotes]);

  const handleAcceptQuote = async (quote: Quotation) => {
    setAcceptingId(quote.id);
    try {
      await api.post(`/customer/quotations/${quote.id}/accept`);
      await fetchQuotes();
    } catch (err) {
      console.error('Failed to accept quotation', err);
    } finally {
      setAcceptingId(null);
    }
  };

  const handleRejectQuote = async (quote: Quotation) => {
    setAcceptingId(quote.id);
    try {
      await api.post(`/customer/quotations/${quote.id}/reject`);
      await fetchQuotes();
    } catch (err) {
      console.error('Failed to reject quotation', err);
    } finally {
      setAcceptingId(null);
    }
  };

  const handleDownloadPdf = async (quote: Quotation) => {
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
      console.error('Failed to download quotation PDF', err);
    } finally {
      setDownloadingId(null);
    }
  };

  return (
    <div className="space-y-6 font-sans">
      <div className="border-b border-stonegrey-300 pb-5">
        <div className="flex items-center space-x-2 text-brass-700 text-xs font-mono font-bold uppercase tracking-widest mb-1">
          <Anchor className="w-3.5 h-3.5 text-brass-600" />
          <span>COMMERCIAL TARIFF ARCHIVE</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-harbor-900 tracking-tight">
          Freight Quotation Documents
        </h1>
        <p className="text-xs text-harbor-500 mt-1 font-mono">
          Review final commercial quotes in your display currency with USD equivalents, route details, and official PDF export.
        </p>
      </div>

      <Card>
        {loading ? (
          <div className="py-12 text-center text-harbor-400 text-xs font-mono">Loading quotations...</div>
        ) : quotations.length === 0 ? (
          <div className="py-12 text-center">
            <FileText className="w-12 h-12 text-harbor-300 mx-auto mb-2" />
            <h3 className="text-sm font-bold text-harbor-800">No quotations generated yet</h3>
            <p className="text-xs text-harbor-500 mt-1 max-w-sm mx-auto font-mono">
              Run the Route Optimization Desk to select a candidate route and generate commercial quotes.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-stonegrey-200 text-xs">
              <thead className="bg-paper-100 text-harbor-700 font-mono uppercase tracking-wider text-[11px]">
                <tr>
                  <th className="py-3 px-3 text-left">Quote #</th>
                  <th className="py-3 px-3 text-left">Corridor & Route</th>
                  <th className="py-3 px-3 text-center">Containers / Weight</th>
                  <th className="py-3 px-3 text-right">Final Quote (Display)</th>
                  <th className="py-3 px-3 text-right">USD Equivalent</th>
                  <th className="py-3 px-3 text-left">FX Snapshot</th>
                  <th className="py-3 px-3 text-center">Status / Validity</th>
                  <th className="py-3 px-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-stonegrey-100 font-medium text-harbor-800">
                {quotations.map((q) => (
                  <tr key={q.id} className="hover:bg-paper-50/80 transition-colors">
                    <td className="py-3.5 px-3 font-mono font-bold text-brass-800 whitespace-nowrap">
                      <span className="bg-paper-100 px-2 py-0.5 rounded border border-stonegrey-300">
                        {q.quote_number}
                      </span>
                    </td>
                    <td className="py-3.5 px-3 font-mono">
                      <div className="font-semibold text-harbor-900">
                        {q.selected_route_id} &bull; {q.transit_days}d
                      </div>
                      {q.origin && q.destination && (
                        <div className="text-[11px] text-harbor-500">
                          {q.origin} &rarr; {q.destination}
                        </div>
                      )}
                    </td>
                    <td className="py-3.5 px-3 text-center font-mono">
                      <div>{q.container_quantity} {q.container_type || 'TEU'}</div>
                      {q.cargo_weight_kg && (
                        <div className="text-[10px] text-harbor-500">{q.cargo_weight_kg.toLocaleString()} kg</div>
                      )}
                    </td>
                    <td className="py-3.5 px-3 text-right font-mono font-bold text-seagreen-700">
                      {q.display_currency || q.currency}{' '}
                      {(q.converted_amount ?? q.estimated_total_usd).toLocaleString('en-US', { minimumFractionDigits: 2 })}
                    </td>
                    <td className="py-3.5 px-3 text-right font-mono text-harbor-900">
                      ${(q.original_amount ?? q.estimated_total_usd).toLocaleString('en-US', { minimumFractionDigits: 2 })} USD
                    </td>
                    <td className="py-3.5 px-3 font-mono text-[10px] text-harbor-500">
                      <div>Rate: {q.exchange_rate ?? 1}</div>
                      <div>{q.fx_data_status || 'USD_BASE'} · {q.exchange_rate_source || 'USD Base Currency'}</div>
                      <div>{q.exchange_rate_timestamp ? new Date(q.exchange_rate_timestamp).toLocaleDateString() : 'Base USD'}</div>
                      {q.fx_data_status === 'USD_FALLBACK' && <div className="text-amber-700">FX unavailable; amount shown in USD</div>}
                    </td>
                    <td className="py-3.5 px-3 text-center">
                      <Badge variant="success">{q.status}</Badge>
                      {q.valid_until && (
                        <div className="text-[10px] text-harbor-500 font-mono mt-0.5">
                          Until {new Date(q.valid_until).toLocaleDateString()}
                        </div>
                      )}
                    </td>
                    <td className="py-3.5 px-3 text-right space-x-1.5 whitespace-nowrap">
                      {(q.status === 'GENERATED' || q.status === 'ISSUED') && (
                        <>
                          <Button
                            size="sm"
                            variant="primary"
                            loading={acceptingId === q.id}
                            onClick={() => handleAcceptQuote(q)}
                          >
                            <CheckCircle2 className="w-3.5 h-3.5 mr-1" />
                            Accept
                          </Button>
                          <Button
                            size="sm"
                            variant="danger"
                            loading={acceptingId === q.id}
                            onClick={() => handleRejectQuote(q)}
                          >
                            Reject
                          </Button>
                        </>
                      )}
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

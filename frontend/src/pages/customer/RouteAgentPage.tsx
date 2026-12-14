import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import api from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { Card } from '../../components/common/Card';
import { Button } from '../../components/common/Button';
import { Badge } from '../../components/common/Badge';
import { RecommendationCard } from '../../components/route_agent/RecommendationCard';
import { RouteComparisonTable } from '../../components/route_agent/RouteComparisonTable';
import { MaritimeMap } from '../../components/route_agent/MaritimeMap';
import { Quotation, RouteCandidate, RouteOptimizationResult, ShipmentRequest } from '../../types';
import {
  Compass,
  ArrowRight,
  AlertCircle,
  FileCheck,
  Download,
  Info,
  CheckCircle2,
  Sparkles,
  Anchor,
  SlidersHorizontal,
  Globe,
} from 'lucide-react';

export const RouteAgentPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const { user, refreshUser } = useAuth();
  const shipmentIdParam = searchParams.get('shipment_id');

  const [origin, setOrigin] = useState('Chennai');
  const [destination, setDestination] = useState('Rotterdam');
  const [containerQuantity, setContainerQuantity] = useState(1);
  const [priority, setPriority] = useState<'BALANCED' | 'COST' | 'SPEED'>('BALANCED');
  const [availablePorts, setAvailablePorts] = useState<{ origins: string[]; destinations: string[] }>({
    origins: [],
    destinations: [],
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<RouteOptimizationResult | null>(null);
  const [selectedRoute, setSelectedRoute] = useState<RouteCandidate | null>(null);

  // Associated shipment if optimizing an existing shipment
  const [activeShipment, setActiveShipment] = useState<ShipmentRequest | null>(null);

  // Consented Currency & Country Display State
  const [displayCurrency, setDisplayCurrency] = useState<string>(user?.preferred_currency || 'USD');
  const [detectedCountry, setDetectedCountry] = useState<string>(user?.country || '');
  const [detectingLocation, setDetectingLocation] = useState(false);
  const [locationNote, setLocationNote] = useState<string | null>(null);

  // Quotation generation state (customer-safe response)
  const [generatingQuote, setGeneratingQuote] = useState(false);
  const [createdQuote, setCreatedQuote] = useState<Quotation | null>(null);

  // Load available ports and active shipment if param is present
  useEffect(() => {
    const initData = async () => {
      try {
        const portsRes = await api.get('/routes/ports');
        setAvailablePorts(portsRes.data);

        if (shipmentIdParam) {
          const shipRes = await api.get(`/customer/shipments/${shipmentIdParam}`);
          const s = shipRes.data;
          setActiveShipment(s);
          setOrigin(s.origin);
          setDestination(s.destination);
          setContainerQuantity(s.container_quantity);
          setPriority(s.priority || 'BALANCED');
          executeOptimization(s.origin, s.destination, s.container_quantity, s.priority || 'BALANCED');
        } else {
          executeOptimization('Chennai', 'Rotterdam', 1, 'BALANCED');
        }
      } catch (err) {
        console.error('Failed to initialize route desk', err);
      }
    };
    initData();
  }, [shipmentIdParam]);

  const executeOptimization = async (
    orig: string,
    dest: string,
    qty: number,
    prio: 'BALANCED' | 'COST' | 'SPEED'
  ) => {
    setError(null);
    setCreatedQuote(null);
    setSelectedRoute(null);
    setResult(null);
    setLoading(true);

    try {
      const res = await api.post('/routes/optimize', {
        origin: orig,
        destination: dest,
        container_quantity: qty,
        priority: prio,
      });

      const optResult: RouteOptimizationResult = res.data;
      setResult(optResult);

      const initialPick =
        optResult.selected_route ||
        optResult.balanced_route ||
        optResult.cheapest_route ||
        optResult.alternatives[0];
      setSelectedRoute(initialPick || null);
    } catch (err: any) {
      setError(
        err.response?.data?.detail || `No verified maritime routes found between ${orig} and ${dest}.`
      );
      setResult(null);
      setSelectedRoute(null);
    } finally {
      setLoading(false);
    }
  };

  const handleParamChange = (
    field: 'origin' | 'destination' | 'quantity' | 'priority',
    value: string | number
  ) => {
    // Clear stale route selection, optimization result, and quote when search inputs change
    setSelectedRoute(null);
    setResult(null);
    setCreatedQuote(null);
    setError(null);

    if (field === 'origin') {
      const nextOrigin = String(value);
      setOrigin(nextOrigin);
      if (activeShipment && activeShipment.origin.toLowerCase() !== nextOrigin.trim().toLowerCase()) {
        setActiveShipment(null);
      }
    } else if (field === 'destination') {
      const nextDest = String(value);
      setDestination(nextDest);
      if (activeShipment && activeShipment.destination.toLowerCase() !== nextDest.trim().toLowerCase()) {
        setActiveShipment(null);
      }
    } else if (field === 'quantity') {
      setContainerQuantity(Number(value) || 1);
    } else {
      setPriority(value as 'BALANCED' | 'COST' | 'SPEED');
    }
  };

  const handleRunSearch = (e: React.FormEvent) => {
    e.preventDefault();
    executeOptimization(origin, destination, containerQuantity, priority);
  };

  const handleDetectLocationCurrency = () => {
    setLocationNote(null);
    if (!navigator.geolocation) {
      setLocationNote('Browser geolocation unavailable; using registered profile currency.');
      return;
    }
    setDetectingLocation(true);
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        try {
          const res = await api.post('/customer/location-currency', {
            latitude: pos.coords.latitude,
            longitude: pos.coords.longitude,
          });
          setDisplayCurrency(res.data.preferred_currency);
          setDetectedCountry(res.data.country || '');
          setLocationNote(
            `Detected ${res.data.country || 'Location'} -> ${res.data.preferred_currency}`
          );
          await refreshUser();
        } catch {
          setLocationNote('Reverse geocoding failed; using profile/USD currency.');
        } finally {
          setDetectingLocation(false);
        }
      },
      () => {
        setDetectingLocation(false);
        setLocationNote('Location permission declined; falling back to profile country / USD.');
      },
      { timeout: 6000 }
    );
  };

  const handleGenerateQuote = async () => {
    if (!selectedRoute || !result) return;

    // Ensure selectedRoute belongs to the current optimization result
    const verifiedCandidate = result.candidates.find((c) => c.route_id === selectedRoute.route_id);
    if (!verifiedCandidate) {
      setError(
        `Selected route ${selectedRoute.route_id} is not in the active candidate set (${result.candidates.map((c) => c.route_id).join(', ')}). Re-evaluate the corridor.`
      );
      return;
    }

    setGeneratingQuote(true);
    setError(null);

    try {
      // Only reuse activeShipment if it belongs to the exact evaluated corridor and is quotable
      const shipmentMatchesLane =
        activeShipment &&
        activeShipment.origin.trim().toLowerCase() === result.origin.trim().toLowerCase() &&
        activeShipment.destination.trim().toLowerCase() === result.destination.trim().toLowerCase() &&
        (activeShipment.status === 'PENDING' || activeShipment.status === 'QUOTED');

      let targetShipmentId = shipmentMatchesLane ? activeShipment.id : undefined;

      if (!targetShipmentId) {
        const createShipRes = await api.post('/customer/shipments', {
          origin: result.origin,
          destination: result.destination,
          cargo_type: 'General Merchandise',
          container_type: '20FT Standard',
          container_quantity: containerQuantity,
          cargo_weight: containerQuantity * 12000,
          priority: priority,
          special_instructions: 'Directly generated from Route Intelligence Desk',
        });
        targetShipmentId = createShipRes.data.id;
        setActiveShipment(createShipRes.data);
      }

      const quoteRes = await api.post('/customer/quotations/generate', {
        shipment_id: targetShipmentId,
        selected_route_id: verifiedCandidate.route_id,
        strategy_used: verifiedCandidate.is_cheapest
          ? 'COST'
          : verifiedCandidate.is_fastest
            ? 'SPEED'
            : 'BALANCED',
        trade_off_explanation: result.trade_off_explanation,
        target_currency: displayCurrency || undefined,
        expected_origin: result.origin,
        expected_destination: result.destination,
        expected_dataset_version: result.dataset_version,
      });

      setCreatedQuote(quoteRes.data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to generate freight quotation.');
    } finally {
      setGeneratingQuote(false);
    }
  };

  const handleDownloadPdf = async (quoteId: string) => {
    try {
      const response = await api.get(`/quotations/${quoteId}/pdf`, {
        responseType: 'blob',
      });
      const url = window.URL.createObjectURL(new Blob([response.data], { type: 'application/pdf' }));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `FreightQuote_${createdQuote?.quote_number || quoteId}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.parentNode?.removeChild(link);
    } catch (err) {
      console.error('Failed to download PDF', err);
    }
  };

  return (
    <div className="space-y-6 font-sans">
      {/* Desk Masthead Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-stonegrey-300 pb-5">
        <div>
          <div className="flex items-center space-x-2 text-brass-700 text-xs font-mono font-bold uppercase tracking-widest mb-1">
            <Anchor className="w-3.5 h-3.5 text-brass-600" />
            <span>MARITIME PLANNING WORKSTATION</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-harbor-900 tracking-tight">
            Route Intelligence & Optimization Desk
          </h1>
          <p className="text-xs text-harbor-500 mt-1 font-mono">
            Deterministic carrier schedule evaluation &bull; Non-stochastic multi-factor scoring
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="bg-paper-100 border border-stonegrey-300 px-3 py-2 rounded-xl flex items-center gap-2.5 text-xs font-mono">
            <Globe className="w-3.5 h-3.5 text-seagreen-700" />
            <span className="text-harbor-700">
              Currency: <strong>{displayCurrency}</strong>
              {detectedCountry ? ` (${detectedCountry})` : ''}
            </span>
            <Button
              type="button"
              size="sm"
              variant="secondary"
              loading={detectingLocation}
              onClick={handleDetectLocationCurrency}
            >
              Detect Currency
            </Button>
          </div>
          {activeShipment && (
            <div className="bg-paper-100 border border-stonegrey-300 px-4 py-2.5 rounded-xl text-xs text-harbor-800 font-mono shadow-sm">
              <span className="font-bold text-brass-700">ACTIVE CARGO DEMAND:</span> {activeShipment.id.slice(0, 8)}... &bull;{' '}
              {activeShipment.container_quantity} TEU Unit(s) &bull; {activeShipment.cargo_weight.toLocaleString()} kg
            </div>
          )}
        </div>
      </div>

      {locationNote && (
        <div className="bg-paper-100 border border-stonegrey-300 px-3.5 py-2 rounded-lg text-xs font-mono text-harbor-700">
          {locationNote}
        </div>
      )}

      {/* Corridor Query Console */}
      <Card title="Corridor Query Parameters" subtitle="Select port coordinates and operational priority weights">
        <form onSubmit={handleRunSearch} className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-5 gap-3.5 items-end">
          <div>
            <label className="block text-[11px] font-bold text-harbor-700 uppercase tracking-wider mb-1.5 font-mono">
              Port of Origin
            </label>
            <input
              type="text"
              list="origins-list"
              required
              value={origin}
              onChange={(e) => handleParamChange('origin', e.target.value)}
              placeholder="e.g. Chennai"
              className="w-full px-3 py-2 bg-paper-50 border border-stonegrey-300 rounded-lg text-xs font-medium text-harbor-900 focus:outline-none focus:ring-2 focus:ring-brass-500 focus:bg-white"
            />
            <datalist id="origins-list">
              {availablePorts.origins.map((p) => (
                <option key={p} value={p} />
              ))}
            </datalist>
          </div>

          <div>
            <label className="block text-[11px] font-bold text-harbor-700 uppercase tracking-wider mb-1.5 font-mono">
              Port of Destination
            </label>
            <input
              type="text"
              list="destinations-list"
              required
              value={destination}
              onChange={(e) => handleParamChange('destination', e.target.value)}
              placeholder="e.g. Rotterdam"
              className="w-full px-3 py-2 bg-paper-50 border border-stonegrey-300 rounded-lg text-xs font-medium text-harbor-900 focus:outline-none focus:ring-2 focus:ring-brass-500 focus:bg-white"
            />
            <datalist id="destinations-list">
              {availablePorts.destinations.map((p) => (
                <option key={p} value={p} />
              ))}
            </datalist>
          </div>

          <div>
            <label className="block text-[11px] font-bold text-harbor-700 uppercase tracking-wider mb-1.5 font-mono">
              Container Qty (TEU)
            </label>
            <input
              type="number"
              min="1"
              max="500"
              required
              value={containerQuantity}
              onChange={(e) => handleParamChange('quantity', e.target.value)}
              className="w-full px-3 py-2 bg-paper-50 border border-stonegrey-300 rounded-lg text-xs font-medium text-harbor-900 focus:outline-none focus:ring-2 focus:ring-brass-500 focus:bg-white"
            />
          </div>

          <div>
            <label className="block text-[11px] font-bold text-harbor-700 uppercase tracking-wider mb-1.5 font-mono">
              Ranking Priority
            </label>
            <select
              value={priority}
              onChange={(e) => handleParamChange('priority', e.target.value)}
              className="w-full px-3 py-2 bg-paper-50 border border-stonegrey-300 rounded-lg text-xs font-medium text-harbor-900 focus:outline-none focus:ring-2 focus:ring-brass-500 focus:bg-white"
            >
              <option value="BALANCED">Balanced Multi-Factor</option>
              <option value="COST">Cost (Lowest Ocean Freight)</option>
              <option value="SPEED">Speed (Fastest Transit)</option>
            </select>
          </div>

          <div>
            <Button type="submit" variant="brass" size="md" className="w-full text-xs font-bold uppercase tracking-wider py-2.5" loading={loading}>
              <Sparkles className="w-3.5 h-3.5 mr-1.5" />
              Evaluate Corridor
            </Button>
          </div>
        </form>

        {/* Mathematical Model Weights Legend */}
        <div className="mt-4 pt-3 border-t border-stonegrey-200 flex flex-wrap items-center justify-between text-[11px] font-mono text-harbor-500">
          <div className="flex items-center space-x-1.5">
            <SlidersHorizontal className="w-3.5 h-3.5 text-brass-600" />
            <span className="font-bold text-harbor-700">Balanced Formula:</span>
            <span>Cost 40% &bull; Transit 35% &bull; Distance 15% &bull; Transshipments 10%</span>
          </div>
          <div>Inverted Min-Max Normalization Scale (0-100)</div>
        </div>
      </Card>

      {error && (
        <div className="bg-rose-50 border border-rose-200 p-4 rounded-xl flex items-start space-x-3 text-rose-800 text-xs">
          <AlertCircle className="w-5 h-5 flex-shrink-0 mt-0.5 text-rose-600" />
          <div>
            <div className="font-bold text-sm">Corridor Evaluation Alert</div>
            <div className="mt-0.5">{error}</div>
          </div>
        </div>
      )}

      {loading && !result && (
        <MaritimeMap
          originPort={origin}
          destinationPort={destination}
          candidates={[]}
          loading={true}
          onSelectRoute={() => {}}
          containerQuantity={containerQuantity}
        />
      )}

      {/* Optimization Results */}
      {result && (
        <div className="space-y-6 animate-fade-in">
          {/* Interactive Nautical Cartography Map */}
          <MaritimeMap
            originPort={result.origin}
            destinationPort={result.destination}
            candidates={result.candidates}
            selectedRouteId={selectedRoute?.route_id}
            onSelectRoute={(c) => setSelectedRoute(c)}
            containerQuantity={containerQuantity}
            loading={loading}
          />

          {/* Active Selection & Instant Quotation Bar */}
          <div className="bg-white rounded-xl border border-stonegrey-300 p-4 sm:p-5 flex flex-col md:flex-row items-start md:items-center justify-between gap-4 shadow-sm">
            <div>
              <div className="text-[10px] font-mono font-bold text-harbor-400 uppercase tracking-widest">
                VERIFIED CORRIDOR SCHEDULE
              </div>
              <div className="text-xl font-extrabold text-harbor-900 flex items-center space-x-2 mt-0.5">
                <span>{result.origin}</span>
                <ArrowRight className="w-4 h-4 text-brass-600" />
                <span>{result.destination}</span>
              </div>
              <div className="text-xs text-harbor-500 mt-1 font-mono">
                Discovered <span className="font-bold text-harbor-800">{result.total_candidates_found} verified routes</span> &bull; Ranking Strategy: {result.priority}
              </div>
            </div>

            {selectedRoute && (
              <div className="bg-paper-100 border border-stonegrey-300 p-3.5 rounded-xl flex flex-wrap items-center gap-4">
                <div>
                  <div className="text-[10px] font-mono uppercase tracking-wider text-harbor-500">Selected Candidate</div>
                  <div className="text-sm font-bold text-harbor-900 font-mono">
                    {selectedRoute.route_id} &bull; {selectedRoute.route_type}
                  </div>
                  <div className="text-xs text-brass-700 font-bold font-mono">
                    ${(selectedRoute.estimated_total_usd || selectedRoute.base_freight_usd * containerQuantity).toLocaleString('en-US', { minimumFractionDigits: 2 })} USD
                  </div>
                </div>
                <Button
                  variant="brass"
                  size="sm"
                  onClick={handleGenerateQuote}
                  loading={generatingQuote}
                  className="font-bold uppercase tracking-wider"
                >
                  <FileCheck className="w-4 h-4 mr-1.5" />
                  Generate Quote
                </Button>
              </div>
            )}
          </div>

          {/* Commercial Quotation Issued Callout (Customer-Safe: Selling Price + Display Currency + USD Equivalent) */}
          {createdQuote && (
            <div className="bg-seagreen-50 border border-seagreen-300 p-5 rounded-xl text-seagreen-900 shadow-sm animate-slide-up space-y-3">
              <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
                <div className="flex items-center space-x-3">
                  <CheckCircle2 className="w-6 h-6 text-seagreen-600 flex-shrink-0" />
                  <div>
                    <div className="font-bold text-sm">Official Commercial Quotation Issued</div>
                    <div className="text-xs text-seagreen-800 font-mono mt-0.5">
                      Reference: <span className="font-bold text-harbor-900">{createdQuote.quote_number}</span> &bull; Route {createdQuote.selected_route_id} &bull; Status: {createdQuote.status}
                    </div>
                  </div>
                </div>
                <Button
                  variant="primary"
                  size="sm"
                  onClick={() => handleDownloadPdf(createdQuote.id)}
                  className="font-bold"
                >
                  <Download className="w-4 h-4 mr-1.5" />
                  Download PDF
                </Button>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-4 gap-3 pt-3 border-t border-seagreen-200 text-xs font-mono">
                <div>
                  <div className="text-[10px] uppercase text-seagreen-700">Final Quotation ({createdQuote.display_currency || createdQuote.currency})</div>
                  <div className="text-base font-extrabold text-harbor-950">
                    {(createdQuote.display_currency || createdQuote.currency)}{' '}
                    {(createdQuote.converted_amount ?? createdQuote.estimated_total_usd).toLocaleString('en-US', { minimumFractionDigits: 2 })}
                  </div>
                </div>
                <div>
                  <div className="text-[10px] uppercase text-seagreen-700">Original USD Equivalent</div>
                  <div className="font-bold text-harbor-900">
                    ${(createdQuote.original_amount ?? createdQuote.estimated_total_usd).toLocaleString('en-US', { minimumFractionDigits: 2 })} USD
                  </div>
                </div>
                <div>
                  <div className="text-[10px] uppercase text-seagreen-700">Exchange Rate Snapshot</div>
                  <div className="text-harbor-800">
                    1 USD = {createdQuote.exchange_rate ?? 1} {createdQuote.display_currency || 'USD'}
                  </div>
                  <div className="text-[10px] text-seagreen-700">
                    {createdQuote.exchange_rate_timestamp ? new Date(createdQuote.exchange_rate_timestamp).toLocaleString() : 'Base USD'}
                  </div>
                </div>
                <div>
                  <div className="text-[10px] uppercase text-seagreen-700">Validity & Weight</div>
                  <div className="text-harbor-800">
                    Valid until {createdQuote.valid_until ? new Date(createdQuote.valid_until).toLocaleDateString() : '30 Days'}
                  </div>
                  <div className="text-[10px] text-seagreen-700">
                    {createdQuote.cargo_weight_kg ? `${createdQuote.cargo_weight_kg.toLocaleString()} kg` : ''}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* 3 Decision Cards: Cheapest, Fastest, Balanced */}
          <div>
            <div className="text-xs font-bold uppercase tracking-wider text-harbor-600 mb-3 font-mono flex items-center space-x-1.5">
              <Compass className="w-3.5 h-3.5 text-brass-600" />
              <span>Category Leaders & Trade-off Options</span>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <RecommendationCard
                title="Cheapest Route"
                category="CHEAPEST"
                candidate={result.cheapest_route || null}
                isSelected={selectedRoute?.route_id === result.cheapest_route?.route_id}
                onSelect={(c) => setSelectedRoute(c)}
                containerQuantity={containerQuantity}
              />
              <RecommendationCard
                title="Fastest Route"
                category="FASTEST"
                candidate={result.fastest_route || null}
                isSelected={selectedRoute?.route_id === result.fastest_route?.route_id}
                onSelect={(c) => setSelectedRoute(c)}
                containerQuantity={containerQuantity}
              />
              <RecommendationCard
                title="Balanced Agent Pick"
                category="BALANCED"
                candidate={result.balanced_route || null}
                isSelected={selectedRoute?.route_id === result.balanced_route?.route_id}
                onSelect={(c) => setSelectedRoute(c)}
                containerQuantity={containerQuantity}
              />
            </div>
          </div>

          {/* Trade-off Rationale Box */}
          {result.trade_off_explanation && (
            <div className="bg-paper-100 border border-brass-500/40 rounded-xl p-5 text-harbor-900 shadow-sm">
              <div className="flex items-center space-x-2 text-brass-800 font-bold text-xs uppercase tracking-widest mb-1.5 font-mono">
                <Info className="w-4 h-4 text-brass-600" />
                <span>Agent Trade-Off Rationale & Decision Heuristic</span>
              </div>
              <p className="text-xs text-harbor-700 leading-relaxed font-mono italic">
                "{result.trade_off_explanation}"
              </p>
            </div>
          )}

          {/* Complete Route Comparison Table */}
          <div>
            <div className="flex items-center justify-between mb-3">
              <div className="text-xs font-bold uppercase tracking-wider text-harbor-600 font-mono">
                Comparative Corridor Alternatives Matrix ({result.candidates.length})
              </div>
              <div className="text-xs text-harbor-400 font-mono">
                Click column headers to sort &bull; Selected: {selectedRoute?.route_id || 'None'}
              </div>
            </div>
            <RouteComparisonTable
              candidates={result.candidates}
              selectedRouteId={selectedRoute?.route_id}
              onSelectRoute={(c) => setSelectedRoute(c)}
              containerQuantity={containerQuantity}
            />
          </div>
        </div>
      )}
    </div>
  );
};

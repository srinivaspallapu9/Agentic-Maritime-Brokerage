import React, { useEffect, useMemo, useRef, useState } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { feature } from 'topojson-client';
import type { Topology } from 'topojson-specification';
import countriesAtlas from 'world-atlas/countries-110m.json';
import { RouteCandidate, RouteStop } from '../../types';
import { Button } from '../common/Button';
import { Anchor, Navigation, Eye, AlertTriangle, Maximize2, MapPin, Loader2 } from 'lucide-react';

interface MaritimeMapProps {
  originPort: string;
  destinationPort: string;
  candidates: RouteCandidate[];
  selectedRouteId?: string;
  onSelectRoute: (candidate: RouteCandidate) => void;
  containerQuantity?: number;
  loading?: boolean;
  error?: string | null;
}

// Verified fallback catalog matching backend PORT_COORDINATES [lat, lng]
const VERIFIED_PORT_COORDINATES: Record<string, [number, number]> = {
  Chennai: [13.08, 80.27],
  Singapore: [1.29, 103.82],
  Rotterdam: [51.92, 4.48],
  Mumbai: [18.95, 72.85],
  Hamburg: [53.55, 9.99],
  Shanghai: [31.23, 121.47],
  'Los Angeles': [33.74, -118.24],
  Dubai: [25.2, 55.27],
  'Jebel Ali': [25.01, 55.06],
  Antwerp: [51.22, 4.4],
  Busan: [35.18, 129.07],
  'Port Klang': [3.0, 101.4],
  Colombo: [6.93, 79.86],
  Santos: [-23.96, -46.33],
  'New York': [40.71, -74.0],
  'New York/New Jersey': [40.71, -74.0],
  Genoa: [44.41, 8.93],
  Tokyo: [35.68, 139.69],
  'Hong Kong': [22.31, 114.16],
  Felixstowe: [51.96, 1.35],
  Ningbo: [29.87, 121.55],
  Valencia: [39.46, -0.37],
  Barcelona: [41.38, 2.17],
  Qingdao: [36.06, 120.38],
  Vancouver: [49.28, -123.12],
  Sydney: [-33.86, 151.2],
  Alexandria: [31.2, 29.91],
  Jeddah: [21.48, 39.19],
  'Tanger Med': [35.89, -5.5],
  Tangier: [35.75, -5.8],
  Algeciras: [36.14, -5.45],
  Kaohsiung: [22.62, 120.3],
  'Tanjung Pelepas': [1.36, 103.55],
  'Nhava Sheva': [18.95, 72.95],
  Mundra: [22.84, 69.71],
  Kochi: [9.96, 76.27],
  Kolkata: [22.54, 88.31],
  Visakhapatnam: [17.69, 83.29],
  'Long Beach': [33.75, -118.22],
  Oakland: [37.8, -122.28],
  Seattle: [47.6, -122.33],
  Savannah: [32.08, -81.09],
  Charleston: [32.78, -79.93],
  Norfolk: [36.85, -76.29],
  Houston: [29.76, -95.36],
  Piraeus: [37.94, 23.64],
  'Le Havre': [49.49, 0.11],
  Marseille: [43.3, 5.37],
  Bremerhaven: [53.54, 8.58],
  Southampton: [50.9, -1.4],
  Shenzhen: [22.54, 114.05],
  Guangzhou: [23.13, 113.26],
  Manila: [14.6, 120.97],
  Jakarta: [-6.1, 106.88],
  Bangkok: [13.76, 100.5],
  'Laem Chabang': [13.08, 100.89],
  'Hai Phong': [20.84, 106.68],
  'Ho Chi Minh City': [10.78, 106.7],
  Yokohama: [35.44, 139.64],
  Melbourne: [-37.81, 144.96],
  Brisbane: [-27.47, 153.03],
  Fremantle: [-32.05, 115.74],
  Auckland: [-36.85, 174.76],
  Durban: [-29.86, 31.02],
  'Cape Town': [-33.92, 18.42],
  Mombasa: [-4.04, 39.67],
  Lagos: [6.45, 3.4],
  Tema: [5.67, -0.02],
  Dammam: [26.43, 50.1],
  Salalah: [17.02, 54.09],
  'Khalifa Port': [24.78, 54.65],
  'Buenos Aires': [-34.6, -58.38],
  'Rio de Janeiro': [-22.91, -43.17],
  Callao: [-12.06, -77.15],
  Valparaiso: [-33.05, -71.62],
  Cartagena: [10.39, -75.48],
  Colon: [9.36, -79.9],
  Montreal: [45.5, -73.57],
};

function buildWorldGeoJson() {
  const topology = countriesAtlas as unknown as Topology<{ countries: import('topojson-specification').GeometryCollection }>;
  return feature(topology, topology.objects.countries);
}

export const MaritimeMap: React.FC<MaritimeMapProps> = ({
  originPort,
  destinationPort,
  candidates,
  selectedRouteId,
  onSelectRoute,
  containerQuantity = 1,
  loading = false,
  error = null,
}) => {
  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);
  const routeLayerRef = useRef<L.LayerGroup | null>(null);
  const boundsRef = useRef<L.LatLngBounds | null>(null);

  const [activeStop, setActiveStop] = useState<RouteStop | null>(null);

  const activeCandidate = useMemo(
    () => candidates.find((c) => c.route_id === selectedRouteId) || candidates[0] || null,
    [candidates, selectedRouteId]
  );

  // Derive verified stops strictly from candidate data or verified port dictionary (no fabricated waypoints)
  const resolvedStops: RouteStop[] = useMemo(() => {
    if (!activeCandidate) return [];
    if (activeCandidate.stops && activeCandidate.stops.length >= 2) {
      return [...activeCandidate.stops].sort((a, b) => a.sequence_order - b.sequence_order);
    }
    const oCoords = activeCandidate.origin_coords || VERIFIED_PORT_COORDINATES[activeCandidate.origin] || null;
    const dCoords = activeCandidate.destination_coords || VERIFIED_PORT_COORDINATES[activeCandidate.destination] || null;
    const list: RouteStop[] = [];
    if (oCoords) {
      list.push({
        sequence_order: 1,
        port_name: activeCandidate.origin,
        port_role: 'ORIGIN',
        latitude: oCoords[0],
        longitude: oCoords[1],
        is_verified: true,
        source: 'verified_port_catalog',
      });
    }
    if (dCoords) {
      list.push({
        sequence_order: 2,
        port_name: activeCandidate.destination,
        port_role: 'DESTINATION',
        latitude: dCoords[0],
        longitude: dCoords[1],
        is_verified: true,
        source: 'verified_port_catalog',
      });
    }
    return list;
  }, [activeCandidate]);

  const coordsMissing = useMemo(() => {
    if (!activeCandidate) return false;
    const hasOrig = resolvedStops.some((s) => s.port_role === 'ORIGIN' && s.latitude != null && s.longitude != null);
    const hasDest = resolvedStops.some((s) => s.port_role === 'DESTINATION' && s.latitude != null && s.longitude != null);
    return !hasOrig || !hasDest;
  }, [activeCandidate, resolvedStops]);

  // Initialize Leaflet Map once with real world coastlines & country land geometry
  useEffect(() => {
    if (!mapContainerRef.current || mapInstanceRef.current) return;

    const map = L.map(mapContainerRef.current, {
      center: [20, 45],
      zoom: 2,
      minZoom: 2,
      maxZoom: 10,
      worldCopyJump: true,
      zoomControl: true,
      preferCanvas: false,
    });

    // Offline-safe verified Natural Earth 110m coastlines / continents GeoJSON layer
    try {
      const worldGeo = buildWorldGeoJson();
      L.geoJSON(worldGeo, {
        style: {
          fillColor: '#EBE7DC',
          fillOpacity: 1,
          color: '#9BA8B4',
          weight: 0.75,
        },
        interactive: false,
      }).addTo(map);
    } catch {
      // Safe fallback if GeoJSON renderer unavailable in minimal DOM
    }

    L.control.scale({ imperial: false, metric: true, position: 'bottomleft' }).addTo(map);
    routeLayerRef.current = L.layerGroup().addTo(map);
    mapInstanceRef.current = map;

    return () => {
      map.remove();
      mapInstanceRef.current = null;
      routeLayerRef.current = null;
    };
  }, []);

  // Re-render route polylines, markers, and fitBounds whenever candidates or selectedRoute changes
  useEffect(() => {
    const map = mapInstanceRef.current;
    const layerGroup = routeLayerRef.current;
    if (!map || !layerGroup) return;

    layerGroup.clearLayers();
    boundsRef.current = null;
    setActiveStop(null);

    if (loading || error || !activeCandidate || coordsMissing) {
      return;
    }

    const latLngPoints: L.LatLngExpression[] = [];

    // Draw non-selected candidates faintly for comparison context when endpoints are verified
    candidates.forEach((cand) => {
      if (cand.route_id === activeCandidate.route_id) return;
      const o = cand.origin_coords || VERIFIED_PORT_COORDINATES[cand.origin];
      const d = cand.destination_coords || VERIFIED_PORT_COORDINATES[cand.destination];
      if (!o || !d) return;
      const line = L.polyline([o, d], {
        color: '#8EA2B2',
        weight: 1.5,
        opacity: 0.45,
        dashArray: '4, 6',
      });
      line.on('click', () => onSelectRoute(cand));
      line.bindTooltip(`${cand.route_id} (${cand.route_type} • ${cand.transit_days}d • $${cand.base_freight_usd})`, {
        sticky: true,
      });
      line.addTo(layerGroup);
    });

    // Build selected route sequence polyline
    const verifiedSeqStops = resolvedStops.filter((s) => s.latitude != null && s.longitude != null);
    verifiedSeqStops.forEach((s) => {
      latLngPoints.push([s.latitude as number, s.longitude as number]);
    });

    const isVerifiedCompletePath =
      activeCandidate.transshipments === 0 || activeCandidate.has_verified_intermediate_stops === true;

    if (latLngPoints.length >= 2) {
      const mainLine = L.polyline(latLngPoints, {
        color: '#243746',
        weight: 3.5,
        opacity: 0.95,
        dashArray: isVerifiedCompletePath ? undefined : '8, 6',
      }).addTo(layerGroup);

      mainLine.bindTooltip(
        `${activeCandidate.route_id}: ${activeCandidate.origin} → ${activeCandidate.destination} (${activeCandidate.distance_nm.toLocaleString()} NM • ${activeCandidate.transit_days}d)`,
        { sticky: true }
      );
    }

    // Add distinct markers for Origin, Verified Intermediate Stops, and Destination
    verifiedSeqStops.forEach((stop) => {
      const isOrigin = stop.port_role === 'ORIGIN';
      const isDest = stop.port_role === 'DESTINATION';
      const fillColor = isOrigin ? '#B18A58' : isDest ? '#527C78' : '#243746';
      const roleLabel = isOrigin ? 'ORIGIN' : isDest ? 'DEST' : `STOP ${stop.sequence_order}`;

      const icon = L.divIcon({
        className: 'fq-port-marker',
        html: `<div style="display:flex;align-items:center;gap:4px;transform:translate(-50%,-50%);white-space:nowrap;">
          <span style="width:14px;height:14px;border-radius:9999px;background:${fillColor};border:2px solid #FFFFFF;box-shadow:0 1px 3px rgba(0,0,0,0.45);display:inline-flex;align-items:center;justify-content:center;color:#FFF;font-size:8px;font-weight:700;font-family:monospace;">${stop.sequence_order}</span>
          <span style="background:rgba(255,255,255,0.94);color:#243746;border:1px solid #D9D7D0;border-radius:4px;padding:1px 5px;font-size:10px;font-weight:700;font-family:monospace;box-shadow:0 1px 2px rgba(0,0,0,0.12);">${stop.port_name}</span>
        </div>`,
        iconSize: [0, 0],
      });

      const marker = L.marker([stop.latitude as number, stop.longitude as number], { icon }).addTo(layerGroup);
      marker.bindTooltip(
        `${stop.sequence_order}. ${stop.port_name} (${roleLabel}) • ${(stop.latitude as number).toFixed(2)}°, ${(stop.longitude as number).toFixed(2)}°`
      );
      marker.on('click', () => setActiveStop(stop));
    });

    if (latLngPoints.length >= 2) {
      const bounds = L.latLngBounds(latLngPoints);
      boundsRef.current = bounds;
      try {
        map.fitBounds(bounds, { padding: [55, 55], maxZoom: 6 });
      } catch {
        // Ignore fitBounds geometry error in zero-sized JSDOM containers
      }
    }
  }, [activeCandidate, candidates, coordsMissing, error, loading, onSelectRoute, resolvedStops]);

  const handleFitRoute = () => {
    if (mapInstanceRef.current && boundsRef.current) {
      mapInstanceRef.current.fitBounds(boundsRef.current, { padding: [55, 55], maxZoom: 6 });
    }
  };

  if (loading) {
    return (
      <div className="bg-white rounded-xl border border-stonegrey-300 p-8 text-center font-mono text-xs text-harbor-600 flex flex-col items-center justify-center min-h-[340px]">
        <Loader2 className="w-6 h-6 animate-spin text-seagreen-600 mb-2" />
        <span>Loading Nautical Cartography Desk for {originPort} &rarr; {destinationPort}...</span>
      </div>
    );
  }

  if (error || !activeCandidate || coordsMissing) {
    return (
      <div className="bg-white rounded-xl border border-stonegrey-300 p-6 font-mono text-xs text-harbor-700">
        <div className="flex items-start space-x-3 text-rose-800 bg-rose-50 border border-rose-200 p-4 rounded-lg">
          <AlertTriangle className="w-5 h-5 text-rose-600 flex-shrink-0" />
          <div>
            <div className="font-bold">Cartography Data Unavailable</div>
            <div className="mt-1">
              {error ||
                (!activeCandidate
                  ? 'No active route selected to display on the maritime map.'
                  : `Verified geographic coordinates unavailable for corridor ${originPort} -> ${destinationPort}.`)}
            </div>
          </div>
        </div>
      </div>
    );
  }

  const totalRate = activeCandidate.estimated_total_usd || activeCandidate.base_freight_usd * containerQuantity;

  return (
    <div className="bg-white rounded-xl border border-stonegrey-300 shadow-sm overflow-hidden font-sans">
      {/* Header & Legend */}
      <div className="px-5 py-3.5 bg-harbor-900 text-white border-b border-harbor-800 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center space-x-2.5">
          <div className="p-1.5 rounded-lg bg-harbor-800 border border-brass-500/40 text-brass-400">
            <Navigation className="w-4 h-4" />
          </div>
          <div>
            <div className="text-xs font-bold uppercase tracking-wider font-mono flex items-center space-x-2">
              <span>NAUTICAL CARTOGRAPHY DESK</span>
              <span className="text-[10px] bg-harbor-800 text-brass-300 border border-brass-500/40 px-1.5 py-0.5 rounded">
                WGS84 / NATURAL EARTH
              </span>
            </div>
            <div className="text-[11px] text-harbor-200 font-mono">
              {activeCandidate.origin} &rarr; {activeCandidate.destination} &bull; Selected: {activeCandidate.route_id} ({candidates.length} candidates)
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3 text-xs font-mono text-harbor-200">
          <span className="inline-flex items-center space-x-1.5">
            <span className="w-3 h-3 rounded-full bg-[#B18A58] border border-white inline-block" />
            <span>Origin</span>
          </span>
          <span className="inline-flex items-center space-x-1.5">
            <span className="w-3 h-3 rounded-full bg-[#243746] border border-white inline-block" />
            <span>Verified Stop</span>
          </span>
          <span className="inline-flex items-center space-x-1.5">
            <span className="w-3 h-3 rounded-full bg-[#527C78] border border-white inline-block" />
            <span>Destination</span>
          </span>
          <Button size="sm" variant="secondary" onClick={handleFitRoute}>
            <Maximize2 className="w-3 h-3 mr-1" />
            Fit Route
          </Button>
        </div>
      </div>

      {/* Geographic Leaflet Canvas */}
      <div className="relative w-full h-[380px] sm:h-[420px]" style={{ backgroundColor: '#DCE7EE' }}>
        <div
          ref={mapContainerRef}
          data-testid="maritime-leaflet-map"
          className="w-full h-full z-0"
          style={{ backgroundColor: '#DCE7EE' }}
        />

        {/* Selected Route Summary Overlay */}
        <div className="absolute top-3 right-3 z-[400] bg-white/95 border border-stonegrey-300 rounded-lg p-3.5 shadow-md text-xs font-mono max-w-[260px]">
          <div className="flex items-center justify-between border-b border-stonegrey-200 pb-1.5 mb-2">
            <span className="font-bold text-harbor-900 flex items-center space-x-1">
              <Anchor className="w-3.5 h-3.5 text-brass-600" />
              <span>{activeCandidate.route_id}</span>
            </span>
            <span className="text-[10px] px-1.5 py-0.5 rounded bg-paper-100 border border-stonegrey-300 text-harbor-700">
              {activeCandidate.route_type}
            </span>
          </div>
          <div className="grid grid-cols-2 gap-2 text-[11px] text-harbor-700">
            <div>
              <div className="text-harbor-500 text-[10px]">Distance</div>
              <div className="font-bold text-harbor-900">{activeCandidate.distance_nm.toLocaleString()} NM</div>
            </div>
            <div>
              <div className="text-harbor-500 text-[10px]">Est. Transit</div>
              <div className="font-bold text-harbor-900">{activeCandidate.transit_days} Days</div>
            </div>
            <div>
              <div className="text-harbor-500 text-[10px]">Transshipments</div>
              <div className="font-bold text-harbor-900">{activeCandidate.transshipments} Stop(s)</div>
            </div>
            <div>
              <div className="text-harbor-500 text-[10px]">Dataset Freight</div>
              <div className="font-bold text-seagreen-700">${totalRate.toLocaleString()}</div>
            </div>
          </div>
          {activeStop && (
            <div className="mt-2.5 pt-2 border-t border-stonegrey-200 text-[10px] text-harbor-800">
              <div className="font-bold">Stop #{activeStop.sequence_order}: {activeStop.port_name}</div>
              <div>Role: {activeStop.port_role}</div>
              <div>
                Coords: {activeStop.latitude?.toFixed(2)}°, {activeStop.longitude?.toFixed(2)}°
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Stop Sequence Strip & Honest Geometry Integrity Banner */}
      <div className="px-5 py-3 bg-paper-50 border-t border-stonegrey-200 space-y-2 text-xs font-mono">
        <div className="flex flex-wrap items-center gap-2 text-harbor-800" data-testid="route-stop-sequence">
          <span className="font-bold text-[11px] uppercase tracking-wider text-harbor-500 mr-1">
            Route Sequence:
          </span>
          {resolvedStops.map((stop, idx) => (
            <React.Fragment key={`${stop.sequence_order}-${stop.port_name}`}>
              <button
                type="button"
                onClick={() => setActiveStop(stop)}
                className="inline-flex items-center space-x-1 px-2 py-0.5 rounded bg-white border border-stonegrey-300 hover:border-brass-500 text-harbor-900"
              >
                <MapPin className="w-3 h-3 text-brass-600" />
                <span>
                  {stop.sequence_order}. {stop.port_name} ({stop.port_role})
                </span>
              </button>
              {idx === 0 && activeCandidate.transshipments > 0 && !activeCandidate.has_verified_intermediate_stops && (
                <span className="px-2 py-0.5 rounded bg-amber-50 border border-amber-300 text-amber-800 text-[11px]">
                  + {activeCandidate.transshipments} Unverified Transshipment Stop(s) &rarr;
                </span>
              )}
              {idx < resolvedStops.length - 1 &&
                (activeCandidate.transshipments === 0 || activeCandidate.has_verified_intermediate_stops) && (
                  <span className="text-harbor-400">&rarr;</span>
                )}
            </React.Fragment>
          ))}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-harbor-600">
          <div className="flex items-center space-x-1.5">
            <Eye className="w-3.5 h-3.5 text-seagreen-700 flex-shrink-0" />
            <span>
              {activeCandidate.geometry_notice ||
                (activeCandidate.transshipments > 0 && !activeCandidate.has_verified_intermediate_stops
                  ? `Schedule declares ${activeCandidate.transshipments} transshipment stop(s); exact intermediate hub coordinates are unverified in active CSV and not fabricated.`
                  : 'All displayed port coordinates are verified against the active maritime port catalog.')}
            </span>
          </div>
          <div className="text-harbor-400">Zoom / Pan enabled &bull; Natural Earth Coastlines</div>
        </div>
      </div>
    </div>
  );
};

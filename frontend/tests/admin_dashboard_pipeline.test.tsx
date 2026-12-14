import React from 'react';
import { render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { AdminDashboard } from '../src/pages/admin/AdminDashboard';
import { MaritimeMap } from '../src/components/route_agent/MaritimeMap';
import type { RouteCandidate } from '../src/types';

const apiMocks = vi.hoisted(() => ({ get: vi.fn() }));
vi.mock('../src/services/api', () => ({ default: apiMocks }));
vi.mock('../src/hooks/useCountUp', () => ({ useCountUp: (value: number) => value }));
vi.mock('recharts', () => ({
  BarChart: ({ data }: { data: unknown }) => <div data-testid="chart-data">{JSON.stringify(data)}</div>,
  Bar: () => null,
  XAxis: () => null,
  YAxis: () => null,
  Tooltip: () => null,
  ResponsiveContainer: ({ children }: { children: React.ReactNode }) => <>{children}</>,
  CartesianGrid: () => null,
  Cell: () => null,
  LabelList: () => null,
}));

describe('separate operational pipeline dashboards', () => {
  beforeEach(() => vi.clearAllMocks());

  it('renders separate database status counts for shipments and quotations', async () => {
    apiMocks.get.mockImplementation(async (url: string) => url.startsWith('/admin/dashboard')
      ? { data: {
        total_shipments: 3,
        total_quotations: 2,
        shipment_breakdown: { PENDING: 1, QUOTED: 2, BOOKED: 0, IN_TRANSIT: 0, DELIVERED: 0, CANCELLED: 0 },
        quotation_breakdown: { GENERATED: 1, ACCEPTED: 1, REJECTED: 0, EXPIRED: 0 },
      } }
      : { data: [] });

    render(<AdminDashboard />);

    expect(await screen.findByTestId('shipment-pipeline-chart')).toBeInTheDocument();
    expect(screen.getByText('Shipment Pipeline')).toBeInTheDocument();
    expect(screen.getByText('Quotation Pipeline')).toBeInTheDocument();
    expect(screen.getAllByText('PENDING').length).toBeGreaterThan(0);
    expect(screen.getAllByText('QUOTED').length).toBeGreaterThan(0);
    expect(screen.getByText('GENERATED')).toBeInTheDocument();
    expect(screen.getByText('ACCEPTED')).toBeInTheDocument();
    const datasets = screen.getAllByTestId('chart-data').map((node) => node.textContent);
    expect(datasets[0]).toContain('"status":"PENDING","count":1');
    expect(datasets[0]).toContain('"status":"QUOTED","count":2');
    expect(datasets[1]).toContain('"status":"GENERATED","count":1');
    expect(datasets[1]).toContain('"status":"ACCEPTED","count":1');
  });

  it('shows an explicit empty state when both independent pipelines have no records', async () => {
    apiMocks.get.mockImplementation(async (url: string) => url.startsWith('/admin/dashboard')
      ? { data: { total_shipments: 0, total_quotations: 0, shipment_breakdown: {}, quotation_breakdown: {} } }
      : { data: [] });
    render(<AdminDashboard />);
    expect(await screen.findByText('No active shipment records to display.')).toBeInTheDocument();
    expect(screen.getByText('No quotations recorded yet.')).toBeInTheDocument();
  });
});

describe('maritime route data quality', () => {
  it('warns when a route endpoint has no verified coordinates', () => {
    const candidate = {
      route_id: 'R-UNKNOWN', origin: 'Unknown Port', destination: 'Other Unknown Port',
      distance_nm: 500, transit_days: 4, transshipments: 1, route_type: 'Transshipment',
      base_freight_usd: 1000, cost_score: 0, speed_score: 0, balanced_score: 0, score: 0,
      rank: 1, diff_cheapest_usd: 0, diff_fastest_days: 0, pct_cheapest_diff: 0, pct_fastest_diff: 0,
      is_cheapest: false, is_fastest: false, is_balanced: false, estimated_total_usd: 1000,
      stops: [], has_verified_intermediate_stops: false,
    } satisfies RouteCandidate;

    render(<MaritimeMap originPort="Unknown Port" destinationPort="Other Unknown Port" candidates={[candidate]} onSelectRoute={vi.fn()} />);
    expect(screen.getByText('Cartography Data Unavailable')).toBeInTheDocument();
    expect(screen.getByText(/Verified geographic coordinates unavailable/)).toBeInTheDocument();
  });
});

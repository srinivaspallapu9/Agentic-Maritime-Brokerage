import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { MyQuotationsPage } from '../src/pages/customer/MyQuotationsPage';
import { PricingManagementPage } from '../src/pages/admin/PricingManagementPage';

const apiMocks = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
  put: vi.fn(),
}));

vi.mock('../src/services/api', () => ({
  default: apiMocks,
}));

describe('Module 2 Customer & Admin Financial Views', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders customer quotation display currency and USD equivalent without internal costs', async () => {
    apiMocks.get.mockResolvedValueOnce({
      data: [
        {
          id: 'q-1',
          quote_number: 'FQ-20261204-AAAAAA',
          shipment_id: 's-1',
          customer_id: 'c-1',
          status: 'ISSUED',
          selected_route_id: 'R001',
          strategy_used: 'BALANCED',
          origin: 'Chennai',
          destination: 'Rotterdam',
          container_quantity: 1,
          container_type: '20FT Standard',
          cargo_weight_kg: 12000,
          transit_days: 24,
          estimated_total_usd: 2441.18,
          base_currency: 'USD',
          display_currency: 'INR',
          original_amount: 2441.18,
          exchange_rate: 90,
          converted_amount: 219706.2,
          exchange_rate_timestamp: '2026-12-04T07:00:00Z',
          currency: 'INR',
          valid_until: '2027-01-03T07:00:00Z',
          created_at: '2026-12-04T07:00:00Z',
        },
      ],
    });

    render(
      <MemoryRouter>
        <MyQuotationsPage />
      </MemoryRouter>
    );

    expect(await screen.findByText('FQ-20261204-AAAAAA')).toBeInTheDocument();
    expect(screen.getByText(/INR 219,706.20/i)).toBeInTheDocument();
    expect(screen.getByText(/\$2,441.18 USD/i)).toBeInTheDocument();
    expect(screen.queryByText(/Operating Cost/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Expected Profit/i)).not.toBeInTheDocument();
  });

  it('renders admin pricing management table with USD operating cost, margin, and profit', async () => {
    apiMocks.get.mockImplementation(async (url: string) => {
      if (url === '/admin/pricing') {
        return {
          data: [
            {
              id: 'pr-1',
              pricing_id: 'P001',
              route_id: 'R001',
              origin: 'Chennai',
              destination: 'Rotterdam',
              base_freight_usd: 1850,
              fuel_surcharge_usd: 100,
              port_charge_usd: 75,
              demand_factor: 1.0,
              risk_surcharge_usd: 50,
              target_margin_percent: 15,
              modeled_operating_cost_usd: 2075,
              modeled_selling_price_usd: 2441.18,
              expected_profit_usd: 366.18,
              actual_margin_percent: 15,
              route_exists: true,
              is_active: true,
              source: 'pricing.csv',
              updated_at: '2026-12-04T07:00:00Z',
            },
          ],
        };
      }
      if (url === '/admin/pricing/validate') {
        return {
          data: {
            total_active_routes: 1025,
            total_pricing_records: 10,
            active_pricing_records: 10,
            valid_matched_routes: 10,
            routes_missing_pricing: ['R108'],
            routes_missing_pricing_sample: [{ route_id: 'R108', origin: 'Chennai', destination: 'Singapore', base_freight_usd: 855 }],
            orphaned_pricing_records: [],
            policy_violations: [],
            is_healthy: true,
          },
        };
      }
      return {
        data: {
          id: 'mp-1',
          policy_name: 'DEFAULT_BROKERAGE_POLICY',
          min_margin_percent: 5,
          max_margin_percent: 60,
          is_active: true,
          updated_at: '2026-12-04T07:00:00Z',
        },
      };
    });

    render(
      <MemoryRouter>
        <PricingManagementPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('P001')).toBeInTheDocument();
    });
    expect(screen.getByText('$2,075.00')).toBeInTheDocument();
    expect(screen.getByText('$2,441.18')).toBeInTheDocument();
    expect(screen.getByText('$366.18')).toBeInTheDocument();
  });
});

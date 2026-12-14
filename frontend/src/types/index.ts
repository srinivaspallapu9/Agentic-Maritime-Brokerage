export type UserRole = 'ADMIN' | 'CUSTOMER';

export interface User {
  id: string;
  email: string;
  full_name: string;
  company_name?: string | null;
  phone?: string | null;
  country?: string | null;
  preferred_currency?: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  role: UserRole;
  user_id: string;
  full_name: string;
  email: string;
}

export interface ShipmentRequest {
  id: string;
  customer_id: string;
  origin: string;
  destination: string;
  cargo_type: string;
  container_type: string;
  container_quantity: number;
  cargo_weight: number;
  departure_date?: string | null;
  priority: 'COST' | 'SPEED' | 'BALANCED';
  special_instructions?: string | null;
  status: 'PENDING' | 'QUOTED' | 'BOOKED' | 'IN_TRANSIT' | 'DELIVERED' | 'CANCELLED';
  created_at: string;
}

export interface RouteStop {
  sequence_order: number;
  port_name: string;
  port_role: 'ORIGIN' | 'TRANSSHIPMENT' | 'DESTINATION' | string;
  latitude?: number | null;
  longitude?: number | null;
  is_verified: boolean;
  source: string;
}

export interface RouteCandidate {
  route_id: string;
  origin: string;
  destination: string;
  distance_nm: number;
  transit_days: number;
  transshipments: number;
  route_type: string;
  base_freight_usd: number;
  cost_score: number;
  speed_score: number;
  balanced_score: number;
  score: number;
  rank: number;
  diff_cheapest_usd: number;
  diff_fastest_days: number;
  pct_cheapest_diff: number;
  pct_fastest_diff: number;
  is_cheapest: boolean;
  is_fastest: boolean;
  is_balanced: boolean;
  estimated_total_usd: number;
  origin_coords?: [number, number] | null;
  destination_coords?: [number, number] | null;
  stops?: RouteStop[];
  has_verified_intermediate_stops?: boolean;
  geometry_status?: string;
  geometry_notice?: string;
}

export interface RouteOptimizationResult {
  origin: string;
  destination: string;
  priority: string;
  total_candidates: number;
  total_candidates_found: number;
  cheapest_route?: RouteCandidate | null;
  fastest_route?: RouteCandidate | null;
  balanced_route?: RouteCandidate | null;
  selected_route?: RouteCandidate | null;
  alternatives: RouteCandidate[];
  candidates: RouteCandidate[];
  explanation: string;
  trade_off_explanation: string;
  dataset_version?: string;
  dataset_id?: string | null;
  timestamp: string;
}

export interface QuotationRoute {
  id?: string;
  route_id: string;
  origin?: string;
  destination?: string;
  distance_nm: number;
  transit_days: number;
  transshipments: number;
  route_type: string;
  route_score: number;
  is_cheapest: string;
  is_fastest: string;
  is_balanced: string;
}

export interface Quotation {
  id: string;
  quote_number: string;
  shipment_id: string;
  customer_id: string;
  status: string;
  selected_route_id: string;
  strategy_used: string;
  origin?: string | null;
  destination?: string | null;
  distance_nm?: number | null;
  transshipments?: number | null;
  route_type?: string | null;
  container_type?: string | null;
  container_quantity: number;
  cargo_weight_kg?: number | null;
  weight_validation_status?: string | null;
  estimated_total_usd: number;
  transit_days: number;
  currency: string;
  base_currency?: string;
  display_currency?: string;
  original_amount?: number | null;
  exchange_rate?: number | null;
  converted_amount?: number | null;
  exchange_rate_source?: string | null;
  fx_data_status?: string | null;
  exchange_rate_timestamp?: string | null;
  trade_off_explanation?: string | null;
  valid_until?: string | null;
  created_at: string;
  is_snapshot_locked?: boolean;
  routes?: QuotationRoute[];
}

export interface AdminQuotationBreakdown {
  id: string;
  quote_number: string;
  shipment_id: string;
  customer_id: string;
  customer_email?: string | null;
  customer_name?: string | null;
  origin?: string | null;
  destination?: string | null;
  status: string;
  selected_route_id: string;
  strategy_used: string;
  container_quantity: number;
  transit_days: number;
  pricing_record_id?: string | null;
  base_freight_usd: number;
  fuel_surcharge_usd?: number | null;
  port_charge_usd?: number | null;
  risk_surcharge_usd?: number | null;
  demand_factor?: number | null;
  operating_cost_usd?: number | null;
  target_margin_percent?: number | null;
  actual_margin_percent?: number | null;
  selling_price_usd?: number | null;
  expected_profit_usd?: number | null;
  estimated_total_usd: number;
  base_currency: string;
  display_currency: string;
  original_amount?: number | null;
  exchange_rate?: number | null;
  converted_amount?: number | null;
  exchange_rate_source?: string | null;
  fx_data_status?: string | null;
  exchange_rate_timestamp?: string | null;
  weight_validation_status?: string | null;
  pricing_explanation?: string | null;
  trade_off_explanation?: string | null;
  valid_until?: string | null;
  created_at: string;
  is_snapshot_locked: boolean;
}

export interface PricingRecordItem {
  id: string;
  pricing_id: string;
  route_id: string;
  origin?: string | null;
  destination?: string | null;
  base_freight_usd?: number | null;
  fuel_surcharge_usd: number;
  port_charge_usd: number;
  demand_factor: number;
  risk_surcharge_usd: number;
  target_margin_percent: number;
  modeled_operating_cost_usd?: number | null;
  modeled_selling_price_usd?: number | null;
  expected_profit_usd?: number | null;
  actual_margin_percent?: number | null;
  route_exists: boolean;
  is_active: boolean;
  source: string;
  pricing_source: 'VERIFIED_TARIFF' | 'REFERENCE_ESTIMATE' | 'ADMIN_ENTERED' | string;
  is_estimated: boolean;
  requires_admin_review: boolean;
  methodology_version?: string | null;
  last_updated_at?: string | null;
  updated_at: string;
}

export interface PricingDirectoryPage {
  items: PricingRecordItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface PricingValidationReport {
  total_active_routes: number;
  total_pricing_records: number;
  active_pricing_records: number;
  valid_matched_routes: number;
  verified_pricing_records: number;
  estimated_pricing_records: number;
  admin_entered_records: number;
  records_requiring_review: number;
  coverage_percent: number;
  routes_missing_pricing: string[];
  routes_missing_pricing_sample: Array<{
    route_id: string;
    origin: string;
    destination: string;
    base_freight_usd: number;
  }>;
  orphaned_pricing_records: string[];
  policy_violations: Array<{
    pricing_id: string;
    route_id: string;
    reason: string;
  }>;
  is_healthy: boolean;
}

export interface MarginPolicy {
  id: string;
  policy_name: string;
  min_margin_percent: number;
  max_margin_percent?: number | null;
  est_fuel_per_nm?: number;
  est_base_port_usd?: number;
  est_transshipment_port_usd?: number;
  est_base_risk_usd?: number;
  est_transshipment_risk_usd?: number;
  est_default_demand_factor?: number;
  est_default_margin_percent?: number;
  is_active: boolean;
  updated_at: string;
}

export interface AdminMetrics {
  total_customers: number;
  total_shipments: number;
  total_quotations: number;
  total_quoted_revenue_usd: number;
  total_operating_cost_usd?: number;
  total_expected_profit_usd?: number;
  average_margin_percent?: number;
  active_pricing_records_count?: number;
  verified_pricing_records_count?: number;
  estimated_pricing_records_count?: number;
  records_requiring_review_count?: number;
  min_margin_policy_percent?: number;
  max_margin_policy_percent?: number | null;
  active_dataset_version: string;
  active_routes_count: number;
  shipment_breakdown: Record<string, number>;
  quotation_breakdown?: Record<string, number>;
}

export interface RouteDataset {
  id: string;
  version: string;
  filename: string;
  total_records: number;
  valid_records: number;
  invalid_records: number;
  status: string;
  is_active: boolean;
  uploaded_at: string;
  uploaded_by?: string | null;
}

export interface AuditLog {
  id: string;
  user_id?: string | null;
  user_email?: string | null;
  action: string;
  resource_type: string;
  resource_id?: string | null;
  details?: string | null;
  ip_address?: string | null;
  created_at: string;
}

import React, { useState } from 'react';
import { RouteCandidate } from '../../types';
import { Badge } from '../common/Badge';
import { Button } from '../common/Button';
import { Check, ArrowUpDown, ChevronUp, ChevronDown } from 'lucide-react';

interface RouteComparisonTableProps {
  candidates: RouteCandidate[];
  selectedRouteId?: string;
  onSelectRoute: (candidate: RouteCandidate) => void;
  containerQuantity?: number;
}

type SortField = 'route_id' | 'base_freight_usd' | 'transit_days' | 'distance_nm' | 'balanced_score';

export const RouteComparisonTable: React.FC<RouteComparisonTableProps> = ({
  candidates,
  selectedRouteId,
  onSelectRoute,
  containerQuantity = 1,
}) => {
  const [sortField, setSortField] = useState<SortField>('balanced_score');
  const [sortAsc, setSortAsc] = useState<boolean>(false);

  if (!candidates || candidates.length === 0) {
    return <div className="p-6 text-center text-harbor-400 font-mono text-xs">No candidate routes available to compare.</div>;
  }

  const handleSort = (field: SortField) => {
    if (sortField === field) {
      setSortAsc(!sortAsc);
    } else {
      setSortField(field);
      setSortAsc(field === 'base_freight_usd' || field === 'transit_days');
    }
  };

  const sortedCandidates = [...candidates].sort((a, b) => {
    let aVal = a[sortField] || a.score || 0;
    let bVal = b[sortField] || b.score || 0;

    if (sortField === 'route_id') {
      return sortAsc
        ? String(aVal).localeCompare(String(bVal))
        : String(bVal).localeCompare(String(aVal));
    }

    return sortAsc ? (Number(aVal) - Number(bVal)) : (Number(bVal) - Number(aVal));
  });

  return (
    <div className="overflow-x-auto rounded-xl border border-stonegrey-300 bg-white shadow-sm font-sans">
      <table className="min-w-full divide-y divide-stonegrey-200 text-xs">
        <thead className="bg-paper-100 text-harbor-700 font-mono uppercase tracking-wider text-[11px]">
          <tr>
            <th
              className="py-3 px-4 text-left cursor-pointer hover:text-harbor-900 select-none"
              onClick={() => handleSort('route_id')}
            >
              <div className="flex items-center space-x-1">
                <span>Route ID</span>
                <ArrowUpDown className="w-3 h-3 text-harbor-400" />
              </div>
            </th>
            <th className="py-3 px-4 text-left">Service Type</th>
            <th
              className="py-3 px-4 text-right cursor-pointer hover:text-harbor-900 select-none"
              onClick={() => handleSort('base_freight_usd')}
            >
              <div className="flex items-center justify-end space-x-1">
                <span>Base Ocean Freight</span>
                <ArrowUpDown className="w-3 h-3 text-harbor-400" />
              </div>
            </th>
            <th className="py-3 px-4 text-right">Total Est. (USD)</th>
            <th
              className="py-3 px-4 text-right cursor-pointer hover:text-harbor-900 select-none"
              onClick={() => handleSort('transit_days')}
            >
              <div className="flex items-center justify-end space-x-1">
                <span>Transit</span>
                <ArrowUpDown className="w-3 h-3 text-harbor-400" />
              </div>
            </th>
            <th
              className="py-3 px-4 text-right cursor-pointer hover:text-harbor-900 select-none"
              onClick={() => handleSort('distance_nm')}
            >
              <div className="flex items-center justify-end space-x-1">
                <span>Distance</span>
                <ArrowUpDown className="w-3 h-3 text-harbor-400" />
              </div>
            </th>
            <th className="py-3 px-4 text-center">Stops</th>
            <th
              className="py-3 px-4 text-center cursor-pointer hover:text-harbor-900 select-none"
              onClick={() => handleSort('balanced_score')}
            >
              <div className="flex items-center justify-center space-x-1">
                <span>Multi-Factor Score</span>
                <ArrowUpDown className="w-3 h-3 text-harbor-400" />
              </div>
            </th>
            <th className="py-3 px-4 text-center">Designation</th>
            <th className="py-3 px-4 text-center">Action</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-stonegrey-100 font-medium text-harbor-800">
          {sortedCandidates.map((c) => {
            const isSelected = selectedRouteId === c.route_id;
            const total = c.estimated_total_usd || (c.base_freight_usd * containerQuantity);

            return (
              <tr
                key={c.route_id}
                className={`transition-colors duration-150 ${
                  isSelected
                    ? 'bg-brass-50/70 border-l-4 border-brass-500 font-bold'
                    : 'hover:bg-paper-50/90'
                }`}
              >
                <td className="py-3.5 px-4 font-mono font-bold text-harbor-900">
                  <span className="bg-paper-100 px-2 py-0.5 rounded border border-stonegrey-300">
                    {c.route_id}
                  </span>
                </td>
                <td className="py-3.5 px-4 font-mono text-harbor-700">{c.route_type}</td>
                <td className="py-3.5 px-4 text-right font-mono">${c.base_freight_usd.toLocaleString()}</td>
                <td className="py-3.5 px-4 text-right font-mono font-bold text-harbor-950">
                  ${total.toLocaleString('en-US', { minimumFractionDigits: 2 })}
                </td>
                <td className="py-3.5 px-4 text-right font-mono">{c.transit_days} d</td>
                <td className="py-3.5 px-4 text-right font-mono">{c.distance_nm.toLocaleString()} NM</td>
                <td className="py-3.5 px-4 text-center">
                  {c.transshipments === 0 ? (
                    <span className="text-seagreen-800 bg-seagreen-50 px-2 py-0.5 rounded text-[11px] font-semibold border border-seagreen-300 font-mono">
                      Direct (0)
                    </span>
                  ) : (
                    <span className="text-harbor-600 bg-paper-100 px-2 py-0.5 rounded text-[11px] border border-stonegrey-300 font-mono">
                      {c.transshipments}
                    </span>
                  )}
                </td>
                <td className="py-3.5 px-4 text-center font-mono font-bold text-brass-700">
                  {c.balanced_score || c.score}/100
                </td>
                <td className="py-3.5 px-4 text-center space-x-1">
                  {c.is_cheapest && <Badge variant="teal">Cheapest</Badge>}
                  {c.is_fastest && <Badge variant="slate">Fastest</Badge>}
                  {c.is_balanced && <Badge variant="brass">Balanced</Badge>}
                </td>
                <td className="py-3.5 px-4 text-center">
                  <Button
                    size="sm"
                    variant={isSelected ? 'brass' : 'outline'}
                    onClick={() => onSelectRoute(c)}
                  >
                    {isSelected ? (
                      <span className="flex items-center space-x-1">
                        <Check className="w-3.5 h-3.5" />
                        <span>Selected</span>
                      </span>
                    ) : (
                      'Select'
                    )}
                  </Button>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
};

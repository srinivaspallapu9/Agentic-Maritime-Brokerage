import React from 'react';
import { RouteCandidate } from '../../types';
import { DollarSign, Clock, Scale, ArrowRight, CheckCircle2, ShieldCheck } from 'lucide-react';
import { Button } from '../common/Button';

interface RecommendationCardProps {
  title: string;
  category: 'CHEAPEST' | 'FASTEST' | 'BALANCED';
  candidate: RouteCandidate | null;
  isSelected?: boolean;
  onSelect: (candidate: RouteCandidate) => void;
  containerQuantity?: number;
}

export const RecommendationCard: React.FC<RecommendationCardProps> = ({
  title,
  category,
  candidate,
  isSelected = false,
  onSelect,
  containerQuantity = 1,
}) => {
  if (!candidate) {
    return (
      <div className="bg-white rounded-xl border border-dashed border-stonegrey-300 p-6 text-center text-harbor-400 font-mono text-xs">
        No candidate available for {title}
      </div>
    );
  }

  const badgeConfig = {
    CHEAPEST: {
      color: 'bg-seagreen-50 text-seagreen-800 border-seagreen-300',
      icon: DollarSign,
      label: 'Cheapest Ocean Freight',
      highlightBorder: 'ring-2 ring-seagreen-500 border-seagreen-600',
      btnVariant: 'seagreen' as const,
      accentBg: 'bg-seagreen-500',
    },
    FASTEST: {
      color: 'bg-harbor-100 text-harbor-800 border-harbor-300',
      icon: Clock,
      label: 'Fastest Transit Duration',
      highlightBorder: 'ring-2 ring-harbor-700 border-harbor-800',
      btnVariant: 'harbor' as const,
      accentBg: 'bg-harbor-800',
    },
    BALANCED: {
      color: 'bg-brass-50 text-brass-800 border-brass-300',
      icon: Scale,
      label: 'Agent Balanced Pick',
      highlightBorder: 'ring-2 ring-brass-500 border-brass-600',
      btnVariant: 'brass' as const,
      accentBg: 'bg-brass-500',
    },
  }[category];

  const Icon = badgeConfig.icon;
  const totalCost = candidate.estimated_total_usd || (candidate.base_freight_usd * containerQuantity);

  return (
    <div
      className={`bg-white rounded-xl border transition-all duration-200 shadow-sm relative overflow-hidden flex flex-col justify-between ${
        isSelected
          ? `${badgeConfig.highlightBorder} shadow-md shadow-harbor-900/5`
          : 'border-stonegrey-300 hover:border-stonegrey-400 hover:shadow-md'
      }`}
    >
      {/* Top Banner Category Indicator */}
      <div className="px-5 py-3.5 border-b border-stonegrey-200 flex items-center justify-between bg-paper-50">
        <div className="flex items-center space-x-2">
          <div className={`p-1.5 rounded-md border ${badgeConfig.color}`}>
            <Icon className="w-3.5 h-3.5" />
          </div>
          <div>
            <span className="text-xs font-bold uppercase tracking-wider text-harbor-800 font-mono">
              {badgeConfig.label}
            </span>
          </div>
        </div>
        <div className="text-xs font-mono font-bold text-harbor-500 bg-white px-2 py-0.5 rounded border border-stonegrey-300">
          {candidate.route_id}
        </div>
      </div>

      <div className="p-5 flex-1 flex flex-col justify-between">
        {/* Core Pricing Hero */}
        <div className="mb-4">
          <div className="flex items-baseline space-x-1.5">
            <span className="text-2xl font-black text-harbor-900 tracking-tight font-sans">
              ${totalCost.toLocaleString('en-US', { minimumFractionDigits: 2 })}
            </span>
            <span className="text-xs text-harbor-500 font-mono font-semibold">USD</span>
          </div>
          <div className="text-xs text-harbor-500 mt-0.5 font-mono">
            ${candidate.base_freight_usd.toLocaleString('en-US')} / container &bull; {containerQuantity} Unit(s)
          </div>
        </div>

        {/* Lane Path & Transit Stats */}
        <div className="space-y-2 text-xs text-harbor-700 py-3 border-t border-b border-stonegrey-200 my-2 font-mono">
          <div className="flex items-center justify-between">
            <span className="text-harbor-500">Transit Duration</span>
            <span className="font-bold text-harbor-900">{candidate.transit_days} Days</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-harbor-500">Nautical Distance</span>
            <span className="font-semibold text-harbor-800">{candidate.distance_nm.toLocaleString()} NM</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-harbor-500">Service Type</span>
            <span className="font-semibold text-harbor-800">
              {candidate.transshipments === 0 ? 'Direct (0 Stops)' : `${candidate.transshipments} Transshipment(s)`}
            </span>
          </div>

          {/* Balanced Score Gauge Bar */}
          <div className="pt-2 border-t border-stonegrey-100">
            <div className="flex items-center justify-between mb-1">
              <span className="text-[10px] text-harbor-500 uppercase tracking-wider">Multi-Factor Score</span>
              <span className="font-bold text-brass-700">{candidate.balanced_score || candidate.score}/100</span>
            </div>
            <div className="w-full bg-paper-200 h-2 rounded-full overflow-hidden border border-stonegrey-300">
              <div
                className={`h-full ${badgeConfig.accentBg} transition-all duration-500 rounded-full`}
                style={{ width: `${Math.min(100, Math.max(10, candidate.balanced_score || candidate.score))}%` }}
              />
            </div>
          </div>
        </div>

        {/* Action Button */}
        <div className="mt-4 pt-1">
          <Button
            variant={isSelected ? badgeConfig.btnVariant : 'outline'}
            className="w-full text-xs font-bold uppercase tracking-wider py-2.5"
            onClick={() => onSelect(candidate)}
          >
            {isSelected ? (
              <span className="flex items-center space-x-1.5">
                <CheckCircle2 className="w-4 h-4" />
                <span>Selected for Quotation</span>
              </span>
            ) : (
              <span className="flex items-center space-x-1.5">
                <span>Select This Route</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </span>
            )}
          </Button>
        </div>
      </div>
    </div>
  );
};

import React from 'react';
import type { PnLSummary } from '../../types';

interface PnLCardProps {
  summary: PnLSummary | null;
  loading?: boolean;
}

const formatCurrency = (value: number | undefined) => {
  if (value === undefined) return '--';
  const prefix = value >= 0 ? '+' : '';
  return `${prefix}$${value.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
};

const getPnLColor = (value: number | undefined) => {
  if (value === undefined) return 'text-gray-400';
  return value >= 0 ? 'text-green-400' : 'text-red-400';
};

export const PnLCard: React.FC<PnLCardProps> = ({ summary, loading }) => {
  if (loading) {
    return (
      <div className="bg-gray-800 rounded-lg p-6 shadow-lg animate-pulse">
        <div className="h-6 bg-gray-700 rounded w-1/3 mb-4"></div>
        <div className="space-y-3">
          <div className="h-10 bg-gray-700 rounded"></div>
          <div className="h-10 bg-gray-700 rounded"></div>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-gray-800 rounded-lg p-6 shadow-lg">
      <h2 className="text-xl font-semibold text-white mb-4">盈亏统计</h2>

      <div className="grid grid-cols-2 gap-4 mb-4">
        <div className="bg-gray-700 rounded-lg p-4">
          <p className="text-gray-400 text-sm">已实现盈亏</p>
          <p className={`text-2xl font-bold ${getPnLColor(summary?.realized_pnl)}`}>
            {formatCurrency(summary?.realized_pnl)}
          </p>
        </div>

        <div className="bg-gray-700 rounded-lg p-4">
          <p className="text-gray-400 text-sm">未实现盈亏</p>
          <p className={`text-2xl font-bold ${getPnLColor(summary?.unrealized_pnl)}`}>
            {formatCurrency(summary?.unrealized_pnl)}
          </p>
        </div>
      </div>

      <div className="bg-gray-700 rounded-lg p-4 mb-4">
        <p className="text-gray-400 text-sm">总盈亏</p>
        <p className={`text-3xl font-bold ${getPnLColor(summary?.net_pnl)}`}>
          {formatCurrency(summary?.net_pnl)}
        </p>
      </div>

      <div className="grid grid-cols-3 gap-2 text-sm">
        <div className="bg-gray-700/50 rounded p-2">
          <p className="text-gray-500">网格利润</p>
          <p className="text-white font-medium">
            {formatCurrency(summary?.grid_profit)}
          </p>
        </div>

        <div className="bg-gray-700/50 rounded p-2">
          <p className="text-gray-500">手续费</p>
          <p className="text-yellow-400 font-medium">
            -${summary?.total_commission?.toFixed(2) || '0.00'}
          </p>
        </div>

        <div className="bg-gray-700/50 rounded p-2">
          <p className="text-gray-500">成交次数</p>
          <p className="text-white font-medium">
            {summary?.trade_count || 0}
          </p>
        </div>
      </div>
    </div>
  );
};

export default PnLCard;

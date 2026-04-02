import React from 'react';
import type { TradingStatus, RiskStatus } from '../../types';

interface StatusCardProps {
  status: TradingStatus | null;
  riskStatus: RiskStatus | null;
  currentPrice: number | null;
}

const getStateColor = (state: string) => {
  switch (state) {
    case 'RUNNING': return 'text-green-500';
    case 'PAUSED': return 'text-yellow-500';
    case 'STOPPED': return 'text-gray-500';
    case 'ERROR': return 'text-red-500';
    default: return 'text-gray-400';
  }
};

const getStateText = (state: string) => {
  switch (state) {
    case 'RUNNING': return '运行中';
    case 'PAUSED': return '已暂停';
    case 'STOPPED': return '已停止';
    case 'STARTING': return '启动中...';
    case 'STOPPING': return '停止中...';
    case 'ERROR': return '错误';
    default: return state;
  }
};

export const StatusCard: React.FC<StatusCardProps> = ({ status, riskStatus, currentPrice }) => {
  return (
    <div className="bg-gray-800 rounded-lg p-6 shadow-lg">
      <h2 className="text-xl font-semibold text-white mb-4">交易状态</h2>

      <div className="grid grid-cols-2 gap-4">
        <div className="bg-gray-700 rounded-lg p-4">
          <p className="text-gray-400 text-sm">状态</p>
          <p className={`text-2xl font-bold ${getStateColor(status?.state || '')}`}>
            {getStateText(status?.state || 'UNKNOWN')}
          </p>
        </div>

        <div className="bg-gray-700 rounded-lg p-4">
          <p className="text-gray-400 text-sm">BTC 价格</p>
          <p className="text-2xl font-bold text-white">
            ${currentPrice?.toLocaleString(undefined, { minimumFractionDigits: 2 }) || '--'}
          </p>
        </div>

        <div className="bg-gray-700 rounded-lg p-4">
          <p className="text-gray-400 text-sm">锚点价格</p>
          <p className="text-xl font-semibold text-blue-400">
            ${status?.anchor_price?.toLocaleString(undefined, { minimumFractionDigits: 2 }) || '--'}
          </p>
        </div>

        <div className="bg-gray-700 rounded-lg p-4">
          <p className="text-gray-400 text-sm">网格层数</p>
          <p className="text-xl font-semibold text-white">
            {status?.current_levels || 0} / {status?.max_levels || 12}
          </p>
          <div className="w-full bg-gray-600 rounded-full h-2 mt-2">
            <div
              className="bg-blue-500 h-2 rounded-full"
              style={{ width: `${((status?.current_levels || 0) / (status?.max_levels || 12)) * 100}%` }}
            />
          </div>
        </div>

        <div className="bg-gray-700 rounded-lg p-4">
          <p className="text-gray-400 text-sm">BTC 仓位</p>
          <p className="text-xl font-semibold text-white">
            {((riskStatus?.btc_ratio || 0) * 100).toFixed(1)}%
          </p>
          <div className="w-full bg-gray-600 rounded-full h-2 mt-2">
            <div
              className={`h-2 rounded-full ${
                (riskStatus?.btc_ratio || 0) > 0.5 ? 'bg-yellow-500' : 'bg-green-500'
              }`}
              style={{ width: `${(riskStatus?.btc_ratio || 0) * 100}%` }}
            />
          </div>
          <p className="text-gray-500 text-xs mt-1">
            上限: {((riskStatus?.max_btc_ratio || 0.6) * 100).toFixed(0)}%
          </p>
        </div>

        <div className="bg-gray-700 rounded-lg p-4">
          <p className="text-gray-400 text-sm">可用 USDT</p>
          <p className="text-xl font-semibold text-green-400">
            ${riskStatus?.usdt_available?.toLocaleString(undefined, { minimumFractionDigits: 2 }) || '--'}
          </p>
        </div>
      </div>
    </div>
  );
};

export default StatusCard;

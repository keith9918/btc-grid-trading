import React from 'react';
import type { GridLevel } from '../../types';

interface GridVisualizationProps {
  levels: GridLevel[];
  currentPrice: number | null;
  anchorPrice: number | null;
}

const getStatusColor = (status: string) => {
  switch (status) {
    case 'empty': return 'bg-gray-600';
    case 'buy_pending': return 'bg-blue-500';
    case 'holding': return 'bg-yellow-500';
    case 'sell_pending': return 'bg-green-500';
    default: return 'bg-gray-600';
  }
};

const getStatusText = (status: string) => {
  switch (status) {
    case 'empty': return '空闲';
    case 'buy_pending': return '买入挂单';
    case 'holding': return '持仓';
    case 'sell_pending': return '卖出挂单';
    default: return status;
  }
};

export const GridVisualization: React.FC<GridVisualizationProps> = ({
  levels,
  currentPrice,
  anchorPrice,
}) => {
  return (
    <div className="bg-gray-800 rounded-lg p-6 shadow-lg">
      <h2 className="text-xl font-semibold text-white mb-4">网格状态</h2>

      {/* 图例 */}
      <div className="flex flex-wrap gap-4 mb-4 text-sm">
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded bg-gray-600"></div>
          <span className="text-gray-400">空闲</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded bg-blue-500"></div>
          <span className="text-gray-400">买入挂单</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded bg-yellow-500"></div>
          <span className="text-gray-400">持仓</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded bg-green-500"></div>
          <span className="text-gray-400">卖出挂单</span>
        </div>
      </div>

      {/* 当前价格和锚点 */}
      <div className="flex gap-4 mb-4 text-sm">
        {currentPrice && (
          <div className="flex items-center gap-2">
            <div className="w-3 h-0.5 bg-red-500"></div>
            <span className="text-gray-400">当前价: ${currentPrice.toLocaleString()}</span>
          </div>
        )}
        {anchorPrice && (
          <div className="flex items-center gap-2">
            <div className="w-3 h-0.5 bg-purple-500 border-dashed"></div>
            <span className="text-gray-400">锚点: ${anchorPrice.toLocaleString()}</span>
          </div>
        )}
      </div>

      {/* 网格层级列表 */}
      <div className="max-h-96 overflow-y-auto">
        <table className="w-full text-sm">
          <thead className="text-gray-400 border-b border-gray-700 sticky top-0 bg-gray-800">
            <tr>
              <th className="text-left py-2">层级</th>
              <th className="text-right py-2">买入价</th>
              <th className="text-right py-2">卖出价</th>
              <th className="text-right py-2">数量</th>
              <th className="text-center py-2">状态</th>
            </tr>
          </thead>
          <tbody className="text-gray-300">
            {levels.length === 0 ? (
              <tr>
                <td colSpan={5} className="text-center py-8 text-gray-500">
                  暂无网格数据
                </td>
              </tr>
            ) : (
              levels.map((level) => (
                <tr key={level.level} className="border-b border-gray-700/50 hover:bg-gray-700/30">
                  <td className="py-2 font-medium">{level.level}</td>
                  <td className="text-right text-blue-400">${level.buy_price.toFixed(2)}</td>
                  <td className="text-right text-green-400">${level.sell_price.toFixed(2)}</td>
                  <td className="text-right">{level.quantity.toFixed(6)} BTC</td>
                  <td className="text-center">
                    <span className={`inline-block px-2 py-0.5 rounded text-xs ${getStatusColor(level.status)} text-white`}>
                      {getStatusText(level.status)}
                    </span>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default GridVisualization;

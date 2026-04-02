import React, { useState, useEffect } from 'react';
import { useWebSocket, useWSChannel } from './hooks/useWebSocket';
import { useTrading } from './hooks/useTrading';
import * as api from './services/api';

import { StatusCard } from './components/Dashboard/StatusCard';
import { PnLCard } from './components/Dashboard/PnLCard';
import { GridVisualization } from './components/Dashboard/GridVisualization';
import { StartStopButton } from './components/Controls/StartStopButton';

import type { PnLSummary, PriceUpdate, Position } from './types';

function App() {
  // WebSocket连接
  const { isConnected, error: wsError } = useWebSocket();

  // 实时价格
  const priceData = useWSChannel<PriceUpdate | null>('price', null);
  const currentPrice = priceData?.price || null;

  // 交易状态
  const {
    status,
    gridLevels,
    riskStatus,
    loading: tradingLoading,
    error: tradingError,
    startTrading,
    stopTrading,
    pauseTrading,
    resumeTrading,
    refreshData,
  } = useTrading();

  // 盈亏数据
  const [pnlSummary, setPnlSummary] = useState<PnLSummary | null>(null);
  const [position, setPosition] = useState<Position | null>(null);

  // 加载盈亏和仓位数据
  useEffect(() => {
    const fetchData = async () => {
      try {
        const [pnl, pos] = await Promise.all([
          api.getPnLSummary(),
          api.getPosition().catch(() => null),
        ]);
        setPnlSummary(pnl);
        if (pos) setPosition(pos);
      } catch (err) {
        console.error('Failed to fetch data:', err);
      }
    };

    fetchData();

    // 定时刷新
    const interval = setInterval(() => {
      fetchData();
      if (status?.state === 'RUNNING') {
        refreshData();
      }
    }, 5000);

    return () => clearInterval(interval);
  }, [status?.state, refreshData]);

  // 使用WebSocket更新的价格，或者从status获取
  const displayPrice = currentPrice || status?.current_price || null;

  return (
    <div className="min-h-screen bg-gray-900 text-white">
      {/* 顶部导航栏 */}
      <header className="bg-gray-800 border-b border-gray-700 px-6 py-4">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-4">
            <h1 className="text-2xl font-bold text-white">
              BTC 网格交易系统
            </h1>

            {/* 连接状态 */}
            <div className="flex items-center gap-2">
              <div className={`w-2 h-2 rounded-full ${isConnected ? 'bg-green-500' : 'bg-red-500'}`} />
              <span className="text-sm text-gray-400">
                {isConnected ? '已连接' : '未连接'}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-4">
            {/* 当前价格 */}
            <div className="text-right">
              <p className="text-xs text-gray-400">BTC/USDT</p>
              <p className="text-xl font-bold text-white">
                ${displayPrice?.toLocaleString(undefined, { minimumFractionDigits: 2 }) || '--'}
              </p>
            </div>

            {/* 刷新按钮 */}
            <button
              onClick={refreshData}
              className="p-2 text-gray-400 hover:text-white hover:bg-gray-700 rounded-lg transition-colors"
              title="刷新"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
              </svg>
            </button>

            {/* 启动/停止按钮 */}
            <StartStopButton
              state={status?.state || 'STOPPED'}
              onStart={startTrading}
              onStop={stopTrading}
              onPause={pauseTrading}
              onResume={resumeTrading}
            />
          </div>
        </div>
      </header>

      {/* 错误提示 */}
      {(wsError || tradingError) && (
        <div className="max-w-7xl mx-auto px-6 py-2">
          <div className="bg-red-500/20 border border-red-500 rounded-lg p-3 text-red-400">
            {wsError || tradingError}
          </div>
        </div>
      )}

      {/* 主内容区 */}
      <main className="max-w-7xl mx-auto px-6 py-6">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* 左侧 - 状态和盈亏 */}
          <div className="lg:col-span-1 space-y-6">
            <StatusCard
              status={status}
              riskStatus={riskStatus}
              currentPrice={displayPrice}
            />

            <PnLCard
              summary={pnlSummary}
              loading={tradingLoading}
            />

            {/* 仓位信息 */}
            <div className="bg-gray-800 rounded-lg p-6 shadow-lg">
              <h2 className="text-xl font-semibold text-white mb-4">仓位信息</h2>

              <div className="space-y-3">
                <div className="flex justify-between">
                  <span className="text-gray-400">BTC 余额</span>
                  <span className="text-white font-medium">
                    {position?.btc_total?.toFixed(6) || '0.000000'} BTC
                  </span>
                </div>

                <div className="flex justify-between">
                  <span className="text-gray-400">USDT 余额</span>
                  <span className="text-white font-medium">
                    ${position?.usdt_total?.toLocaleString(undefined, { minimumFractionDigits: 2 }) || '0.00'}
                  </span>
                </div>

                <div className="flex justify-between">
                  <span className="text-gray-400">总资产</span>
                  <span className="text-white font-medium">
                    ${position?.total_value_usdt?.toLocaleString(undefined, { minimumFractionDigits: 2 }) || '0.00'}
                  </span>
                </div>

                <div className="flex justify-between">
                  <span className="text-gray-400">平均买入价</span>
                  <span className="text-white font-medium">
                    ${position?.avg_buy_price?.toLocaleString(undefined, { minimumFractionDigits: 2 }) || '--'}
                  </span>
                </div>

                <div className="pt-2 border-t border-gray-700">
                  <div className="flex justify-between">
                    <span className="text-gray-400">未实现盈亏</span>
                    <span className={`font-medium ${(position?.unrealized_pnl || 0) >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                      {(position?.unrealized_pnl || 0) >= 0 ? '+' : ''}
                      ${position?.unrealized_pnl?.toFixed(2) || '0.00'}
                      <span className="text-xs ml-1">
                        ({position?.unrealized_pnl_percent?.toFixed(2) || '0.00'}%)
                      </span>
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* 右侧 - 网格可视化 */}
          <div className="lg:col-span-2">
            <GridVisualization
              levels={gridLevels}
              currentPrice={displayPrice}
              anchorPrice={status?.anchor_price || null}
            />
          </div>
        </div>
      </main>

      {/* 底部状态栏 */}
      <footer className="fixed bottom-0 left-0 right-0 bg-gray-800 border-t border-gray-700 px-6 py-2">
        <div className="max-w-7xl mx-auto flex items-center justify-between text-sm">
          <div className="flex items-center gap-4 text-gray-400">
            <span>网格: {status?.current_levels || 0}/{status?.max_levels || 12}</span>
            <span>BTC仓位: {((riskStatus?.btc_ratio || 0) * 100).toFixed(1)}%</span>
            <span>可用USDT: ${riskStatus?.usdt_available?.toFixed(2) || '0.00'}</span>
          </div>
          <div className="text-gray-500">
            BTC Grid Trading System v1.0.0
          </div>
        </div>
      </footer>
    </div>
  );
}

export default App;

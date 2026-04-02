import { useState, useEffect, useCallback } from 'react';
import * as api from '../services/api';
import { wsService } from '../services/websocket';
import type { TradingStatus, GridLevel, RiskStatus } from '../types';

export function useTrading() {
  const [status, setStatus] = useState<TradingStatus | null>(null);
  const [gridLevels, setGridLevels] = useState<GridLevel[]>([]);
  const [riskStatus, setRiskStatus] = useState<RiskStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // 初始加载
  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true);
        const [statusData, levelsData, riskData] = await Promise.all([
          api.getTradingStatus(),
          api.getGridLevels(),
          api.getRiskStatus(),
        ]);
        setStatus(statusData);
        setGridLevels(levelsData);
        setRiskStatus(riskData);
        setError(null);
      } catch (err) {
        setError('Failed to fetch trading data');
      } finally {
        setLoading(false);
      }
    };

    fetchData();

    // WebSocket更新
    const unsubStatus = wsService.on('status', (data) => {
      setStatus((prev) => ({ ...prev, ...data }));
    });

    return () => {
      unsubStatus();
    };
  }, []);

  const startTrading = useCallback(async (params?: {
    anchor_price?: number;
    grid_amount_usdt?: number;
    grid_spacing_percent?: number;
    max_levels?: number;
  }) => {
    try {
      setLoading(true);
      const result = await api.startTrading(params);
      setStatus(result);

      // 刷新网格数据
      const levels = await api.getGridLevels();
      setGridLevels(levels);

      return result;
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to start trading');
      throw err;
    } finally {
      setLoading(false);
    }
  }, []);

  const stopTrading = useCallback(async (cancelOrders: boolean = false) => {
    try {
      setLoading(true);
      const result = await api.stopTrading(cancelOrders);
      setStatus(result);
      return result;
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to stop trading');
      throw err;
    } finally {
      setLoading(false);
    }
  }, []);

  const pauseTrading = useCallback(async () => {
    try {
      await api.pauseTrading();
      setStatus((prev) => prev ? { ...prev, is_trading_enabled: false, state: 'PAUSED' } : null);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to pause trading');
      throw err;
    }
  }, []);

  const resumeTrading = useCallback(async () => {
    try {
      await api.resumeTrading();
      setStatus((prev) => prev ? { ...prev, is_trading_enabled: true, state: 'RUNNING' } : null);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to resume trading');
      throw err;
    }
  }, []);

  const refreshData = useCallback(async () => {
    try {
      const [statusData, levelsData, riskData] = await Promise.all([
        api.getTradingStatus(),
        api.getGridLevels(),
        api.getRiskStatus(),
      ]);
      setStatus(statusData);
      setGridLevels(levelsData);
      setRiskStatus(riskData);
    } catch (err) {
      console.error('Failed to refresh data:', err);
    }
  }, []);

  return {
    status,
    gridLevels,
    riskStatus,
    loading,
    error,
    startTrading,
    stopTrading,
    pauseTrading,
    resumeTrading,
    refreshData,
  };
}

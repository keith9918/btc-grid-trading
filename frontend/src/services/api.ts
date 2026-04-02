import axios from 'axios';
import type {
  TradingStatus,
  GridLevel,
  Order,
  Position,
  PnLSummary,
  RiskStatus,
} from '../types';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api';

const client = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// 交易控制
export async function startTrading(params?: {
  anchor_price?: number;
  grid_amount_usdt?: number;
  grid_spacing_percent?: number;
  max_levels?: number;
}): Promise<TradingStatus> {
  const response = await client.post('/trading/start', params || {});
  return response.data;
}

export async function stopTrading(cancelOrders: boolean = false): Promise<TradingStatus> {
  const response = await client.post('/trading/stop', { cancel_orders: cancelOrders });
  return response.data;
}

export async function pauseTrading(): Promise<{ message: string; state: string }> {
  const response = await client.post('/trading/pause');
  return response.data;
}

export async function resumeTrading(): Promise<{ message: string; state: string }> {
  const response = await client.post('/trading/resume');
  return response.data;
}

export async function getTradingStatus(): Promise<TradingStatus> {
  const response = await client.get('/trading/status');
  return response.data;
}

export async function getGridLevels(): Promise<GridLevel[]> {
  const response = await client.get('/trading/grid-levels');
  return response.data;
}

export async function getRiskStatus(): Promise<RiskStatus> {
  const response = await client.get('/trading/risk-status');
  return response.data;
}

// 订单管理
export async function getOpenOrders(): Promise<Order[]> {
  const response = await client.get('/orders/open');
  return response.data;
}

export async function cancelOrder(orderId: string): Promise<{ message: string }> {
  const response = await client.delete(`/orders/${orderId}`);
  return response.data;
}

export async function cancelAllOrders(): Promise<{ canceled_count: number }> {
  const response = await client.delete('/orders');
  return response.data;
}

// 仓位查询
export async function getPosition(): Promise<Position> {
  const response = await client.get('/positions');
  return response.data;
}

export async function syncPosition(): Promise<{ message: string }> {
  const response = await client.post('/positions/sync');
  return response.data;
}

// 统计数据
export async function getPnLSummary(): Promise<PnLSummary> {
  const response = await client.get('/statistics/summary');
  return response.data;
}

export async function getPerformance(): Promise<{
  total_realized_pnl: number;
  total_unrealized_pnl: number;
  total_pnl: number;
  completed_grids: number;
  avg_profit_per_grid: number;
}> {
  const response = await client.get('/statistics/performance');
  return response.data;
}

export default {
  startTrading,
  stopTrading,
  pauseTrading,
  resumeTrading,
  getTradingStatus,
  getGridLevels,
  getRiskStatus,
  getOpenOrders,
  cancelOrder,
  cancelAllOrders,
  getPosition,
  syncPosition,
  getPnLSummary,
  getPerformance,
};

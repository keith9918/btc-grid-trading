// 交易相关类型
export type TradingState = 'STOPPED' | 'STARTING' | 'RUNNING' | 'PAUSED' | 'STOPPING' | 'ERROR';
export type OrderSide = 'BUY' | 'SELL';
export type OrderStatus = 'PENDING' | 'OPEN' | 'PARTIALLY_FILLED' | 'FILLED' | 'CANCELED';
export type GridLevelStatus = 'empty' | 'buy_pending' | 'holding' | 'sell_pending';

export interface TradingStatus {
  state: TradingState;
  current_price: number | null;
  anchor_price: number | null;
  current_levels: number;
  max_levels: number;
  is_trading_enabled: boolean;
  uptime_seconds?: number;
  started_at?: string;
}

export interface GridLevel {
  level: number;
  buy_price: number;
  sell_price: number;
  quantity: number;
  status: GridLevelStatus;
  order_id?: string;
}

export interface Order {
  order_id: string;
  client_order_id?: string;
  symbol: string;
  side: OrderSide;
  price: number;
  quantity: number;
  filled_quantity: number;
  status: OrderStatus;
  grid_level: number;
  created_at: string;
}

export interface Position {
  btc_balance: number;
  btc_locked: number;
  btc_total: number;
  usdt_balance: number;
  usdt_locked: number;
  usdt_total: number;
  btc_value_usdt: number;
  total_value_usdt: number;
  btc_ratio: number;
  avg_buy_price?: number;
  current_price: number;
  unrealized_pnl: number;
  unrealized_pnl_percent: number;
}

export interface PnLSummary {
  total_buy_value: number;
  total_sell_value: number;
  total_commission: number;
  realized_pnl: number;
  unrealized_pnl: number;
  net_pnl: number;
  grid_profit: number;
  trade_count: number;
  win_rate: number;
}

export interface RiskStatus {
  is_trading_enabled: boolean;
  current_levels: number;
  max_levels: number;
  btc_ratio: number;
  max_btc_ratio: number;
  ratio_usage: number;
  available_levels: number;
  usdt_available: number;
}

export interface PriceUpdate {
  price: number;
  bid: number;
  ask: number;
}

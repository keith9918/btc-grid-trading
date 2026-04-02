import React, { useState } from 'react';
import type { TradingState } from '../../types';

interface StartStopButtonProps {
  state: TradingState;
  onStart: () => Promise<void>;
  onStop: (cancelOrders: boolean) => Promise<void>;
  onPause: () => Promise<void>;
  onResume: () => Promise<void>;
}

export const StartStopButton: React.FC<StartStopButtonProps> = ({
  state,
  onStart,
  onStop,
  onPause,
  onResume,
}) => {
  const [loading, setLoading] = useState(false);
  const [showStopConfirm, setShowStopConfirm] = useState(false);

  const handleStart = async () => {
    setLoading(true);
    try {
      await onStart();
    } finally {
      setLoading(false);
    }
  };

  const handleStop = async (cancelOrders: boolean) => {
    setLoading(true);
    setShowStopConfirm(false);
    try {
      await onStop(cancelOrders);
    } finally {
      setLoading(false);
    }
  };

  const handlePause = async () => {
    setLoading(true);
    try {
      await onPause();
    } finally {
      setLoading(false);
    }
  };

  const handleResume = async () => {
    setLoading(true);
    try {
      await onResume();
    } finally {
      setLoading(false);
    }
  };

  const isRunning = state === 'RUNNING';
  const isPaused = state === 'PAUSED';
  const isStopped = state === 'STOPPED';
  const isTransitioning = state === 'STARTING' || state === 'STOPPING';

  return (
    <div className="flex items-center gap-3">
      {isStopped && (
        <button
          onClick={handleStart}
          disabled={loading || isTransitioning}
          className="px-6 py-3 bg-green-600 hover:bg-green-700 disabled:bg-gray-600 disabled:cursor-not-allowed text-white font-semibold rounded-lg transition-colors flex items-center gap-2"
        >
          {loading ? '启动中...' : '启动交易'}
        </button>
      )}

      {isRunning && (
        <>
          <button
            onClick={handlePause}
            disabled={loading}
            className="px-4 py-3 bg-yellow-600 hover:bg-yellow-700 disabled:bg-gray-600 text-white font-semibold rounded-lg transition-colors"
          >
            暂停
          </button>

          <button
            onClick={() => setShowStopConfirm(true)}
            disabled={loading}
            className="px-4 py-3 bg-red-600 hover:bg-red-700 disabled:bg-gray-600 text-white font-semibold rounded-lg transition-colors"
          >
            停止
          </button>
        </>
      )}

      {isPaused && (
        <>
          <button
            onClick={handleResume}
            disabled={loading}
            className="px-4 py-3 bg-green-600 hover:bg-green-700 disabled:bg-gray-600 text-white font-semibold rounded-lg transition-colors"
          >
            恢复
          </button>

          <button
            onClick={() => setShowStopConfirm(true)}
            disabled={loading}
            className="px-4 py-3 bg-red-600 hover:bg-red-700 disabled:bg-gray-600 text-white font-semibold rounded-lg transition-colors"
          >
            停止
          </button>
        </>
      )}

      {isTransitioning && (
        <div className="px-6 py-3 bg-gray-600 text-white font-semibold rounded-lg flex items-center gap-2">
          <svg className="w-5 h-5 animate-spin" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
          </svg>
          {state === 'STARTING' ? '启动中...' : '停止中...'}
        </div>
      )}

      {/* 停止确认对话框 */}
      {showStopConfirm && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-gray-800 rounded-lg p-6 max-w-md w-full mx-4">
            <h3 className="text-xl font-semibold text-white mb-4">停止交易</h3>
            <p className="text-gray-400 mb-6">
              是否在停止时撤销所有挂单？
            </p>
            <div className="flex flex-col gap-3">
              <button
                onClick={() => handleStop(true)}
                className="w-full px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg transition-colors"
              >
                停止并撤销所有挂单
              </button>
              <button
                onClick={() => handleStop(false)}
                className="w-full px-4 py-2 bg-yellow-600 hover:bg-yellow-700 text-white rounded-lg transition-colors"
              >
                停止但保留挂单
              </button>
              <button
                onClick={() => setShowStopConfirm(false)}
                className="w-full px-4 py-2 bg-gray-600 hover:bg-gray-700 text-white rounded-lg transition-colors"
              >
                取消
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default StartStopButton;

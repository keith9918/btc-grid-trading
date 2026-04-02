import { useState, useEffect, useCallback } from 'react';
import { wsService } from '../services/websocket';

export function useWebSocket() {
  const [isConnected, setIsConnected] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const connect = async () => {
      try {
        await wsService.connect();
        setIsConnected(true);
        setError(null);
      } catch (err) {
        setError('Failed to connect to WebSocket');
        setIsConnected(false);
      }
    };

    connect();

    const unsubConnected = wsService.on('connected', () => {
      setIsConnected(true);
      setError(null);
    });

    return () => {
      unsubConnected();
      wsService.disconnect();
    };
  }, []);

  return { isConnected, error };
}

export function useWSChannel<T>(channel: string, initialValue: T): T {
  const [data, setData] = useState<T>(initialValue);

  useEffect(() => {
    const unsubscribe = wsService.on(channel, (newData: T) => {
      setData(newData);
    });

    return unsubscribe;
  }, [channel]);

  return data;
}

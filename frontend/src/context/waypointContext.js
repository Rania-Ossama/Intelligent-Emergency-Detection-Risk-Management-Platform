import { createContext, useContext } from 'react';
export const WaypointContext = createContext(null);
export function useWaypoint() {
  const value = useContext(WaypointContext);
  if (!value) throw new Error('WaypointProvider is required');
  return value;
}

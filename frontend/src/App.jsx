import AppRoutes from './routes/AppRoutes';
import WaypointProvider from './context/WaypointProvider';
export default function App() {
  return <WaypointProvider><AppRoutes /></WaypointProvider>;
}

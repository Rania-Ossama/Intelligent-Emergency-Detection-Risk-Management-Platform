import { Routes, Route } from "react-router";

import HomePage from "../features/home/pages/HomePage";
import FindPage from "../features/find/pages/FindPage";
import RequestPage from "../features/request/pages/RequestPage";
import NotFoundPage from "./NotFoundPage";

function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="/find" element={<FindPage />} />
      <Route path="/request" element={<RequestPage />} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}

export default AppRoutes;
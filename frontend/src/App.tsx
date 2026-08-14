import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import ConfirmPage from "./pages/ConfirmPage";
import DonePage from "./pages/DonePage";
import PickPage from "./pages/PickPage";
import ReviewPage from "./pages/ReviewPage";
import ScanPage from "./pages/ScanPage";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<PickPage />} />
        <Route path="/job/:jobId/scan" element={<ScanPage />} />
        <Route path="/job/:jobId/review" element={<ReviewPage />} />
        <Route path="/job/:jobId/confirm" element={<ConfirmPage />} />
        <Route path="/job/:jobId/done" element={<DonePage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

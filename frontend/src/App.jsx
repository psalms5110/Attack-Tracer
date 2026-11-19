import React from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import Layout from './components/Layout';
import DashboardContent from './components/DashboardContent';
import EmptyState from './components/EmptyState';
import ErrorState from './components/ErrorState';
import EventListPage from './pages/EventListPage';
import EventDetailPage from './pages/EventDetailPage';
import DetectionListPage from './pages/DetectionListPage';
import DetectionDetailPage from './pages/DetectionDetailPage';

export default function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<DashboardContent />} />
          <Route path="/events" element={<EventListPage />} />
          <Route path="/events/:eventId" element={<EventDetailPage />} />
          <Route path="/detections" element={<DetectionListPage />} />
          <Route path="/detections/:detectionId" element={<DetectionDetailPage />} />
          {/* Phase 6 */}
          <Route path="/incidents/*" element={<EmptyState message="Incidents view is not available yet." />} />
          <Route path="*" element={<ErrorState message="Resource not found" />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}

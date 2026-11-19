import React from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import Layout from './components/Layout';
import DashboardContent from './components/DashboardContent';
import ErrorState from './components/ErrorState';
import EventListPage from './pages/EventListPage';
import EventDetailPage from './pages/EventDetailPage';
import DetectionListPage from './pages/DetectionListPage';
import DetectionDetailPage from './pages/DetectionDetailPage';
import IncidentListPage from './pages/IncidentListPage';
import IncidentDetailPage from './pages/IncidentDetailPage';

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
          <Route path="/incidents" element={<IncidentListPage />} />
          <Route path="/incidents/:incidentId" element={<IncidentDetailPage />} />
          <Route path="*" element={<ErrorState message="Resource not found" />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}

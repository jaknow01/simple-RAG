import { Routes, Route, Navigate } from "react-router-dom"
import { Toaster } from "@/components/ui/toaster"
import { MainLayout } from "@/components/layout/main-layout"
import DashboardPage from "@/pages/dashboard"
import DatasetsPage from "@/pages/datasets/index"
import DatasetDetailPage from "@/pages/datasets/detail"
import ConfigsPage from "@/pages/configs/index"
import ConfigDetailPage from "@/pages/configs/detail"
import IndexesPage from "@/pages/indexes/index"
import IndexDetailPage from "@/pages/indexes/detail"
import ChatPage from "@/pages/chat"
import EvaluationsPage from "@/pages/evaluations/index"
import EvaluationDetailPage from "@/pages/evaluations/detail"
import JobsPage from "@/pages/jobs"

function App() {
  return (
    <>
      <Routes>
        <Route path="/" element={<MainLayout />}>
          <Route index element={<Navigate to="/dashboard" replace />} />
          <Route path="dashboard" element={<DashboardPage />} />
          <Route path="datasets" element={<DatasetsPage />} />
          <Route path="datasets/:id" element={<DatasetDetailPage />} />
          <Route path="configs" element={<ConfigsPage />} />
          <Route path="configs/:id" element={<ConfigDetailPage />} />
          <Route path="indexes" element={<IndexesPage />} />
          <Route path="indexes/:id" element={<IndexDetailPage />} />
          <Route path="chat" element={<ChatPage />} />
          <Route path="evaluations" element={<EvaluationsPage />} />
          <Route path="evaluations/:id" element={<EvaluationDetailPage />} />
          <Route path="jobs" element={<JobsPage />} />
        </Route>
      </Routes>
      <Toaster />
    </>
  )
}

export default App

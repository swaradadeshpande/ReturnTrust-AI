import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "@/context/AuthContext";
import { ToastProvider } from "@/context/ToastContext";
import { AppLayout } from "@/layouts/AppLayout";
import { ProtectedRoute } from "@/routes/ProtectedRoute";
import { CardSkeleton } from "@/components/ui/Skeleton";
import { NAV } from "@/routes/nav";
import LoginPage from "@/pages/LoginPage";
import NotFoundPage from "@/pages/NotFoundPage";

const DashboardPage = lazy(() => import("@/pages/DashboardPage"));
const ReturnsPage = lazy(() => import("@/pages/ReturnsPage"));
const AssessPage = lazy(() => import("@/pages/AssessPage"));
const ExplainPage = lazy(() => import("@/pages/ExplainPage"));
const CasesPage = lazy(() => import("@/pages/CasesPage"));
const CaseDetailPage = lazy(() => import("@/pages/CaseDetailPage"));
const ReviewQueuePage = lazy(() => import("@/pages/ReviewQueuePage"));
const CustomersPage = lazy(() => import("@/pages/CustomersPage"));
const CustomerDetailPage = lazy(() => import("@/pages/CustomerDetailPage"));
const NetworkPage = lazy(() => import("@/pages/NetworkPage"));
const PolicyPage = lazy(() => import("@/pages/PolicyPage"));
const WhatIfPage = lazy(() => import("@/pages/WhatIfPage"));
const MonitoringPage = lazy(() => import("@/pages/MonitoringPage"));
const AuditPage = lazy(() => import("@/pages/AuditPage"));
const UsersPage = lazy(() => import("@/pages/UsersPage"));

/** First page the signed-in user is allowed to see (reviewers land on the dashboard too, but be safe). */
function Home() {
  const { can } = useAuth();
  if (can("analytics:read")) return <DashboardPage />;
  const first = NAV.find((n) => can(n.permission));
  return first ? <Navigate to={first.to} replace /> : <NotFoundPage />;
}

export default function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <Suspense fallback={<CardSkeleton height="h-48" />}>
            <Routes>
              <Route path="/login" element={<LoginPage />} />
              <Route element={<ProtectedRoute />}>
                <Route element={<AppLayout />}>
                  <Route index element={<Home />} />
                  <Route element={<ProtectedRoute permission="returns:read" />}><Route path="returns" element={<ReturnsPage />} /></Route>
                  <Route element={<ProtectedRoute permission="returns:score" />}><Route path="assess" element={<AssessPage />} /></Route>
                  <Route element={<ProtectedRoute permission="cases:read" />}>
                    <Route path="explain" element={<ExplainPage />} />
                    <Route path="explain/:caseId" element={<ExplainPage />} />
                    <Route path="cases" element={<CasesPage />} />
                    <Route path="cases/:caseId" element={<CaseDetailPage />} />
                  </Route>
                  <Route element={<ProtectedRoute permission="review:decide" />}><Route path="review" element={<ReviewQueuePage />} /></Route>
                  <Route element={<ProtectedRoute permission="customers:read" />}>
                    <Route path="customers" element={<CustomersPage />} />
                    <Route path="customers/:customerId" element={<CustomerDetailPage />} />
                  </Route>
                  <Route element={<ProtectedRoute permission="intel:read" />}><Route path="network" element={<NetworkPage />} /></Route>
                  <Route element={<ProtectedRoute permission="simulator:use" />}>
                    <Route path="policy" element={<PolicyPage />} />
                    <Route path="what-if" element={<WhatIfPage />} />
                  </Route>
                  <Route element={<ProtectedRoute permission="model:read" />}><Route path="monitoring" element={<MonitoringPage />} /></Route>
                  <Route element={<ProtectedRoute permission="audit:read" />}><Route path="audit" element={<AuditPage />} /></Route>
                  <Route element={<ProtectedRoute permission="users:manage" />}><Route path="users" element={<UsersPage />} /></Route>
                  <Route path="*" element={<NotFoundPage />} />
                </Route>
              </Route>
            </Routes>
          </Suspense>
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
  );
}

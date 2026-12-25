import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "@/context/AuthContext";
import { AccessDenied } from "@/components/ui/States";
import { CardSkeleton } from "@/components/ui/Skeleton";
import type { Permission } from "@/types/api";

/** Requires a signed-in user; optionally a specific permission (otherwise shows an access-denied state). */
export function ProtectedRoute({ permission }: { permission?: Permission }) {
  const { user, initializing, can } = useAuth();
  const location = useLocation();
  if (initializing) return <CardSkeleton height="h-40" />;
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  if (permission && !can(permission)) return <AccessDenied />;
  return <Outlet />;
}

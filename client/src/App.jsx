import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { useAuth } from './context/AuthContext';

import AppLayout from './components/layout/AppLayout';

// Auth Pages
import LoginPage from './pages/auth/LoginPage';
import RegisterPage from './pages/auth/RegisterPage';

// Admin Pages
import AdminDashboard from './pages/admin/AdminDashboard';
import MedicineCatalog from './pages/admin/MedicineCatalog';
import CategoryManagement from './pages/admin/CategoryManagement';
import SupplierManagement from './pages/admin/SupplierManagement';
import BatchInventory from './pages/admin/BatchInventory';
import PurchaseManagement from './pages/admin/PurchaseManagement';
import SalesRecords from './pages/admin/SalesRecords';
import ReturnsManagement from './pages/admin/ReturnsManagement';
import ReportsAnalytics from './pages/admin/ReportsAnalytics';
import AuditLogs from './pages/admin/AuditLogs';
import UserManagement from './pages/admin/UserManagement';

// Staff Pages
import StaffDashboard from './pages/staff/StaffDashboard';
import PointOfSale from './pages/staff/PointOfSale';
import StockAlerts from './pages/staff/StockAlerts';

// Customer Pages
import CustomerShop from './pages/customer/CustomerShop';
import CartPage from './pages/customer/CartPage';
import MyOrders from './pages/customer/MyOrders';

// Shared Pages
import PharmacyCalendar from './pages/common/PharmacyCalendar';

// Protected Route Component
const ProtectedRoute = ({ children, allowedRoles }) => {
  const { user, role, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="w-8 h-8 border-4 border-brand-500 border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (allowedRoles && !allowedRoles.includes(role)) {
    // If unauthorized, redirect to their home portal
    if (role === 'admin') return <Navigate to="/admin/dashboard" replace />;
    if (role === 'staff') return <Navigate to="/staff/dashboard" replace />;
    return <Navigate to="/shop" replace />;
  }

  return children;
};

// Root index redirector
const RootRedirect = () => {
  const { user, role, isLoading } = useAuth();

  if (isLoading) return null;
  if (!user) return <Navigate to="/login" replace />;
  if (role === 'admin') return <Navigate to="/admin/dashboard" replace />;
  if (role === 'staff') return <Navigate to="/staff/dashboard" replace />;
  return <Navigate to="/shop" replace />;
};

function App() {
  return (
    <Routes>
      {/* Public Auth Routes */}
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      {/* Main Layout wrapper for Application Pages */}
      <Route element={<AppLayout />}>
        <Route path="/" element={<RootRedirect />} />

        {/* Admin Routes */}
        <Route
          path="/admin/dashboard"
          element={
            <ProtectedRoute allowedRoles={['admin']}>
              <AdminDashboard />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/medicines"
          element={
            <ProtectedRoute allowedRoles={['admin', 'staff']}>
              <MedicineCatalog />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/categories"
          element={
            <ProtectedRoute allowedRoles={['admin']}>
              <CategoryManagement />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/suppliers"
          element={
            <ProtectedRoute allowedRoles={['admin']}>
              <SupplierManagement />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/inventory"
          element={
            <ProtectedRoute allowedRoles={['admin', 'staff']}>
              <BatchInventory />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/purchases"
          element={
            <ProtectedRoute allowedRoles={['admin']}>
              <PurchaseManagement />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/sales"
          element={
            <ProtectedRoute allowedRoles={['admin', 'staff']}>
              <SalesRecords />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/returns"
          element={
            <ProtectedRoute allowedRoles={['admin', 'staff']}>
              <ReturnsManagement />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/reports"
          element={
            <ProtectedRoute allowedRoles={['admin']}>
              <ReportsAnalytics />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/audit-logs"
          element={
            <ProtectedRoute allowedRoles={['admin']}>
              <AuditLogs />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/users"
          element={
            <ProtectedRoute allowedRoles={['admin']}>
              <UserManagement />
            </ProtectedRoute>
          }
        />

        {/* Staff Routes */}
        <Route
          path="/staff/dashboard"
          element={
            <ProtectedRoute allowedRoles={['staff', 'admin']}>
              <StaffDashboard />
            </ProtectedRoute>
          }
        />
        <Route
          path="/staff/pos"
          element={
            <ProtectedRoute allowedRoles={['staff', 'admin']}>
              <PointOfSale />
            </ProtectedRoute>
          }
        />
        <Route
          path="/staff/inventory"
          element={
            <ProtectedRoute allowedRoles={['staff', 'admin']}>
              <BatchInventory />
            </ProtectedRoute>
          }
        />
        <Route
          path="/staff/alerts"
          element={
            <ProtectedRoute allowedRoles={['staff', 'admin']}>
              <StockAlerts />
            </ProtectedRoute>
          }
        />

        {/* Customer Routes */}
        <Route path="/shop" element={<CustomerShop />} />
        <Route path="/cart" element={<CartPage />} />
        <Route
          path="/my-orders"
          element={
            <ProtectedRoute allowedRoles={['customer', 'admin', 'staff']}>
              <MyOrders />
            </ProtectedRoute>
          }
        />
        <Route
          path="/my-invoices"
          element={
            <ProtectedRoute allowedRoles={['customer', 'admin', 'staff']}>
              <MyOrders />
            </ProtectedRoute>
          }
        />
        <Route
          path="/calendar"
          element={
            <ProtectedRoute allowedRoles={['admin', 'staff', 'customer']}>
              <PharmacyCalendar />
            </ProtectedRoute>
          }
        />
      </Route>

      {/* Fallback */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default App;

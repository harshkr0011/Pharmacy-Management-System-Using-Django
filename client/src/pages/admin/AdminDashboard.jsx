import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import api from '../../services/api';
import StatCard from '../../components/common/StatCard';
import InvoiceModal from '../../components/common/InvoiceModal';
import Badge from '../../components/common/Badge';
import {
  Pill,
  Truck,
  IndianRupee,
  Package,
  AlertTriangle,
  Clock,
  ArrowRight,
  TrendingUp,
  Receipt,
  Eye,
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';

const AdminDashboard = () => {
  const [stats, setStats] = useState(null);
  const [salesReport, setSalesReport] = useState(null);
  const [alerts, setAlerts] = useState(null);
  const [recentSales, setRecentSales] = useState([]);
  const [selectedInvoice, setSelectedInvoice] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchDashboardData = async () => {
      try {
        const [dashRes, salesRes, alertRes, recentSalesRes] = await Promise.all([
          api.get('/reports/dashboard'),
          api.get('/reports/sales?days=14'),
          api.get('/inventory/alerts'),
          api.get('/sales?limit=5'),
        ]);

        if (dashRes.data?.success) setStats(dashRes.data.stats);
        if (salesRes.data?.success) setSalesReport(salesRes.data);
        if (alertRes.data?.success) setAlerts(alertRes.data);
        if (recentSalesRes.data?.success) setRecentSales(recentSalesRes.data.sales);
      } catch (err) {
        console.error('Failed to load dashboard data:', err);
      } finally {
        setIsLoading(false);
      }
    };
    fetchDashboardData();
  }, []);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="w-8 h-8 border-4 border-brand-500 border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }

  const alertSummary = stats?.alertsSummary || alerts?.summary || {};

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight">Executive Dashboard</h1>
          <p className="text-sm text-slate-500 font-medium">
            Real-time pharmacy metrics, FEFO batch analytics, and inventory health
          </p>
        </div>
        <div className="flex flex-col xs:flex-row items-stretch xs:items-center gap-2 sm:gap-2.5">
          <Link
            to="/admin/purchases"
            className="px-3.5 py-2.5 bg-white border border-slate-200 text-slate-700 rounded-xl text-xs font-bold hover:bg-slate-50 transition-colors shadow-sm text-center btn-tactile"
          >
            + Record Purchase
          </Link>
          <Link
            to="/staff/pos"
            className="px-4 py-2.5 bg-brand-600 text-white rounded-xl text-xs font-bold hover:bg-brand-700 transition-colors shadow-sm flex items-center justify-center gap-1.5 btn-tactile"
          >
            Launch POS <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      </div>

      {/* 6 Key KPI Cards (Phone: 1 col, Small: 2 col, Laptop: 3 col, Ultrawide: 6 col) */}
      <div className="grid grid-cols-1 xs:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-6 gap-3 sm:gap-4 3xl:gap-5">
        <StatCard
          title="Total Medicines"
          value={stats?.totalMedicines ?? 0}
          subtitle="Catalog master"
          icon={Pill}
          color="brand"
        />
        <StatCard
          title="Active Suppliers"
          value={stats?.totalSuppliers ?? 0}
          subtitle="Verified vendors"
          icon={Truck}
          color="blue"
        />
        <StatCard
          title="Today's Sales"
          value={`₹${stats?.todaySales?.toFixed(2) ?? '0.00'}`}
          subtitle={`${stats?.todayOrdersCount ?? 0} completed orders`}
          icon={IndianRupee}
          color="emerald"
        />
        <StatCard
          title="Stock Valuation"
          value={`₹${stats?.totalInventoryCost?.toFixed(2) ?? '0.00'}`}
          subtitle="Total recorded cost"
          icon={Package}
          color="purple"
        />
        <StatCard
          title="Low-Stock Alerts"
          value={alertSummary?.lowStockCount ?? 0}
          subtitle="Below reorder level"
          icon={AlertTriangle}
          color={alertSummary?.lowStockCount > 0 ? 'amber' : 'slate'}
        />
        <StatCard
          title="Near Expiry"
          value={(alertSummary?.criticalCount ?? 0) + (alertSummary?.expiredCount ?? 0)}
          subtitle={`${alertSummary?.expiredCount ?? 0} already expired`}
          icon={Clock}
          color={(alertSummary?.expiredCount ?? 0) > 0 ? 'rose' : 'amber'}
        />
      </div>

      {/* Main Grid: Sales Chart & Actionable Alerts */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Sales Trend Chart (2 columns) */}
        <div className="lg:col-span-2 bg-white p-4 sm:p-6 rounded-2xl border border-slate-200/80 shadow-sm">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-5">
            <div>
              <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                <TrendingUp className="w-4 h-4 text-brand-600 shrink-0" /> Revenue &amp; Sales Analytics (Past 14 Days)
              </h2>
              <p className="text-xs text-slate-500">Daily gross revenue from completed sales transactions</p>
            </div>
            <Link to="/admin/reports" className="text-xs font-semibold text-brand-600 hover:text-brand-700 shrink-0">
              Detailed Reports &rarr;
            </Link>
          </div>

          <div className="h-64 w-full">
            {salesReport?.timeSeries && salesReport.timeSeries.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={salesReport.timeSeries} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <defs>
                    <linearGradient id="salesGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#10b981" stopOpacity={0.25} />
                      <stop offset="95%" stopColor="#10b981" stopOpacity={0.0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                  <XAxis dataKey="_id" tick={{ fontSize: 11, fill: '#64748b' }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fontSize: 11, fill: '#64748b' }} axisLine={false} tickLine={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#1e293b',
                      borderRadius: '8px',
                      border: 'none',
                      color: '#fff',
                      fontSize: '12px',
                    }}
                    formatter={(val) => [`₹${Number(val).toFixed(2)}`, 'Sales Revenue']}
                  />
                  <Area
                    type="monotone"
                    dataKey="totalSales"
                    stroke="#059669"
                    strokeWidth={2.5}
                    fillOpacity={1}
                    fill="url(#salesGrad)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-xs text-slate-400">
                No sales recorded in the past 14 days yet. Launch POS to record initial sales.
              </div>
            )}
          </div>
        </div>

        {/* Priority Action Alerts (1 column) */}
        <div className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-sm flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-amber-500" /> Critical Compliance Alerts
              </h2>
              <Link to="/staff/alerts" className="text-xs font-semibold text-brand-600 hover:text-brand-700">
                View All
              </Link>
            </div>

            <div className="space-y-3">
              {/* Expired alert */}
              {alertSummary?.expiredCount > 0 && (
                <div className="p-3.5 bg-rose-50 border border-rose-200 rounded-xl">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-xs font-bold text-rose-800 flex items-center gap-1.5">
                      <span className="w-2 h-2 rounded-full bg-rose-600 animate-ping"></span>
                      Expired Stock Blocked
                    </span>
                    <Badge variant="danger">{alertSummary.expiredCount} batches</Badge>
                  </div>
                  <p className="text-[11px] text-rose-700">
                    Expired batches are strictly locked from POS. Create a stock adjustment to dispose.
                  </p>
                </div>
              )}

              {/* Critical near expiry */}
              {(alertSummary?.criticalCount ?? 0) > 0 && (
                <div className="p-3.5 bg-amber-50 border border-amber-200 rounded-xl">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-xs font-bold text-amber-800">Critical Expiry (&lt; 30 Days)</span>
                    <Badge variant="warning">{alertSummary.criticalCount} batches</Badge>
                  </div>
                  <p className="text-[11px] text-amber-700">
                    Allocated first via FEFO engine to prevent inventory write-offs.
                  </p>
                </div>
              )}

              {/* Low stock alert */}
              {(alertSummary?.lowStockCount ?? 0) + (alertSummary?.outOfStockCount ?? 0) > 0 && (
                <div className="p-3.5 bg-blue-50 border border-blue-200 rounded-xl">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-xs font-bold text-blue-800">Medicines Below Reorder Level</span>
                    <Badge variant="info">{(alertSummary?.lowStockCount ?? 0) + (alertSummary?.outOfStockCount ?? 0)} items</Badge>
                  </div>
                  <p className="text-[11px] text-blue-700">
                    Stock dropped below threshold. Generate purchase orders to replenish.
                  </p>
                </div>
              )}

              {(alertSummary?.expiredCount ?? 0) +
                (alertSummary?.criticalCount ?? 0) +
                (alertSummary?.lowStockCount ?? 0) +
                (alertSummary?.outOfStockCount ?? 0) ===
                0 && (
                <div className="p-6 text-center text-slate-400 text-xs">
                  All inventory batches are healthy with non-negative stock and no pending expiry alerts.
                </div>
              )}
            </div>
          </div>

          <div className="mt-5 pt-4 border-t border-slate-100 flex justify-between items-center text-xs">
            <span className="text-slate-500 font-medium">FEFO Engine Status:</span>
            <span className="font-bold text-emerald-600 flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-emerald-500"></span> Active & Enforced
            </span>
          </div>
        </div>
      </div>

      {/* Recent Sales Transactions */}
      <div className="bg-white rounded-2xl border border-slate-200/80 shadow-sm overflow-hidden">
        <div className="p-4 sm:p-5 border-b border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <Receipt className="w-4 h-4 text-brand-600 shrink-0" /> Recent Sales Transactions
            </h2>
            <p className="text-xs text-slate-500">Latest completed customer &amp; walk-in invoices</p>
          </div>
          <Link to="/admin/sales" className="text-xs font-semibold text-brand-600 hover:text-brand-700 shrink-0">
            View All Sales &rarr;
          </Link>
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-[650px] w-full divide-y divide-slate-200 text-left text-xs">
            <thead className="bg-slate-50 text-slate-500 font-bold uppercase tracking-wider">
              <tr>
                <th className="py-3 px-4">Invoice #</th>
                <th className="py-3 px-4">Date</th>
                <th className="py-3 px-4">Customer</th>
                <th className="py-3 px-4">Items Count</th>
                <th className="py-3 px-4">Total Amount</th>
                <th className="py-3 px-4">Payment</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white">
              {recentSales.map((sale) => (
                <tr key={sale._id} className="hover:bg-slate-50/60 transition-colors">
                  <td className="py-3 px-4 font-mono font-bold text-slate-900">{sale.invoiceNumber}</td>
                  <td className="py-3 px-4 text-slate-500">{new Date(sale.createdAt).toLocaleDateString()}</td>
                  <td className="py-3 px-4 font-medium text-slate-800">
                    {sale.customer?.name || sale.customerInfo?.name || 'Walk-in Customer'}
                  </td>
                  <td className="py-3 px-4 text-slate-600">{sale.items?.length || 0} items</td>
                  <td className="py-3 px-4 font-bold text-slate-900">₹{sale.totalAmount?.toFixed(2)}</td>
                  <td className="py-3 px-4">
                    <span className="capitalize px-2 py-0.5 rounded text-[11px] font-semibold bg-slate-100 text-slate-700">
                      {sale.paymentMethod}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-right">
                    <button
                      onClick={() => setSelectedInvoice(sale)}
                      className="p-1.5 text-slate-400 hover:text-brand-600 hover:bg-brand-50 rounded-lg transition-colors inline-flex items-center gap-1 text-xs font-semibold"
                    >
                      <Eye className="w-4 h-4" /> View Invoice
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Invoice Modal */}
      <InvoiceModal
        isOpen={Boolean(selectedInvoice)}
        onClose={() => setSelectedInvoice(null)}
        invoice={selectedInvoice}
      />
    </div>
  );
};

export default AdminDashboard;

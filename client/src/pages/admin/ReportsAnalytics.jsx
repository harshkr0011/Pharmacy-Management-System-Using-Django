import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import StatCard from '../../components/common/StatCard';
import { BarChart3, TrendingUp, IndianRupee, Package, PieChart, Layers } from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';

const ReportsAnalytics = () => {
  const [salesReport, setSalesReport] = useState(null);
  const [stockReconciliation, setStockReconciliation] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchReports = async () => {
      try {
        setIsLoading(true);
        const [salesRes, stockRes] = await Promise.all([
          api.get('/reports/sales?days=30'),
          api.get('/reports/stock'),
        ]);
        if (salesRes.data?.success) setSalesReport(salesRes.data);
        if (stockRes.data?.success) setStockReconciliation(stockRes.data.reconciliation);
      } catch (err) {
        console.error(err);
      } finally {
        setIsLoading(false);
      }
    };
    fetchReports();
  }, []);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="w-8 h-8 border-4 border-brand-500 border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }

  const profit = salesReport?.profitability || {};
  const breakdown = stockReconciliation?.movementBreakdown || {};

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight">Business Reports & Valuation</h1>
        <p className="text-sm text-slate-500 font-medium">
          Financial profitability, stock ledger reconciliation, and sales performance analysis
        </p>
      </div>

      {/* Financial KPIs (Phone: 2 col, Tab/Laptop: 4 col, TV: 4 col spacious) */}
      <div className="grid grid-cols-2 sm:grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4 3xl:gap-6">
        <StatCard
          title="Gross Revenue"
          value={`₹${profit.totalRevenue?.toFixed(2) ?? '0.00'}`}
          subtitle="Cumulative sales value"
          icon={IndianRupee}
          color="brand"
        />
        <StatCard
          title="Cost of Goods Sold (COGS)"
          value={`₹${profit.totalCostOfGoodsSold?.toFixed(2) ?? '0.00'}`}
          subtitle="Calculated batch purchase cost"
          icon={Package}
          color="blue"
        />
        <StatCard
          title="Gross Profit"
          value={`₹${profit.grossProfit?.toFixed(2) ?? '0.00'}`}
          subtitle="Revenue minus batch costs"
          icon={TrendingUp}
          color="emerald"
        />
        <StatCard
          title="Profit Margin"
          value={`${profit.profitMarginPercentage ?? 0}%`}
          subtitle="Overall realized margin"
          icon={PieChart}
          color="purple"
        />
      </div>

      {/* Top Selling Products */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-sm">
          <h2 className="text-base font-bold text-slate-900 mb-1 flex items-center gap-2">
            <BarChart3 className="w-4 h-4 text-brand-600" /> Top Dispensed Medicines (Units Sold)
          </h2>
          <p className="text-xs text-slate-500 mb-4">Leading medicines ranked by volume dispensed</p>

          <div className="h-64 w-full">
            {salesReport?.topMedicines && salesReport.topMedicines.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={salesReport.topMedicines} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                  <XAxis dataKey="medicineName" tick={{ fontSize: 10, fill: '#64748b' }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fontSize: 11, fill: '#64748b' }} axisLine={false} tickLine={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#1e293b',
                      borderRadius: '8px',
                      border: 'none',
                      color: '#fff',
                      fontSize: '12px',
                    }}
                  />
                  <Bar dataKey="totalQuantity" fill="#10b981" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-xs text-slate-400">
                No medicine sales recorded yet.
              </div>
            )}
          </div>
        </div>

        {/* Stock Ledger Reconciliation Card */}
        <div className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-sm flex flex-col justify-between">
          <div>
            <h2 className="text-base font-bold text-slate-900 mb-1 flex items-center gap-2">
              <Layers className="w-4 h-4 text-blue-600" /> Stock Ledger Reconciliation (T08)
            </h2>
            <p className="text-xs text-slate-500 mb-4">
              Mathematical proof reconciling Purchases, Sales, Adjustments, and Customer Returns
            </p>

            <div className="space-y-3 text-xs">
              <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl flex justify-between items-center">
                <span className="font-semibold text-slate-700">Total Purchase Inflow:</span>
                <span className="font-bold text-emerald-600 font-mono text-sm">
                  +{breakdown['PURCHASE']?.totalQuantity ?? 0} units ({breakdown['PURCHASE']?.transactionsCount ?? 0} tx)
                </span>
              </div>

              <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl flex justify-between items-center">
                <span className="font-semibold text-slate-700">Total Sales Outflow:</span>
                <span className="font-bold text-rose-600 font-mono text-sm">
                  {breakdown['SALE']?.totalQuantity ?? 0} units ({breakdown['SALE']?.transactionsCount ?? 0} tx)
                </span>
              </div>

              <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl flex justify-between items-center">
                <span className="font-semibold text-slate-700">Damage / Disposal / Manual Adjustments:</span>
                <span className="font-bold text-amber-600 font-mono text-sm">
                  {(breakdown['ADJUSTMENT_DAMAGE']?.totalQuantity || 0) +
                    (breakdown['ADJUSTMENT_EXPIRED']?.totalQuantity || 0) +
                    (breakdown['ADJUSTMENT_MANUAL']?.totalQuantity || 0)}{' '}
                  units
                </span>
              </div>

              <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl flex justify-between items-center">
                <span className="font-semibold text-slate-700">Restocked Customer Returns:</span>
                <span className="font-bold text-blue-600 font-mono text-sm">
                  +{breakdown['RETURN_RESTOCK']?.totalQuantity ?? 0} units
                </span>
              </div>
            </div>
          </div>

          <div className="mt-5 p-4 bg-brand-50 border border-brand-200 rounded-xl flex justify-between items-center text-xs">
            <span className="font-bold text-brand-900">Current Verified Physical Stock:</span>
            <span className="font-extrabold text-brand-700 text-lg font-mono">
              {stockReconciliation?.totalCurrentPhysicalStock ?? 0} Units
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ReportsAnalytics;

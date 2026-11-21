import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import api from '../../services/api';
import StatCard from '../../components/common/StatCard';
import { Calculator, IndianRupee, AlertTriangle, Boxes, Clock } from 'lucide-react';

const StaffDashboard = () => {
  const [stats, setStats] = useState(null);
  const [alerts, setAlerts] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [statsRes, alertsRes] = await Promise.all([
          api.get('/reports/dashboard'),
          api.get('/inventory/alerts'),
        ]);
        if (statsRes.data?.success) setStats(statsRes.data.stats);
        if (alertsRes.data?.success) setAlerts(alertsRes.data);
      } catch (err) {
        console.error(err);
      } finally {
        setIsLoading(false);
      }
    };
    fetchData();
  }, []);

  return (
    <div className="space-y-6">
      {/* Banner */}
      <div className="bg-gradient-to-r from-brand-600 to-emerald-700 rounded-2xl p-6 text-white shadow-md flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <span className="text-xs uppercase font-bold tracking-wider text-brand-100 flex items-center gap-1.5 mb-1">
            <span className="w-2 h-2 rounded-full bg-emerald-300 animate-ping"></span> Pharmacist Terminal Active
          </span>
          <h1 className="text-2xl font-extrabold tracking-tight">Point of Sale & Pharmacy Operations</h1>
          <p className="text-xs text-brand-100 mt-1 max-w-xl">
            Dispense medicines under strict FEFO batch prioritization. System automatically locks expired stock.
          </p>
        </div>
        <Link
          to="/staff/pos"
          className="w-full md:w-auto px-5 py-2.5 bg-white text-brand-700 font-bold rounded-xl text-xs hover:bg-brand-50 transition-all shadow-sm flex items-center justify-center gap-2 shrink-0 btn-tactile"
        >
          <Calculator className="w-4 h-4" /> Open POS Billing Station
        </Link>
      </div>

      {/* KPI Cards (Phone: 2 col, Tab/Laptop: 4 col, TV: 4 col spacious) */}
      <div className="grid grid-cols-2 sm:grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4 3xl:gap-6">
        <StatCard
          title="Today's Sales"
          value={`₹${stats?.todaySales?.toFixed(2) ?? '0.00'}`}
          subtitle={`${stats?.todayOrdersCount ?? 0} invoices generated`}
          icon={IndianRupee}
          color="brand"
        />
        <StatCard
          title="Total In-Stock Units"
          value={stats?.totalStockUnits ?? 0}
          subtitle="Non-negative inventory"
          icon={Boxes}
          color="blue"
        />
        <StatCard
          title="Low-Stock Medicines"
          value={alerts?.summary?.lowStockCount ?? 0}
          subtitle="Items needing replenishment"
          icon={AlertTriangle}
          color={alerts?.summary?.lowStockCount > 0 ? 'amber' : 'slate'}
        />
        <StatCard
          title="Near-Expiry Batches"
          value={(alerts?.summary?.criticalExpiryCount ?? 0) + (alerts?.summary?.expiredCount ?? 0)}
          subtitle="Expiring within 30 days"
          icon={Clock}
          color="rose"
        />
      </div>

      {/* Quick Action Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Link
          to="/staff/pos"
          className="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-sm hover:shadow-md hover:border-brand-300 transition-all group"
        >
          <div className="p-3 bg-brand-50 text-brand-600 rounded-xl w-fit mb-3 group-hover:scale-110 transition-transform">
            <Calculator className="w-6 h-6" />
          </div>
          <h3 className="font-bold text-slate-900 text-sm mb-1">Point of Sale (POS)</h3>
          <p className="text-xs text-slate-500">
            Process customer prescription orders with automatic FEFO batch allocation and instant receipt printing.
          </p>
        </Link>

        <Link
          to="/staff/inventory"
          className="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-sm hover:shadow-md hover:border-blue-300 transition-all group"
        >
          <div className="p-3 bg-blue-50 text-blue-600 rounded-xl w-fit mb-3 group-hover:scale-110 transition-transform">
            <Boxes className="w-6 h-6" />
          </div>
          <h3 className="font-bold text-slate-900 text-sm mb-1">Batch Stock Lookup</h3>
          <p className="text-xs text-slate-500">
            Check live batch numbers, expiry dates, and real-time eligible stock for any medicine.
          </p>
        </Link>

        <Link
          to="/staff/alerts"
          className="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-sm hover:shadow-md hover:border-amber-300 transition-all group"
        >
          <div className="p-3 bg-amber-50 text-amber-600 rounded-xl w-fit mb-3 group-hover:scale-110 transition-transform">
            <AlertTriangle className="w-6 h-6" />
          </div>
          <h3 className="font-bold text-slate-900 text-sm mb-1">Expiry & Low-Stock Alerts</h3>
          <p className="text-xs text-slate-500">
            View 30/60/90-day expiry windows and medicines below minimum reorder thresholds.
          </p>
        </Link>
      </div>
    </div>
  );
};

export default StaffDashboard;

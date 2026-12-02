import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import Badge from '../../components/common/Badge';
import { AlertTriangle, Clock, XCircle, ArrowRight } from 'lucide-react';

const StockAlerts = () => {
  const { role } = useAuth();
  const navigate = useNavigate();
  const [alerts, setAlerts] = useState(null);
  const [activeTab, setActiveTab] = useState('expiry'); // 'expiry' or 'low_stock'
  const [isLoading, setIsLoading] = useState(true);

  const goToStock = (medicineId, batchNumber = '') => {
    if (!medicineId) return;
    const basePath = role === 'admin' ? '/admin/inventory' : '/staff/inventory';
    const params = new URLSearchParams({ medicineId });
    if (batchNumber) params.set('batchNumber', batchNumber);
    navigate(`${basePath}?${params.toString()}`);
  };

  useEffect(() => {
    const fetchAlerts = async () => {
      try {
        setIsLoading(true);
        const res = await api.get('/inventory/alerts');
        if (res.data?.success) setAlerts(res.data);
      } catch (err) {
        console.error(err);
      } finally {
        setIsLoading(false);
      }
    };
    fetchAlerts();
  }, []);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="w-8 h-8 border-4 border-brand-500 border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }

  const expiry = alerts?.expiryAlerts || {};
  const stock = alerts?.stockAlerts || {};
  const summary = alerts?.summary || {};

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight">Expiry & Stock Alerts</h1>
          <p className="text-sm text-slate-500 font-medium">
            3-tier near-expiry alerts (&lt;30d, &lt;60d, &lt;90d) and automated low-stock reorder thresholds
          </p>
        </div>
        <div className="w-full sm:w-auto flex items-center space-x-1.5 bg-slate-100/90 p-1 rounded-xl text-xs font-semibold">
          <button
            onClick={() => setActiveTab('expiry')}
            className={`flex-1 sm:flex-initial px-3.5 py-2 rounded-lg transition-all btn-tactile text-center ${
              activeTab === 'expiry' ? 'bg-white text-brand-700 shadow-sm font-bold' : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Expiry Alerts ({(summary.expiredCount ?? 0) + (summary.criticalCount ?? 0) + (summary.warningCount ?? 0)})
          </button>
          <button
            onClick={() => setActiveTab('low_stock')}
            className={`flex-1 sm:flex-initial px-3.5 py-2 rounded-lg transition-all btn-tactile text-center ${
              activeTab === 'low_stock' ? 'bg-white text-brand-700 shadow-sm font-bold' : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Low &amp; Out of Stock ({(summary.lowStockCount ?? 0) + (summary.outOfStockCount ?? 0)})
          </button>
        </div>
      </div>

      {activeTab === 'expiry' && (
        <div className="space-y-6">
          {/* Expired Section (Negative Control) */}
          {expiry.expired?.length > 0 && (
            <div className="bg-white rounded-2xl border border-rose-200 overflow-hidden shadow-sm">
              <div className="bg-rose-50 p-4 border-b border-rose-100 flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <XCircle className="w-5 h-5 text-rose-600" />
                  <span className="font-bold text-rose-900 text-sm">Expired Batches (Strictly Locked from POS)</span>
                </div>
                <Badge variant="danger">{expiry.expired.length} batches</Badge>
              </div>
              <div className="p-4 overflow-x-auto">
                <table className="min-w-[600px] w-full text-xs text-left">
                  <thead className="text-slate-500 font-bold uppercase">
                    <tr>
                      <th className="py-2 px-3">Medicine</th>
                      <th className="py-2 px-3">Batch Number</th>
                      <th className="py-2 px-3">Expired On</th>
                      <th className="py-2 px-3">Unsold Qty</th>
                      <th className="py-2 px-3">Supplier</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {expiry.expired.map((b) => (
                      <tr
                        key={b._id}
                        onClick={() => goToStock(b.medicine?._id, b.batchNumber)}
                        className="cursor-pointer hover:bg-rose-50/60 transition-colors"
                      >
                        <td className="py-2.5 px-3 font-bold text-slate-900">{b.medicine?.name}</td>
                        <td className="py-2.5 px-3 font-mono font-bold text-rose-700">{b.batchNumber}</td>
                        <td className="py-2.5 px-3 text-rose-600 font-semibold">{new Date(b.expiryDate).toLocaleDateString()}</td>
                        <td className="py-2.5 px-3 font-bold text-brand-700 underline decoration-brand-300">
                          {b.quantity} units <ArrowRight className="w-3 h-3 inline ml-0.5" />
                        </td>
                        <td className="py-2.5 px-3 text-slate-500">{b.supplier?.name}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Critical: Expiring < 30 days */}
          <div className="bg-white rounded-2xl border border-amber-200 overflow-hidden shadow-sm">
            <div className="bg-amber-50 p-4 border-b border-amber-100 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <AlertTriangle className="w-5 h-5 text-amber-600" />
                <span className="font-bold text-amber-900 text-sm">Critical Window: Expiring within 30 Days</span>
              </div>
              <Badge variant="warning">{expiry.critical?.length || 0} batches</Badge>
            </div>
            <div className="p-4 overflow-x-auto">
              {expiry.critical?.length > 0 ? (
                <table className="min-w-[600px] w-full text-xs text-left">
                  <thead className="text-slate-500 font-bold uppercase">
                    <tr>
                      <th className="py-2 px-3">Medicine</th>
                      <th className="py-2 px-3">Batch #</th>
                      <th className="py-2 px-3">Expiry Date</th>
                      <th className="py-2 px-3">Eligible Qty</th>
                      <th className="py-2 px-3">FEFO Allocation</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {expiry.critical.map((b) => (
                      <tr
                        key={b._id}
                        onClick={() => goToStock(b.medicine?._id, b.batchNumber)}
                        className="cursor-pointer hover:bg-amber-50/60 transition-colors"
                      >
                        <td className="py-2.5 px-3 font-bold text-slate-900">{b.medicine?.name}</td>
                        <td className="py-2.5 px-3 font-mono font-bold text-slate-800">{b.batchNumber}</td>
                        <td className="py-2.5 px-3 font-semibold text-amber-700">{new Date(b.expiryDate).toLocaleDateString()}</td>
                        <td className="py-2.5 px-3 font-bold text-brand-700 underline decoration-brand-300">
                          {b.quantity} units <ArrowRight className="w-3 h-3 inline ml-0.5" />
                        </td>
                        <td className="py-2.5 px-3 text-emerald-600 font-semibold">Priority 1 (Next out)</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <div className="text-center py-4 text-xs text-slate-400">No batches in critical 30-day window.</div>
              )}
            </div>
          </div>

          {/* Warning: Expiring 31-60 days */}
          <div className="bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-sm">
            <div className="bg-slate-50 p-4 border-b border-slate-100 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Clock className="w-5 h-5 text-slate-600" />
                <span className="font-bold text-slate-900 text-sm">Warning Window: Expiring within 31–60 Days</span>
              </div>
              <Badge variant="default">{expiry.warning?.length || 0} batches</Badge>
            </div>
            <div className="p-4 overflow-x-auto">
              {expiry.warning?.length > 0 ? (
                <table className="min-w-[600px] w-full text-xs text-left">
                  <thead className="text-slate-500 font-bold uppercase">
                    <tr>
                      <th className="py-2 px-3">Medicine</th>
                      <th className="py-2 px-3">Batch #</th>
                      <th className="py-2 px-3">Expiry Date</th>
                      <th className="py-2 px-3">Eligible Qty</th>
                      <th className="py-2 px-3">FEFO Allocation</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {expiry.warning.map((b) => (
                      <tr
                        key={b._id}
                        onClick={() => goToStock(b.medicine?._id, b.batchNumber)}
                        className="cursor-pointer hover:bg-slate-50 transition-colors"
                      >
                        <td className="py-2.5 px-3 font-bold text-slate-900">{b.medicine?.name}</td>
                        <td className="py-2.5 px-3 font-mono font-bold text-slate-800">{b.batchNumber}</td>
                        <td className="py-2.5 px-3 text-slate-700">{new Date(b.expiryDate).toLocaleDateString()}</td>
                        <td className="py-2.5 px-3 font-bold text-brand-700 underline decoration-brand-300">
                          {b.quantity} units <ArrowRight className="w-3 h-3 inline ml-0.5" />
                        </td>
                        <td className="py-2.5 px-3 text-slate-500">Priority 2</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <div className="text-center py-4 text-xs text-slate-400">No batches in 31–60 day window.</div>
              )}
            </div>
          </div>
        </div>
      )}

      {activeTab === 'low_stock' && (
        <div className="space-y-6">
          {stock.outOfStock?.length > 0 && (
            <div className="bg-white rounded-2xl border border-rose-200 shadow-sm overflow-hidden">
              <div className="bg-rose-50 p-4 border-b border-rose-100 flex items-center justify-between">
                <span className="font-bold text-rose-900 text-sm">Out of Stock Medicines (0 Available)</span>
                <Badge variant="danger">{stock.outOfStock.length} out of stock</Badge>
              </div>
              <div className="p-4 overflow-x-auto">
                <table className="min-w-[600px] w-full text-xs text-left">
                  <thead className="text-slate-500 font-bold uppercase">
                    <tr>
                      <th className="py-2.5 px-3">Medicine Name</th>
                      <th className="py-2.5 px-3">Category</th>
                      <th className="py-2.5 px-3">Current Stock</th>
                      <th className="py-2.5 px-3">Reorder Threshold</th>
                      <th className="py-2.5 px-3">Deficit to Reorder</th>
                      <th className="py-2.5 px-3 text-right">Action Needed</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {stock.outOfStock.map((m) => (
                      <tr key={m._id}>
                        <td className="py-2.5 px-3 font-bold text-slate-900">
                          <div>{m.name}</div>
                          <div className="text-[10px] text-slate-400 font-mono">{m.sku}</div>
                        </td>
                        <td className="py-2.5 px-3 text-slate-600">{m.category}</td>
                        <td className="py-2.5 px-3 font-bold text-rose-600 text-sm">0 units</td>
                        <td className="py-2.5 px-3 text-slate-600 font-semibold">{m.reorderLevel} units</td>
                        <td className="py-2.5 px-3 font-mono font-bold text-rose-600">-{m.deficit} units</td>
                        <td className="py-2.5 px-3 text-right">
                          <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-50 text-rose-700 border border-rose-200">
                            Urgent Purchase Order
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          <div className="bg-white rounded-2xl border border-slate-200/80 shadow-sm overflow-hidden">
            <div className="p-4 border-b border-slate-100 flex items-center justify-between">
              <span className="font-bold text-slate-900 text-sm">Medicines Below Reorder Threshold</span>
              <Badge variant="warning">{stock.lowStock?.length || 0} flagged</Badge>
            </div>
            <div className="p-4 overflow-x-auto">
              {stock.lowStock?.length > 0 ? (
                <table className="min-w-[600px] w-full text-xs text-left">
                  <thead className="text-slate-500 font-bold uppercase">
                    <tr>
                      <th className="py-2.5 px-3">Medicine Name</th>
                      <th className="py-2.5 px-3">Category</th>
                      <th className="py-2.5 px-3">Current Stock</th>
                      <th className="py-2.5 px-3">Reorder Threshold</th>
                      <th className="py-2.5 px-3">Deficit to Reorder</th>
                      <th className="py-2.5 px-3 text-right">Action Needed</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {stock.lowStock.map((m) => (
                      <tr
                        key={m._id}
                        onClick={() => goToStock(m._id)}
                        className="cursor-pointer hover:bg-amber-50/50 transition-colors"
                      >
                        <td className="py-2.5 px-3 font-bold text-slate-900">
                          <div>{m.name}</div>
                          <div className="text-[10px] text-slate-400 font-mono">{m.sku}</div>
                        </td>
                        <td className="py-2.5 px-3 text-slate-600">{m.category}</td>
                        <td className="py-2.5 px-3 font-bold text-brand-700 underline decoration-brand-300 text-sm">
                          {m.currentStock} units <ArrowRight className="w-3 h-3 inline ml-0.5" />
                        </td>
                        <td className="py-2.5 px-3 text-slate-600 font-semibold">{m.reorderLevel} units</td>
                        <td className="py-2.5 px-3 font-mono font-bold text-rose-600">-{m.deficit} units</td>
                        <td className="py-2.5 px-3 text-right">
                          <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-50 text-amber-700 border border-amber-200">
                            Create Purchase Order
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <div className="text-center py-4 text-xs text-slate-400">No medicines below reorder threshold.</div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default StockAlerts;

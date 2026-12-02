import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import api from '../../services/api';
import Modal from '../../components/common/Modal';
import Badge from '../../components/common/Badge';
import { Sliders, AlertTriangle, Clock, CheckCircle2, XCircle, X } from 'lucide-react';

const BatchInventory = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const medicineIdParam = searchParams.get('medicineId') || '';
  const batchNumberParam = searchParams.get('batchNumber') || '';

  const [batches, setBatches] = useState([]);
  const [filterStatus, setFilterStatus] = useState('all');
  const [isLoading, setIsLoading] = useState(true);
  const [isAdjustModalOpen, setIsAdjustModalOpen] = useState(false);
  const [selectedBatch, setSelectedBatch] = useState(null);
  const [feedback, setFeedback] = useState({ type: '', text: '' });
  const [modalError, setModalError] = useState('');

  // Adjustment form
  const [adjustData, setAdjustData] = useState({
    adjustmentType: 'DAMAGE',
    quantityChange: -1,
    reason: '',
  });

  const loadBatches = async () => {
    try {
      setIsLoading(true);
      const params = new URLSearchParams({ status: filterStatus });
      if (medicineIdParam) params.set('medicineId', medicineIdParam);
      const res = await api.get(`/inventory/batches?${params.toString()}`);
      if (res.data?.success) setBatches(res.data.batches);
    } catch (err) {
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadBatches();
  }, [filterStatus, medicineIdParam]);

  const handleOpenAdjust = (b) => {
    setSelectedBatch(b);
    setModalError('');
    setAdjustData({
      adjustmentType: 'DAMAGE',
      quantityChange: -1,
      reason: '',
    });
    setIsAdjustModalOpen(true);
  };

  const handleSaveAdjustment = async (e) => {
    e.preventDefault();
    setModalError('');
    const qtyChange = Number(adjustData.quantityChange);
    if (!adjustData.reason || adjustData.reason.trim() === '') {
      setModalError('An explicit audit reason is strictly required for stock adjustment.');
      return;
    }
    if (!qtyChange) {
      setModalError('Quantity change must be non-zero.');
      return;
    }
    if (adjustData.adjustmentType !== 'MANUAL' && qtyChange > 0) {
      setModalError(`${adjustData.adjustmentType} adjustments must be negative deductions.`);
      return;
    }

    try {
      await api.post('/inventory/adjust', {
        batchId: selectedBatch._id,
        adjustmentType: adjustData.adjustmentType,
        quantityChange: qtyChange,
        reason: adjustData.reason.trim(),
      });
      setFeedback({ type: 'success', text: 'Stock adjustment recorded and logged in audit ledger.' });
      setIsAdjustModalOpen(false);
      loadBatches();
    } catch (err) {
      setModalError(err.response?.data?.message || 'Adjustment failed');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight">Batch Inventory Ledger</h1>
          <p className="text-sm text-slate-500 font-medium">
            Granular batch tracking with individual expiry dates, FEFO priority, and audited stock adjustments
          </p>
        </div>
        <div className="flex items-center space-x-2">
          <select
            value={filterStatus}
            onChange={(e) => setFilterStatus(e.target.value)}
            className="w-full sm:w-auto py-2.5 px-3 bg-white border border-slate-200 rounded-xl text-xs text-slate-700 focus:outline-none focus:ring-2 focus:ring-brand-500 font-semibold shadow-sm"
          >
            <option value="all">All Batches</option>
            <option value="active">Active Batches</option>
            <option value="expired">Expired Batches</option>
            <option value="depleted">Depleted Batches</option>
          </select>
        </div>
      </div>

      {(medicineIdParam || batchNumberParam) && (
        <div className="p-3 rounded-xl bg-brand-50 border border-brand-200 text-brand-900 text-xs flex flex-wrap items-center justify-between gap-2">
          <div className="font-semibold">
            Showing filtered stock
            {batches[0]?.medicine?.name ? ` for ${batches[0].medicine.name}` : ''}
            {batchNumberParam ? ` • Highlighted Batch: ${batchNumberParam}` : ''}
          </div>
          <button
            type="button"
            onClick={() => setSearchParams({})}
            className="inline-flex items-center gap-1 px-2.5 py-1 bg-white border border-brand-200 text-brand-700 rounded-lg font-bold hover:bg-brand-100 transition-colors btn-tactile"
          >
            <X className="w-3.5 h-3.5" /> Show All Batches
          </button>
        </div>
      )}

      {feedback.text && (
        <div
          className={`p-3 rounded-xl text-xs font-medium flex items-center justify-between ${
            feedback.type === 'success'
              ? 'bg-emerald-50 text-emerald-800 border border-emerald-200'
              : 'bg-rose-50 text-rose-800 border border-rose-200'
          }`}
        >
          <span>{feedback.text}</span>
          <button onClick={() => setFeedback({ type: '', text: '' })} className="font-bold ml-2">
            &times;
          </button>
        </div>
      )}

      {/* Batches Table */}
      <div className="bg-white rounded-2xl border border-slate-200/80 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="min-w-[750px] w-full divide-y divide-slate-200 text-left text-xs">
            <thead className="bg-slate-50 text-slate-500 font-bold uppercase tracking-wider">
              <tr>
                <th className="py-3 px-4">Medicine & SKU</th>
                <th className="py-3 px-4">Batch Number</th>
                <th className="py-3 px-4">Supplier</th>
                <th className="py-3 px-4">Expiry Date</th>
                <th className="py-3 px-4">FEFO Status</th>
                <th className="py-3 px-4">Cost / Sale</th>
                <th className="py-3 px-4">Available Qty</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white">
              {batches.map((b) => {
                const isHighlighted = batchNumberParam && b.batchNumber === batchNumberParam;
                return (
                <tr
                  key={b._id}
                  className={`transition-colors ${
                    isHighlighted
                      ? 'bg-amber-50/80 ring-2 ring-inset ring-amber-400'
                      : 'hover:bg-slate-50/60'
                  }`}
                >
                  <td className="py-3 px-4">
                    <div className="font-bold text-slate-900">{b.medicine?.name}</div>
                    <div className="text-[11px] text-slate-400 font-mono">{b.medicine?.sku}</div>
                  </td>
                  <td className="py-3 px-4 font-mono font-bold text-slate-800">{b.batchNumber}</td>
                  <td className="py-3 px-4 text-slate-500">{b.supplier?.name || 'Primary Stock'}</td>
                  <td className="py-3 px-4">
                    <div className="font-medium text-slate-800">{new Date(b.expiryDate).toLocaleDateString()}</div>
                    <div className="text-[10px] text-slate-400">
                      {b.daysUntilExpiry > 0 ? `${b.daysUntilExpiry} days left` : 'Expired'}
                    </div>
                  </td>
                  <td className="py-3 px-4">
                    {b.expiryStatus === 'EXPIRED' ? (
                      <Badge variant="danger" size="sm">
                        <XCircle className="w-3 h-3 mr-1" /> EXPIRED (Blocked)
                      </Badge>
                    ) : b.expiryStatus === 'CRITICAL' ? (
                      <Badge variant="warning" size="sm">
                        <AlertTriangle className="w-3 h-3 mr-1" /> CRITICAL (&lt;30d)
                      </Badge>
                    ) : b.expiryStatus === 'WARNING' ? (
                      <Badge variant="warning" size="sm">
                        <Clock className="w-3 h-3 mr-1" /> WARNING (&lt;60d)
                      </Badge>
                    ) : (
                      <Badge variant="success" size="sm">
                        <CheckCircle2 className="w-3 h-3 mr-1" /> HEALTHY
                      </Badge>
                    )}
                  </td>
                  <td className="py-3 px-4">
                    <div className="text-slate-500">Buy: ₹{b.purchasePrice?.toFixed(2)}</div>
                    <div className="font-bold text-slate-900">Sell: ₹{b.sellingPrice?.toFixed(2)}</div>
                  </td>
                  <td className="py-3 px-4">
                    <span className={`text-sm font-bold ${b.quantity === 0 ? 'text-slate-300' : 'text-slate-900'}`}>
                      {b.quantity}
                    </span>{' '}
                    <span className="text-slate-400 text-[11px]">/ {b.initialQuantity}</span>
                  </td>
                  <td className="py-3 px-4 text-right">
                    <button
                      onClick={() => handleOpenAdjust(b)}
                      className="px-2.5 py-1 text-slate-600 hover:text-brand-700 bg-slate-50 hover:bg-brand-50 border border-slate-200 rounded-lg text-xs font-semibold transition-colors inline-flex items-center gap-1"
                      title="Adjust Stock"
                    >
                      <Sliders className="w-3.5 h-3.5" /> Adjust
                    </button>
                  </td>
                </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Stock Adjustment Modal */}
      <Modal
        isOpen={isAdjustModalOpen}
        onClose={() => setIsAdjustModalOpen(false)}
        title={`Adjust Stock: Batch ${selectedBatch?.batchNumber || ''}`}
        maxWidth="max-w-md"
      >
        <form onSubmit={handleSaveAdjustment} className="space-y-4 text-xs">
          {modalError && (
            <div className="p-2.5 bg-rose-50 border border-rose-200 text-rose-700 rounded-xl font-medium">
              {modalError}
            </div>
          )}
          <div className="bg-slate-50 p-3 rounded-xl border border-slate-200">
            <div className="font-bold text-slate-900 text-sm mb-0.5">{selectedBatch?.medicine?.name}</div>
            <div className="flex justify-between text-slate-500 mt-1">
              <span>Current Batch Quantity:</span>
              <span className="font-bold text-slate-900">{selectedBatch?.quantity} units</span>
            </div>
            <div className="flex justify-between text-slate-500">
              <span>Expiry Date:</span>
              <span>{new Date(selectedBatch?.expiryDate).toLocaleDateString()}</span>
            </div>
          </div>

          <div>
            <label className="block font-semibold text-slate-700 uppercase tracking-wider mb-1">
              Adjustment Type *
            </label>
            <select
              value={adjustData.adjustmentType}
              onChange={(e) => {
                const nextType = e.target.value;
                setAdjustData((prev) => ({
                  ...prev,
                  adjustmentType: nextType,
                  quantityChange:
                    nextType !== 'MANUAL' && prev.quantityChange > 0
                      ? -Math.abs(prev.quantityChange)
                      : prev.quantityChange,
                }));
              }}
              className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500 text-slate-900"
            >
              <option value="DAMAGE">Damaged Goods (Deduction)</option>
              <option value="EXPIRED">Expired Stock Disposal (Deduction)</option>
              <option value="MANUAL">Manual Stock Correction (Addition or Deduction)</option>
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-700 uppercase tracking-wider mb-1">
              Quantity Change (+ / -) *
            </label>
            <input
              type="number"
              required
              max={adjustData.adjustmentType !== 'MANUAL' ? -1 : undefined}
              value={adjustData.quantityChange}
              onChange={(e) => setAdjustData({ ...adjustData, quantityChange: parseInt(e.target.value) || 0 })}
              className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500 text-slate-900"
            />
            <p className="text-[11px] text-slate-400 mt-1">
              Resulting balance:{' '}
              <span className="font-bold text-slate-800">
                {(selectedBatch?.quantity || 0) + (adjustData.quantityChange || 0)} units
              </span>
            </p>
          </div>

          <div>
            <label className="block font-semibold text-slate-700 uppercase tracking-wider mb-1">
              Audit Reason (Strictly Mandatory) *
            </label>
            <textarea
              rows={3}
              required
              value={adjustData.reason}
              onChange={(e) => setAdjustData({ ...adjustData, reason: e.target.value })}
              placeholder="Provide exact details for the change (e.g., shattered bottle in aisle 3, physical inventory audit discrepancy)..."
              className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500 text-slate-900"
            />
          </div>

          <div className="flex flex-col-reverse sm:flex-row justify-end gap-2 sm:gap-2.5 pt-3.5 border-t border-slate-100">
            <button
              type="button"
              onClick={() => setIsAdjustModalOpen(false)}
              className="w-full sm:w-auto px-4 py-2.5 border border-slate-200 text-slate-600 rounded-xl hover:bg-slate-50 font-semibold btn-tactile text-center"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="w-full sm:w-auto px-5 py-2.5 bg-brand-600 text-white rounded-xl hover:bg-brand-700 font-bold shadow-sm btn-tactile text-center"
            >
              Confirm Adjustment
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

export default BatchInventory;

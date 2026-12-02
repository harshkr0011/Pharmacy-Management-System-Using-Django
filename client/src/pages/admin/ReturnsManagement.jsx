import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import Modal from '../../components/common/Modal';
import Badge from '../../components/common/Badge';
import { Plus } from 'lucide-react';

const ReturnsManagement = () => {
  const [returns, setReturns] = useState([]);
  const [sales, setSales] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [feedback, setFeedback] = useState({ type: '', text: '' });
  const [modalError, setModalError] = useState('');

  // Return form state
  const [selectedSaleId, setSelectedSaleId] = useState('');
  const [overallReason, setOverallReason] = useState('');
  const [selectedSale, setSelectedSale] = useState(null);
  const [returnItems, setReturnItems] = useState([]);

  const loadData = async () => {
    try {
      setIsLoading(true);
      const [retRes, salesRes] = await Promise.all([
        api.get('/returns'),
        api.get('/sales?limit=50'),
      ]);
      if (retRes.data?.success) setReturns(retRes.data.returns);
      if (salesRes.data?.success) setSales(salesRes.data.sales);
    } catch (err) {
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleOpenModal = () => {
    setModalError('');
    setSelectedSaleId(sales[0]?._id || '');
    setOverallReason('');
    if (sales[0]) {
      handleSelectSale(sales[0]._id);
    } else {
      setReturnItems([]);
    }
    setIsModalOpen(true);
  };

  const handleSelectSale = (saleId) => {
    setSelectedSaleId(saleId);
    const s = sales.find((item) => item._id === saleId);
    setSelectedSale(s);
    if (s && s.items) {
      const itemsPrepared = [];
      for (const it of s.items) {
        const medId = it.medicine?._id || it.medicineId || it.medicine;
        if (it.batchAllocations && it.batchAllocations.length > 0) {
          for (const alloc of it.batchAllocations) {
            itemsPrepared.push({
              medicineId: medId,
              medicineName: it.medicineName,
              batchId: alloc.batch || null,
              batchNumber: alloc.batchNumber || 'N/A',
              maxQuantity: alloc.quantity,
              quantity: 1,
              unitRefund: it.unitPrice,
              reason: 'Customer requested return within valid return period',
              condition: 'sellable',
              restock: true,
              selected: true,
            });
          }
        } else {
          itemsPrepared.push({
            medicineId: medId,
            medicineName: it.medicineName,
            batchId: null,
            batchNumber: 'N/A',
            maxQuantity: it.quantity,
            quantity: 1,
            unitRefund: it.unitPrice,
            reason: 'Customer requested return within valid return period',
            condition: 'sellable',
            restock: true,
            selected: true,
          });
        }
      }
      setReturnItems(itemsPrepared);
    } else {
      setReturnItems([]);
    }
  };

  const handleProcessReturn = async (e) => {
    e.preventDefault();
    setModalError('');

    if (!overallReason || overallReason.trim() === '') {
      setModalError('An overall return reason is strictly mandatory.');
      return;
    }

    const activeReturns = returnItems.filter((it) => it.selected && it.quantity > 0);
    if (activeReturns.length === 0) {
      setModalError('Select at least one item to return.');
      return;
    }

    if (activeReturns.some((it) => !it.batchId)) {
      setModalError('Selected item is missing batch allocation information and cannot be returned.');
      return;
    }

    try {
      await api.post('/returns', {
        saleId: selectedSaleId,
        reason: overallReason.trim(),
        items: activeReturns.map((it) => ({
          medicineId: it.medicineId,
          batchId: it.batchId,
          quantity: it.quantity,
          unitRefund: it.unitRefund,
          reason: it.reason.trim(),
          condition: it.condition,
          restock: it.condition === 'sellable' && it.restock,
        })),
      });

      setFeedback({ type: 'success', text: 'Return successfully processed and stock ledger adjusted.' });
      setIsModalOpen(false);
      loadData();
    } catch (err) {
      setModalError(err.response?.data?.message || 'Failed to process return.');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight">Customer Returns & Refunds</h1>
          <p className="text-sm text-slate-500 font-medium">
            Enforce mandatory audit reasons, condition inspection, and conditional restocking
          </p>
        </div>
        <button
          onClick={handleOpenModal}
          className="w-full sm:w-auto flex items-center justify-center space-x-1.5 px-4 py-2.5 bg-brand-600 text-white rounded-xl text-xs font-bold hover:bg-brand-700 transition-colors shadow-sm btn-tactile"
        >
          <Plus className="w-4 h-4" />
          <span>Process Return</span>
        </button>
      </div>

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

      {/* Returns Table */}
      <div className="bg-white rounded-2xl border border-slate-200/80 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="min-w-[700px] w-full divide-y divide-slate-200 text-left text-xs">
            <thead className="bg-slate-50 text-slate-500 font-bold uppercase tracking-wider">
              <tr>
                <th className="py-3 px-4">Invoice #</th>
                <th className="py-3 px-4">Date</th>
                <th className="py-3 px-4">Customer</th>
                <th className="py-3 px-4">Items Returned</th>
                <th className="py-3 px-4">Reason (Mandatory)</th>
                <th className="py-3 px-4">Total Refund</th>
                <th className="py-3 px-4">Restocked</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white">
              {returns.map((ret) => (
                <tr key={ret._id} className="hover:bg-slate-50/60 transition-colors">
                  <td className="py-3 px-4 font-mono font-bold text-slate-900">{ret.invoiceNumber}</td>
                  <td className="py-3 px-4 text-slate-500">{new Date(ret.createdAt).toLocaleDateString()}</td>
                  <td className="py-3 px-4 text-slate-800">{ret.customer?.name || 'Walk-in Customer'}</td>
                  <td className="py-3 px-4">
                    {ret.items?.map((it, idx) => (
                      <div key={idx} className="text-slate-700">
                        {it.medicine?.name} ({it.quantity}u, Batch: {it.batch?.batchNumber || 'N/A'})
                      </div>
                    ))}
                  </td>
                  <td className="py-3 px-4 text-slate-600 italic max-w-xs break-words">{ret.reason}</td>
                  <td className="py-3 px-4 font-bold text-rose-600">₹{ret.totalRefund?.toFixed(2)}</td>
                  <td className="py-3 px-4">
                    {ret.items?.some((it) => it.restocked) ? (
                      <Badge variant="success" size="sm">
                        Restocked
                      </Badge>
                    ) : (
                      <Badge variant="warning" size="sm">
                        Quarantined
                      </Badge>
                    )}
                  </td>
                </tr>
              ))}
              {isLoading ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-400">
                    Loading return records...
                  </td>
                </tr>
              ) : (
                returns.length === 0 && (
                  <tr>
                    <td colSpan={7} className="py-8 text-center text-slate-400">
                      No return records found. Click 'Process Return' to create one.
                    </td>
                  </tr>
                )
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Process Return Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title="Process Customer Return & Audit Restock"
        maxWidth="max-w-2xl"
      >
        <form onSubmit={handleProcessReturn} className="space-y-4 text-xs">
          {modalError && (
            <div className="p-2.5 bg-rose-50 border border-rose-200 text-rose-700 rounded-xl font-medium">
              {modalError}
            </div>
          )}
          <div>
            <label className="block font-semibold text-slate-700 uppercase tracking-wider mb-1">
              Select Invoice *
            </label>
            <select
              value={selectedSaleId}
              onChange={(e) => handleSelectSale(e.target.value)}
              className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500 text-slate-900 font-mono"
            >
              {sales.map((s) => (
                <option key={s._id} value={s._id}>
                  {s.invoiceNumber} - ₹{s.totalAmount?.toFixed(2)} ({new Date(s.createdAt).toLocaleDateString()})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-700 uppercase tracking-wider mb-1">
              General Return Reason (Mandatory) *
            </label>
            <input
              type="text"
              required
              value={overallReason}
              onChange={(e) => setOverallReason(e.target.value)}
              placeholder="e.g. Doctor adjusted prescription dosage, package unopened"
              className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500 text-slate-900"
            />
          </div>

          {/* Items selection */}
          <div className="space-y-2 border-t pt-3">
            <span className="font-bold text-slate-800 uppercase tracking-wider block mb-1">
              Returned Items & Inspection Status
            </span>
            {returnItems.map((it, idx) => (
              <div key={idx} className={`p-3 border rounded-xl space-y-2 ${it.selected ? 'bg-slate-50 border-slate-200' : 'bg-slate-50/40 border-slate-100 opacity-60'}`}>
                <div className="flex justify-between items-center font-bold text-slate-900">
                  <label className="inline-flex items-center gap-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={it.selected}
                      onChange={(e) => {
                        const copy = [...returnItems];
                        copy[idx].selected = e.target.checked;
                        setReturnItems(copy);
                      }}
                      className="rounded text-brand-600 focus:ring-brand-500"
                    />
                    <span>{it.medicineName}</span>
                  </label>
                  <span className="text-slate-500 font-mono">Batch: {it.batchNumber} (Max: {it.maxQuantity})</span>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                  <div>
                    <label className="block text-[10px] text-slate-500 font-semibold mb-0.5">Qty to Return</label>
                    <input
                      type="number"
                      min={1}
                      max={it.maxQuantity}
                      disabled={!it.selected}
                      value={it.quantity}
                      onChange={(e) => {
                        const copy = [...returnItems];
                        const val = parseInt(e.target.value, 10) || 1;
                        copy[idx].quantity = Math.max(1, Math.min(it.maxQuantity, val));
                        setReturnItems(copy);
                      }}
                      className="w-full p-1.5 bg-white border border-slate-200 rounded text-xs"
                    />
                  </div>
                  <div>
                    <label className="block text-[10px] text-slate-500 font-semibold mb-0.5">Condition</label>
                    <select
                      value={it.condition}
                      onChange={(e) => {
                        const copy = [...returnItems];
                        copy[idx].condition = e.target.value;
                        if (e.target.value !== 'sellable') copy[idx].restock = false;
                        setReturnItems(copy);
                      }}
                      className="w-full p-1.5 bg-white border border-slate-200 rounded text-xs"
                    >
                      <option value="sellable">Unopened / Sellable</option>
                      <option value="damaged">Damaged Packaging</option>
                      <option value="expired">Near Expiry / Expired</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-[10px] text-slate-500 font-semibold mb-0.5">Restock Action</label>
                    <div className="pt-1.5">
                      <label className="inline-flex items-center gap-1.5 cursor-pointer">
                        <input
                          type="checkbox"
                          checked={it.condition === 'sellable' && it.restock}
                          disabled={it.condition !== 'sellable'}
                          onChange={(e) => {
                            const copy = [...returnItems];
                            copy[idx].restock = e.target.checked;
                            setReturnItems(copy);
                          }}
                          className="rounded text-brand-600 focus:ring-brand-500"
                        />
                        <span className="text-xs text-slate-700">Add to stock</span>
                      </label>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>

          <div className="flex flex-col-reverse sm:flex-row justify-end gap-2 sm:gap-2.5 pt-3.5 border-t border-slate-100">
            <button
              type="button"
              onClick={() => setIsModalOpen(false)}
              className="w-full sm:w-auto px-4 py-2.5 border border-slate-200 text-slate-600 rounded-xl hover:bg-slate-50 font-semibold btn-tactile text-center"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="w-full sm:w-auto px-5 py-2.5 bg-brand-600 text-white rounded-xl hover:bg-brand-700 font-bold shadow-sm btn-tactile text-center"
            >
              Confirm Return & Refund
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

export default ReturnsManagement;

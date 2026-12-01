import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import Modal from '../../components/common/Modal';
import { Plus, Trash2, Eye } from 'lucide-react';

const PurchaseManagement = () => {
  const [purchases, setPurchases] = useState([]);
  const [suppliers, setSuppliers] = useState([]);
  const [medicines, setMedicines] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [selectedPO, setSelectedPO] = useState(null);
  const [feedback, setFeedback] = useState({ type: '', text: '' });
  const [modalError, setModalError] = useState('');

  // PO Form state
  const [supplierId, setSupplierId] = useState('');
  const [taxAmount, setTaxAmount] = useState(0);
  const [notes, setNotes] = useState('');
  const [items, setItems] = useState([
    {
      medicine: '',
      batchNumber: '',
      quantity: 50,
      purchasePrice: 5.0,
      sellingPrice: 8.0,
      expiryDate: '',
    },
  ]);

  const loadData = async () => {
    try {
      setIsLoading(true);
      const [purRes, supRes, medRes] = await Promise.all([
        api.get('/purchases'),
        api.get('/suppliers'),
        api.get('/medicines?limit=100'),
      ]);
      if (purRes.data?.success) setPurchases(purRes.data.purchases);
      if (supRes.data?.success) setSuppliers(supRes.data.suppliers);
      if (medRes.data?.success) setMedicines(medRes.data.medicines);
    } catch (err) {
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const makeDefaultItem = () => {
    const firstMed = medicines[0];
    const sellPrice = firstMed?.price ?? 8.0;
    const buyPrice = firstMed?.price ? Number((firstMed.price * 0.6).toFixed(2)) : 5.0;
    return {
      medicine: firstMed?._id || '',
      batchNumber: `BATCH-${Math.floor(1000 + Math.random() * 9000)}`,
      quantity: 50,
      purchasePrice: buyPrice,
      sellingPrice: sellPrice,
      expiryDate: new Date(Date.now() + 365 * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
    };
  };

  const handleOpenNewPO = () => {
    setModalError('');
    setSupplierId(suppliers[0]?._id || '');
    setTaxAmount(0);
    setNotes('');
    setItems([makeDefaultItem()]);
    setIsModalOpen(true);
  };

  const handleAddItemRow = () => {
    setItems([...items, makeDefaultItem()]);
  };

  const handleRemoveItemRow = (index) => {
    if (items.length > 1) {
      setItems(items.filter((_, idx) => idx !== index));
    }
  };

  const handleItemChange = (index, field, value) => {
    const updated = [...items];
    updated[index][field] = value;

    if (field === 'medicine') {
      const selectedMed = medicines.find((m) => m._id === value);
      if (selectedMed) {
        updated[index].sellingPrice = selectedMed.price || 8.0;
        updated[index].purchasePrice = Number((selectedMed.price * 0.6).toFixed(2));
      }
    }
    setItems(updated);
  };

  const calculateSubtotal = () => {
    return items.reduce((acc, it) => acc + (Number(it.quantity) || 0) * (Number(it.purchasePrice) || 0), 0);
  };

  const handleSubmitPO = async (e) => {
    e.preventDefault();
    setModalError('');
    try {
      await api.post('/purchases', {
        supplier: supplierId,
        items,
        taxAmount: Number(taxAmount) || 0,
        notes,
      });
      setFeedback({ type: 'success', text: 'Purchase order created and batch stock received!' });
      setIsModalOpen(false);
      loadData();
    } catch (err) {
      setModalError(err.response?.data?.message || 'Failed to create purchase order');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight">Purchase Management</h1>
          <p className="text-sm text-slate-500 font-medium">
            Procure medicines, intake wholesale batches, and maintain verified vendor invoices
          </p>
        </div>
        <button
          onClick={handleOpenNewPO}
          className="w-full sm:w-auto flex items-center justify-center space-x-1.5 px-4 py-2.5 bg-brand-600 text-white rounded-xl text-xs font-bold hover:bg-brand-700 transition-colors shadow-sm btn-tactile"
        >
          <Plus className="w-4 h-4" />
          <span>New Purchase Order</span>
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

      {/* PO Table */}
      <div className="bg-white rounded-2xl border border-slate-200/80 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="min-w-[700px] w-full divide-y divide-slate-200 text-left text-xs">
            <thead className="bg-slate-50 text-slate-500 font-bold uppercase tracking-wider">
              <tr>
                <th className="py-3 px-4">PO Number</th>
                <th className="py-3 px-4">Date</th>
                <th className="py-3 px-4">Supplier</th>
                <th className="py-3 px-4">Batches Received</th>
                <th className="py-3 px-4">Subtotal</th>
                <th className="py-3 px-4">Total Amount</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white">
              {purchases.map((po) => (
                <tr key={po._id} className="hover:bg-slate-50/60 transition-colors">
                  <td className="py-3 px-4 font-mono font-bold text-slate-900">{po.purchaseNumber}</td>
                  <td className="py-3 px-4 text-slate-500">{new Date(po.purchaseDate).toLocaleDateString()}</td>
                  <td className="py-3 px-4 font-medium text-slate-800">{po.supplier?.name}</td>
                  <td className="py-3 px-4 text-slate-600">{po.items?.length || 0} batches</td>
                  <td className="py-3 px-4 text-slate-600">₹{po.subtotal?.toFixed(2)}</td>
                  <td className="py-3 px-4 font-bold text-slate-900">₹{po.totalAmount?.toFixed(2)}</td>
                  <td className="py-3 px-4 text-right">
                    <button
                      onClick={() => setSelectedPO(po)}
                      className="p-1.5 text-slate-400 hover:text-brand-600 hover:bg-slate-100 rounded-lg transition-colors inline-flex items-center gap-1 font-semibold text-xs"
                    >
                      <Eye className="w-4 h-4" /> Details
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* New Purchase Order Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title="Create Purchase Order & Receive Stock"
        maxWidth="max-w-4xl"
      >
        <form onSubmit={handleSubmitPO} className="space-y-4 text-xs">
          {modalError && (
            <div className="p-2.5 bg-rose-50 border border-rose-200 text-rose-700 rounded-xl font-medium">
              {modalError}
            </div>
          )}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 bg-slate-50 p-3 rounded-xl border border-slate-200">
            <div>
              <label className="block font-semibold text-slate-700 uppercase tracking-wider mb-1">
                Select Supplier *
              </label>
              <select
                required
                value={supplierId}
                onChange={(e) => setSupplierId(e.target.value)}
                className="w-full px-3 py-2 bg-white border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500 text-slate-900"
              >
                {suppliers.map((s) => (
                  <option key={s._id} value={s._id}>
                    {s.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 uppercase tracking-wider mb-1">
                GST / Freight Amount (₹)
              </label>
              <input
                type="number"
                step="0.01"
                min={0}
                value={taxAmount}
                onChange={(e) => setTaxAmount(parseFloat(e.target.value) || 0)}
                className="w-full px-3 py-2 bg-white border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500 text-slate-900"
              />
            </div>
          </div>

          <div>
            <div className="flex justify-between items-center mb-2">
              <span className="font-bold text-slate-800 uppercase tracking-wider">Purchase Items & Batch Details</span>
              <button
                type="button"
                onClick={handleAddItemRow}
                className="text-brand-600 hover:text-brand-700 font-semibold flex items-center gap-1"
              >
                <Plus className="w-3.5 h-3.5" /> Add Another Item
              </button>
            </div>

            <div className="space-y-2.5 max-h-72 overflow-y-auto pr-1">
              {items.map((it, idx) => (
                <div key={idx} className="p-3 bg-slate-50 border border-slate-200 rounded-xl grid grid-cols-2 sm:grid-cols-12 gap-2 items-center">
                  <div className="col-span-2 sm:col-span-3">
                    <label className="block text-[10px] font-semibold text-slate-500 uppercase mb-0.5">Medicine</label>
                    <select
                      value={it.medicine}
                      onChange={(e) => handleItemChange(idx, 'medicine', e.target.value)}
                      className="w-full p-1.5 bg-white border border-slate-200 rounded-lg text-xs"
                    >
                      {medicines.map((m) => (
                        <option key={m._id} value={m._id}>
                          {m.name}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="col-span-1 sm:col-span-2">
                    <label className="block text-[10px] font-semibold text-slate-500 uppercase mb-0.5">Batch #</label>
                    <input
                      type="text"
                      required
                      value={it.batchNumber}
                      onChange={(e) => handleItemChange(idx, 'batchNumber', e.target.value)}
                      className="w-full p-1.5 bg-white border border-slate-200 rounded-lg text-xs font-mono"
                    />
                  </div>
                  <div className="col-span-1 sm:col-span-1">
                    <label className="block text-[10px] font-semibold text-slate-500 uppercase mb-0.5">Qty</label>
                    <input
                      type="number"
                      required
                      min={1}
                      value={it.quantity}
                      onChange={(e) => handleItemChange(idx, 'quantity', parseInt(e.target.value) || 0)}
                      className="w-full p-1.5 bg-white border border-slate-200 rounded-lg text-xs"
                    />
                  </div>
                  <div className="col-span-1 sm:col-span-2">
                    <label className="block text-[10px] font-semibold text-slate-500 uppercase mb-0.5">Buy Price (₹)</label>
                    <input
                      type="number"
                      step="0.01"
                      required
                      min={0.01}
                      value={it.purchasePrice}
                      onChange={(e) => handleItemChange(idx, 'purchasePrice', parseFloat(e.target.value) || 0)}
                      className="w-full p-1.5 bg-white border border-slate-200 rounded-lg text-xs"
                    />
                  </div>
                  <div className="col-span-1 sm:col-span-3">
                    <label className="block text-[10px] font-semibold text-slate-500 uppercase mb-0.5">Expiry Date</label>
                    <input
                      type="date"
                      required
                      value={it.expiryDate}
                      onChange={(e) => handleItemChange(idx, 'expiryDate', e.target.value)}
                      className="w-full p-1.5 bg-white border border-slate-200 rounded-lg text-xs"
                    />
                  </div>
                  <div className="col-span-2 sm:col-span-1 text-center pt-1 sm:pt-3">
                    {items.length > 1 && (
                      <button
                        type="button"
                        onClick={() => handleRemoveItemRow(idx)}
                        className="p-1 text-rose-500 hover:bg-rose-50 rounded"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="flex justify-between items-center p-3 bg-slate-100 rounded-xl text-xs font-bold text-slate-800">
            <span>Calculated Subtotal: ₹{calculateSubtotal().toFixed(2)}</span>
            <span className="text-base text-brand-700">
              Total Order: ₹{(calculateSubtotal() + (Number(taxAmount) || 0)).toFixed(2)}
            </span>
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
              Intake & Receive Stock
            </button>
          </div>
        </form>
      </Modal>

      {/* PO Details Modal */}
      <Modal
        isOpen={Boolean(selectedPO)}
        onClose={() => setSelectedPO(null)}
        title={`Purchase Order: ${selectedPO?.purchaseNumber || ''}`}
        maxWidth="max-w-2xl"
      >
        <div className="space-y-3 text-xs">
          <div className="flex justify-between border-b pb-3 text-slate-600">
            <div>
              <p className="font-bold text-slate-900">{selectedPO?.supplier?.name}</p>
              <p>{selectedPO?.supplier?.email}</p>
            </div>
            <div className="text-right">
              <p className="font-bold text-slate-900">{new Date(selectedPO?.purchaseDate).toLocaleDateString()}</p>
              <p className="text-emerald-600 font-bold">STATUS: RECEIVED</p>
            </div>
          </div>

          <table className="min-w-full divide-y divide-slate-200 text-left">
            <thead className="bg-slate-50 font-bold uppercase text-slate-500">
              <tr>
                <th className="p-2">Medicine</th>
                <th className="p-2 font-mono">Batch</th>
                <th className="p-2 text-center">Qty</th>
                <th className="p-2 text-right">Cost</th>
                <th className="p-2 text-right">Total</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {selectedPO?.items?.map((it, idx) => (
                <tr key={idx}>
                  <td className="p-2 font-medium">{it.medicine?.name}</td>
                  <td className="p-2 font-mono">{it.batchNumber}</td>
                  <td className="p-2 text-center font-bold">{it.quantity}</td>
                  <td className="p-2 text-right">₹{it.purchasePrice?.toFixed(2)}</td>
                  <td className="p-2 text-right font-bold">₹{it.subtotal?.toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>

          <div className="text-right pt-2 border-t font-bold text-sm text-slate-900">
            Total Purchase: ₹{selectedPO?.totalAmount?.toFixed(2)}
          </div>
        </div>
      </Modal>
    </div>
  );
};

export default PurchaseManagement;

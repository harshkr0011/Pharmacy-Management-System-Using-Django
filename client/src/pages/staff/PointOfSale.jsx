import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import InvoiceModal from '../../components/common/InvoiceModal';
import Badge from '../../components/common/Badge';
import {
  Search,
  Plus,
  Minus,
  Trash2,
  Receipt,
  CreditCard,
  IndianRupee,
  Smartphone,
  Wallet,
  Sparkles,
  CheckCircle2,
} from 'lucide-react';

const PointOfSale = () => {
  const [medicines, setMedicines] = useState([]);
  const [search, setSearch] = useState('');
  const [cart, setCart] = useState([]);
  const [paymentMethod, setPaymentMethod] = useState('cash');
  const [discount, setDiscount] = useState(0);
  const [customerName, setCustomerName] = useState('Walk-in Customer');
  const [customerPhone, setCustomerPhone] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);
  const [feedback, setFeedback] = useState({ type: '', text: '' });
  const [generatedInvoice, setGeneratedInvoice] = useState(null);
  const [activeMobileTab, setActiveMobileTab] = useState('catalog');

  const loadMedicines = async () => {
    try {
      const res = await api.get(`/medicines?search=${encodeURIComponent(search)}&limit=100`);
      if (res.data?.success) setMedicines(res.data.medicines);
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    const timer = setTimeout(() => {
      loadMedicines();
    }, 150);
    return () => clearTimeout(timer);
  }, [search]);

  const handleAddToCart = (med) => {
    if (med.eligibleStock <= 0) {
      setFeedback({ type: 'error', text: `'${med.name}' has 0 eligible non-expired stock.` });
      return;
    }

    setCart((prev) => {
      const existing = prev.find((item) => item.medicineId === med._id);
      if (existing) {
        if (existing.quantity >= med.eligibleStock) {
          setFeedback({ type: 'error', text: `Cannot exceed eligible available stock (${med.eligibleStock} units).` });
          return prev;
        }
        return prev.map((item) =>
          item.medicineId === med._id ? { ...item, quantity: item.quantity + 1 } : item
        );
      }
      return [
        ...prev,
        {
          medicineId: med._id,
          name: med.name,
          genericName: med.genericName,
          sku: med.sku,
          price: med.price,
          taxRate: med.taxRate ?? 5,
          eligibleStock: med.eligibleStock,
          quantity: 1,
        },
      ];
    });
  };

  const handleUpdateQty = (medicineId, newQty, maxStock) => {
    if (newQty <= 0) {
      handleRemoveItem(medicineId);
      return;
    }
    if (newQty > maxStock) {
      setFeedback({ type: 'error', text: `Requested quantity exceeds eligible stock (${maxStock} units).` });
      return;
    }
    setCart((prev) =>
      prev.map((item) => (item.medicineId === medicineId ? { ...item, quantity: newQty } : item))
    );
  };

  const handleRemoveItem = (medicineId) => {
    setCart((prev) => prev.filter((item) => item.medicineId !== medicineId));
  };

  const handleClearCart = () => {
    setCart([]);
    setDiscount(0);
  };

  // Calculations
  const subtotal = cart.reduce((acc, it) => acc + it.price * it.quantity, 0);
  const taxAmount = cart.reduce((acc, it) => acc + (it.price * it.quantity * it.taxRate) / 100, 0);
  const safeDiscount = Math.max(0, Number(discount || 0));
  const totalAmount = Math.max(0, subtotal + taxAmount - safeDiscount);

  const handleCheckout = async (e) => {
    e.preventDefault();
    if (cart.length === 0) {
      setFeedback({ type: 'error', text: 'Cart is empty. Add medicines first.' });
      return;
    }

    setIsProcessing(true);
    setFeedback({ type: '', text: '' });

    try {
      // Send idempotency key to prevent double deduction
      const idempotencyKey = `POS-${Date.now()}-${Math.floor(1000 + Math.random() * 9000)}`;

      const res = await api.post(
        '/sales',
        {
          items: cart.map((it) => ({
            medicineId: it.medicineId,
            quantity: it.quantity,
            unitPrice: it.price,
          })),
          paymentMethod,
          discount: safeDiscount,
          customerInfo: {
            name: customerName.trim() || 'Walk-in Customer',
            phone: customerPhone.trim(),
          },
        },
        {
          headers: { 'Idempotency-Key': idempotencyKey },
        }
      );

      if (res.data?.success) {
        setGeneratedInvoice(res.data.sale);
        setFeedback({ type: 'success', text: `Invoice ${res.data.sale.invoiceNumber} processed successfully via FEFO!` });
        handleClearCart();
        loadMedicines(); // Refresh stock
      }
    } catch (err) {
      setFeedback({ type: 'error', text: err.response?.data?.message || 'Checkout failed.' });
    } finally {
      setIsProcessing(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight">Point of Sale (POS)</h1>
          <p className="text-sm text-slate-500 font-medium">
            Fast billing terminal with real-time FEFO batch allocation and instant receipt generation
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant="success" size="lg">
            <Sparkles className="w-3.5 h-3.5 mr-1 text-emerald-600" /> FEFO Auto-Allocation Enforced
          </Badge>
        </div>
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

      {/* Mobile Tab Switcher (Phone & Small Tablet) */}
      <div className="flex lg:hidden rounded-xl bg-slate-200/80 p-1 text-xs font-bold shadow-inner">
        <button
          type="button"
          onClick={() => setActiveMobileTab('catalog')}
          className={`flex-1 py-2 px-3 rounded-lg transition-all flex items-center justify-center gap-1.5 ${
            activeMobileTab === 'catalog'
              ? 'bg-white text-brand-700 shadow-sm'
              : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          <Search className="w-4 h-4" /> Medicines ({medicines.length})
        </button>
        <button
          type="button"
          onClick={() => setActiveMobileTab('cart')}
          className={`flex-1 py-2 px-3 rounded-lg transition-all flex items-center justify-center gap-1.5 ${
            activeMobileTab === 'cart'
              ? 'bg-white text-brand-700 shadow-sm'
              : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          <Receipt className="w-4 h-4" /> Cart ({cart.length}) &bull; ₹{totalAmount.toFixed(2)}
        </button>
      </div>

      {/* POS Layout: Left (Catalog) & Right (Billing Panel) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: Product Search & Quick Add */}
        <div className={`lg:col-span-7 2xl:col-span-8 space-y-4 ${activeMobileTab === 'cart' ? 'hidden lg:block' : 'block'}`}>
          <div className="bg-white p-3.5 sm:p-4 rounded-2xl border border-slate-200/80 shadow-sm">
            <div className="relative">
              <Search className="w-4 h-4 absolute left-3 top-3 text-slate-400" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Scan barcode or type medicine name / SKU..."
                className="w-full pl-9 pr-8 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs sm:text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 text-slate-900"
              />
              {search && (
                <button
                  onClick={() => setSearch('')}
                  className="absolute right-2.5 top-2.5 text-slate-400 hover:text-slate-600 text-xs p-1"
                >
                  &times;
                </button>
              )}
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 2xl:grid-cols-3 3xl:grid-cols-4 gap-3 max-h-[600px] 3xl:max-h-[850px] overflow-y-auto pr-1">
            {medicines.map((med) => (
              <div
                key={med._id}
                onClick={() => handleAddToCart(med)}
                className={`bg-white p-4 rounded-2xl border transition-all duration-150 cursor-pointer flex flex-col justify-between ${
                  med.eligibleStock > 0
                    ? 'border-slate-200 hover:border-brand-500 hover:shadow-card-hover hover:-translate-y-0.5'
                    : 'border-slate-100 bg-slate-50/70 opacity-60 cursor-not-allowed'
                }`}
              >
                <div>
                  <div className="flex justify-between items-start mb-1">
                    <span className="font-bold text-slate-900 text-sm leading-tight">{med.name}</span>
                    <span className="font-mono text-xs font-bold text-brand-700 bg-brand-50 px-2 py-0.5 rounded border border-brand-100">
                      ₹{med.price?.toFixed(2)}
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-400 font-medium line-clamp-1">{med.genericName}</p>
                </div>

                <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between text-xs">
                  <div>
                    {med.eligibleStock > 0 ? (
                      <span className="text-[11px] font-semibold text-emerald-700 flex items-center gap-1">
                        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500 shrink-0" /> {med.eligibleStock} available
                      </span>
                    ) : (
                      <span className="text-[11px] font-semibold text-rose-600">Out of Stock</span>
                    )}
                  </div>
                  <button
                    disabled={med.eligibleStock <= 0}
                    className="p-1.5 bg-brand-50 hover:bg-brand-600 text-brand-700 hover:text-white rounded-lg transition-colors btn-tactile"
                  >
                    <Plus className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Right Column: Billing & Cart Summary */}
        <div className={`lg:col-span-5 2xl:col-span-4 bg-white p-4 sm:p-6 rounded-2xl border border-slate-200/80 shadow-sm flex flex-col justify-between ${activeMobileTab === 'catalog' ? 'hidden lg:flex' : 'flex'}`}>
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-slate-100 mb-4">
              <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                <Receipt className="w-4 h-4 text-brand-600" /> Current Sale Cart ({cart.length})
              </h2>
              {cart.length > 0 && (
                <button onClick={handleClearCart} className="text-xs text-rose-500 hover:text-rose-600 font-semibold">
                  Clear
                </button>
              )}
            </div>

            {/* Customer info */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 mb-4 bg-slate-50 p-2.5 rounded-xl text-xs">
              <div>
                <label className="block text-[10px] text-slate-500 font-semibold mb-0.5">Customer Name</label>
                <input
                  type="text"
                  value={customerName}
                  onChange={(e) => setCustomerName(e.target.value)}
                  placeholder="Walk-in Customer"
                  className="w-full p-1.5 bg-white border border-slate-200 rounded text-xs"
                />
              </div>
              <div>
                <label className="block text-[10px] text-slate-500 font-semibold mb-0.5">Phone Number</label>
                <input
                  type="text"
                  value={customerPhone}
                  onChange={(e) => setCustomerPhone(e.target.value)}
                  placeholder="Optional"
                  className="w-full p-1.5 bg-white border border-slate-200 rounded text-xs"
                />
              </div>
            </div>

            {/* Cart Items list */}
            <div className="space-y-2 max-h-56 overflow-y-auto pr-1 mb-4">
              {cart.map((item) => (
                <div key={item.medicineId} className="p-2.5 bg-slate-50 rounded-xl border border-slate-200 text-xs flex items-center justify-between">
                  <div className="flex-1 mr-2 min-w-0">
                    <div className="font-bold text-slate-900 break-words">{item.name}</div>
                    <div className="text-[10px] text-slate-400 font-mono">
                      ₹{item.price?.toFixed(2)} x {item.quantity} = ₹{(item.price * item.quantity).toFixed(2)}
                    </div>
                  </div>
                  <div className="flex items-center space-x-1.5">
                    <button
                      onClick={() => handleUpdateQty(item.medicineId, item.quantity - 1, item.eligibleStock)}
                      className="p-1 bg-white border border-slate-200 rounded text-slate-600 hover:bg-slate-100"
                    >
                      <Minus className="w-3 h-3" />
                    </button>
                    <span className="font-bold text-slate-900 w-6 text-center">{item.quantity}</span>
                    <button
                      onClick={() => handleUpdateQty(item.medicineId, item.quantity + 1, item.eligibleStock)}
                      className="p-1 bg-white border border-slate-200 rounded text-slate-600 hover:bg-slate-100"
                    >
                      <Plus className="w-3 h-3" />
                    </button>
                    <button
                      onClick={() => handleRemoveItem(item.medicineId)}
                      className="p-1 text-rose-500 hover:bg-rose-50 rounded ml-1"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              ))}
              {cart.length === 0 && (
                <div className="py-8 text-center text-xs text-slate-400">
                  Cart is empty. Click medicines on the left to add items.
                </div>
              )}
            </div>

            {/* Payment Method Selector */}
            <div className="mb-4">
              <label className="block text-[11px] font-bold text-slate-700 uppercase tracking-wider mb-2">
                Payment Method
              </label>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                {[
                  { id: 'cash', label: 'Cash', icon: IndianRupee },
                  { id: 'upi', label: 'UPI / QR', icon: Smartphone },
                  { id: 'card', label: 'Card / RuPay', icon: CreditCard },
                  { id: 'wallet', label: 'Wallet', icon: Wallet },
                ].map((pm) => {
                  const Icon = pm.icon;
                  return (
                    <button
                      key={pm.id}
                      type="button"
                      onClick={() => setPaymentMethod(pm.id)}
                      className={`p-2 rounded-xl border flex flex-col items-center justify-center gap-1 text-xs font-semibold transition-all ${
                        paymentMethod === pm.id
                          ? 'border-brand-500 bg-brand-50 text-brand-700 shadow-sm'
                          : 'border-slate-200 text-slate-600 hover:bg-slate-50'
                      }`}
                    >
                      <Icon className="w-4 h-4" />
                      <span>{pm.label}</span>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Calculations Breakdown */}
            <div className="space-y-1.5 text-xs border-t pt-3 text-slate-600">
              <div className="flex justify-between">
                <span>Subtotal:</span>
                <span className="font-semibold text-slate-900">₹{subtotal.toFixed(2)}</span>
              </div>
              <div className="flex justify-between">
                <span>GST (Est. 5% / 12%):</span>
                <span className="font-semibold text-slate-900">₹{taxAmount.toFixed(2)}</span>
              </div>
              <div className="flex justify-between items-center">
                <span>Discount (₹):</span>
                <input
                  type="number"
                  min={0}
                  value={discount}
                  onChange={(e) => setDiscount(Math.max(0, parseFloat(e.target.value) || 0))}
                  className="w-20 p-1 bg-slate-50 border border-slate-200 rounded text-right text-xs"
                />
              </div>
              <div className="flex justify-between text-base font-extrabold text-slate-900 pt-2 border-t border-slate-200">
                <span>Payable Amount:</span>
                <span className="text-brand-600">₹{totalAmount.toFixed(2)}</span>
              </div>
            </div>
          </div>

          <button
            onClick={handleCheckout}
            disabled={isProcessing || cart.length === 0}
            className="w-full mt-5 py-3 px-4 bg-brand-600 hover:bg-brand-700 text-white rounded-xl text-sm font-bold shadow-md hover:shadow-lg transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2 btn-tactile"
          >
            {isProcessing ? 'FEFO Allocating & Processing...' : `Complete Sale (₹${totalAmount.toFixed(2)})`}
          </button>
        </div>
      </div>

      {/* Floating Bottom Bar for Mobile when Cart has items */}
      {cart.length > 0 && activeMobileTab === 'catalog' && (
        <div className="lg:hidden fixed bottom-4 left-3 right-3 z-20 bg-slate-900/95 text-white p-3.5 rounded-2xl shadow-2xl backdrop-blur-md flex items-center justify-between border border-slate-700/50 animate-slide-up">
          <div>
            <div className="text-[11px] text-slate-300 font-semibold">{cart.length} item{cart.length > 1 ? 's' : ''} in cart</div>
            <div className="text-base font-extrabold text-brand-400">₹{totalAmount.toFixed(2)}</div>
          </div>
          <button
            onClick={() => setActiveMobileTab('cart')}
            className="px-4 py-2.5 bg-brand-600 hover:bg-brand-700 text-white font-bold text-xs rounded-xl shadow-sm transition-all btn-tactile flex items-center gap-1.5"
          >
            <Receipt className="w-4 h-4" /> View Cart & Checkout
          </button>
        </div>
      )}

      {/* Generated Tax Invoice Modal */}
      <InvoiceModal
        isOpen={Boolean(generatedInvoice)}
        onClose={() => setGeneratedInvoice(null)}
        invoice={generatedInvoice}
      />
    </div>
  );
};

export default PointOfSale;

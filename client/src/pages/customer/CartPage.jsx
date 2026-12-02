import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useCart } from '../../context/CartContext';
import { useAuth } from '../../context/AuthContext';
import api from '../../services/api';
import InvoiceModal from '../../components/common/InvoiceModal';
import { Trash2, Plus, Minus, ShoppingBag, ArrowRight } from 'lucide-react';

const CartPage = () => {
  const { cartItems, updateQuantity, removeFromCart, clearCart, subtotal, taxAmount, totalAmount } = useCart();
  const { user } = useAuth();
  const navigate = useNavigate();

  const [paymentMethod, setPaymentMethod] = useState('upi');
  const [shippingAddress, setShippingAddress] = useState('Flat 402, Green Glen Layout, Bellandur, Bengaluru, Karnataka - 560103');
  const [isCheckingOut, setIsCheckingOut] = useState(false);
  const [error, setError] = useState('');
  const [invoice, setInvoice] = useState(null);

  const handleCheckout = async (e) => {
    e.preventDefault();
    if (cartItems.length === 0) return;
    if (!user) {
      navigate('/login');
      return;
    }

    const invalidItems = cartItems.filter((it) => !/^\d+$/.test(String(it.medicineId ?? '').trim()));
    if (invalidItems.length > 0) {
      invalidItems.forEach((it) => removeFromCart(it.medicineId));
      setError('Removed outdated cart items with invalid IDs. Please re-add medicines from the catalog.');
      return;
    }

    setIsCheckingOut(true);
    setError('');

    try {
      const idempotencyKey = `CUST-${Date.now()}-${Math.floor(1000 + Math.random() * 9000)}`;

      const res = await api.post(
        '/sales',
        {
          items: cartItems.map((it) => ({
            medicineId: Number(it.medicineId),
            quantity: it.quantity,
            unitPrice: it.price,
          })),
          paymentMethod,
          customerInfo: {
            name: user.name,
            email: user.email,
            phone: user.phone || 'N/A',
            address: shippingAddress,
          },
        },
        {
          headers: { 'Idempotency-Key': idempotencyKey },
        }
      );

      if (res.data?.success) {
        setInvoice(res.data.sale);
        clearCart();
      }
    } catch (err) {
      setError(err.response?.data?.message || err.response?.data?.detail || 'Checkout failed. Please try again.');
    } finally {
      setIsCheckingOut(false);
    }
  };

  if (cartItems.length === 0 && !invoice) {
    return (
      <div className="bg-white rounded-3xl p-12 text-center max-w-lg mx-auto border border-slate-200/80 shadow-sm mt-10">
        <div className="w-16 h-16 rounded-full bg-slate-100 flex items-center justify-center mx-auto text-slate-400 mb-4">
          <ShoppingBag className="w-8 h-8" />
        </div>
        <h2 className="text-xl font-bold text-slate-900 mb-2">Your Cart is Empty</h2>
        <p className="text-xs text-slate-500 mb-6">
          Explore our certified medicine catalog to add prescription products or health supplements.
        </p>
        <Link
          to="/shop"
          className="inline-flex items-center gap-2 px-6 py-2.5 bg-brand-600 hover:bg-brand-700 text-white rounded-xl text-xs font-bold transition-all shadow-md"
        >
          Browse Catalogue <ArrowRight className="w-4 h-4" />
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight">Shopping Cart & Checkout</h1>
        <p className="text-sm text-slate-500 font-medium">
          Review selected medicines and complete your order
        </p>
      </div>

      {error && (
        <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 rounded-xl text-xs font-semibold">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Cart items list (7 cols on laptop, 8 on TV) */}
        <div className="lg:col-span-7 2xl:col-span-8 space-y-3">
          <div className="bg-white rounded-2xl border border-slate-200/80 shadow-sm divide-y divide-slate-100 overflow-hidden">
            {cartItems.map((item) => (
              <div key={item.medicineId} className="p-3.5 sm:p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                  <h3 className="font-bold text-slate-900 text-sm">{item.name}</h3>
                  <p className="text-xs text-slate-400 font-mono">SKU: {item.sku || 'MED-GEN'}</p>
                  <p className="text-xs text-brand-700 font-bold mt-1">₹{item.price?.toFixed(2)} / unit</p>
                </div>
                <div className="flex items-center justify-between sm:justify-end space-x-3 pt-2 sm:pt-0 border-t sm:border-t-0 border-slate-100">
                  <div className="flex items-center space-x-1.5 bg-slate-100 p-1 rounded-xl">
                    <button
                      onClick={() => updateQuantity(item.medicineId, item.quantity - 1)}
                      className="p-1 bg-white rounded-lg text-slate-600 hover:bg-slate-50 shadow-xs"
                    >
                      <Minus className="w-3.5 h-3.5" />
                    </button>
                    <span className="w-8 text-center text-xs font-bold text-slate-900">{item.quantity}</span>
                    <button
                      onClick={() => updateQuantity(item.medicineId, item.quantity + 1)}
                      disabled={
                        typeof (item.eligibleStock ?? item.medicine?.eligibleStock) === 'number' &&
                        item.quantity >= (item.eligibleStock ?? item.medicine?.eligibleStock)
                      }
                      className="p-1 bg-white rounded-lg text-slate-600 hover:bg-slate-50 shadow-xs disabled:opacity-40 disabled:cursor-not-allowed"
                    >
                      <Plus className="w-3.5 h-3.5" />
                    </button>
                  </div>
                  <div className="text-right min-w-[70px]">
                    <span className="font-extrabold text-slate-900 text-sm">
                      ₹{(item.price * item.quantity).toFixed(2)}
                    </span>
                  </div>
                  <button
                    onClick={() => removeFromCart(item.medicineId)}
                    className="p-2 text-slate-400 hover:text-rose-600 hover:bg-rose-50 rounded-xl transition-colors"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>

          <div className="flex justify-between items-center text-xs px-2">
            <button onClick={clearCart} className="text-rose-600 font-semibold hover:underline">
              Empty Cart
            </button>
            <Link to="/shop" className="text-brand-600 font-semibold hover:underline">
              + Continue Shopping
            </Link>
          </div>
        </div>

        {/* Order Summary & Payment (5 cols on laptop, 4 on TV) */}
        <div className="lg:col-span-5 2xl:col-span-4 bg-white p-4 sm:p-6 rounded-2xl border border-slate-200/80 shadow-sm space-y-4">
          <h2 className="text-base font-bold text-slate-900 border-b pb-3">Order Summary</h2>

          <div className="space-y-2 text-xs text-slate-600">
            <div className="flex justify-between">
              <span>Subtotal:</span>
              <span className="font-semibold text-slate-900">₹{subtotal.toFixed(2)}</span>
            </div>
            <div className="flex justify-between">
              <span>GST / Tax:</span>
              <span className="font-semibold text-slate-900">₹{taxAmount.toFixed(2)}</span>
            </div>
            <div className="flex justify-between">
              <span>Standard Delivery:</span>
              <span className="text-emerald-600 font-semibold">FREE</span>
            </div>
            <div className="flex justify-between text-base font-extrabold text-slate-900 pt-3 border-t">
              <span>Order Total:</span>
              <span className="text-brand-600">₹{totalAmount.toFixed(2)}</span>
            </div>
          </div>

          <form onSubmit={handleCheckout} className="space-y-4 pt-3 border-t text-xs">
            <div>
              <label className="block font-semibold text-slate-700 uppercase tracking-wider mb-1">
                Delivery Address (India)
              </label>
              <textarea
                rows={2}
                required
                value={shippingAddress}
                onChange={(e) => setShippingAddress(e.target.value)}
                placeholder="Flat / Door No, Apartment, Street, City, State, PIN Code..."
                className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 uppercase tracking-wider mb-1">
                Payment Option
              </label>
              <div className="grid grid-cols-1 xs:grid-cols-3 gap-2">
                {[
                  { id: 'upi', label: 'UPI / QR' },
                  { id: 'cash', label: 'Cash on Delivery' },
                  { id: 'card', label: 'RuPay / Card' },
                ].map((pm) => (
                  <button
                    key={pm.id}
                    type="button"
                    onClick={() => setPaymentMethod(pm.id)}
                    className={`py-2 px-2 text-xs font-semibold rounded-xl border uppercase tracking-wider btn-tactile ${
                      paymentMethod === pm.id
                        ? 'border-brand-500 bg-brand-50 text-brand-700 shadow-sm'
                        : 'border-slate-200 text-slate-600 hover:bg-slate-50'
                    }`}
                  >
                    {pm.label}
                  </button>
                ))}
              </div>
            </div>

            <button
              type="submit"
              disabled={isCheckingOut || cartItems.length === 0}
              className="w-full py-3.5 px-4 bg-brand-600 hover:bg-brand-700 text-white rounded-xl text-sm font-bold shadow-md hover:shadow-lg transition-all disabled:opacity-50 btn-tactile"
            >
              {isCheckingOut ? 'Securing Stock with FEFO...' : `Confirm & Place Order (₹${totalAmount.toFixed(2)})`}
            </button>
          </form>
        </div>
      </div>

      <InvoiceModal isOpen={Boolean(invoice)} onClose={() => setInvoice(null)} invoice={invoice} />
    </div>
  );
};

export default CartPage;

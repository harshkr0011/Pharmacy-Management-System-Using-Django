import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import InvoiceModal from '../../components/common/InvoiceModal';
import Badge from '../../components/common/Badge';
import { Eye } from 'lucide-react';

const MyOrders = () => {
  const [orders, setOrders] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [selectedInvoice, setSelectedInvoice] = useState(null);

  useEffect(() => {
    const fetchOrders = async () => {
      try {
        setIsLoading(true);
        const res = await api.get('/sales');
        if (res.data?.success) setOrders(res.data.sales);
      } catch (err) {
        console.error(err);
      } finally {
        setIsLoading(false);
      }
    };
    fetchOrders();
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight">Order History & Invoices</h1>
        <p className="text-sm text-slate-500 font-medium">
          View your past medicine purchases and download verified pharmacy tax invoices
        </p>
      </div>

      <div className="bg-white rounded-2xl border border-slate-200/80 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="min-w-[650px] w-full divide-y divide-slate-200 text-left text-xs">
            <thead className="bg-slate-50 text-slate-500 font-bold uppercase tracking-wider">
              <tr>
                <th className="py-3 px-4">Invoice #</th>
                <th className="py-3 px-4">Order Date</th>
                <th className="py-3 px-4">Medicines</th>
                <th className="py-3 px-4">Payment</th>
                <th className="py-3 px-4">Total Amount</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Invoice</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white">
              {orders.map((o) => (
                <tr key={o._id} className="hover:bg-slate-50/60 transition-colors">
                  <td className="py-3 px-4 font-mono font-bold text-slate-900">{o.invoiceNumber}</td>
                  <td className="py-3 px-4 text-slate-500">{new Date(o.createdAt).toLocaleDateString()}</td>
                  <td className="py-3 px-4 text-slate-700">
                    {o.items?.map((it, idx) => (
                      <span key={idx}>
                        {it.medicineName} ({it.quantity}x){idx < o.items.length - 1 ? ', ' : ''}
                      </span>
                    ))}
                  </td>
                  <td className="py-3 px-4 capitalize font-medium text-slate-600">{o.paymentMethod}</td>
                  <td className="py-3 px-4 font-extrabold text-slate-900">₹{o.totalAmount?.toFixed(2)}</td>
                  <td className="py-3 px-4">
                    <Badge variant="success" size="sm">
                      {o.status}
                    </Badge>
                  </td>
                  <td className="py-3 px-4 text-right">
                    <button
                      onClick={() => setSelectedInvoice(o)}
                      className="px-2.5 py-1 text-slate-600 hover:text-brand-700 bg-slate-50 hover:bg-brand-50 border border-slate-200 rounded-lg text-xs font-semibold transition-colors inline-flex items-center gap-1"
                    >
                      <Eye className="w-3.5 h-3.5" /> View
                    </button>
                  </td>
                </tr>
              ))}
              {isLoading ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-400">
                    Loading your orders...
                  </td>
                </tr>
              ) : (
                orders.length === 0 && (
                  <tr>
                    <td colSpan={7} className="py-8 text-center text-slate-400">
                      You have no past orders yet.
                    </td>
                  </tr>
                )
              )}
            </tbody>
          </table>
        </div>
      </div>

      <InvoiceModal
        isOpen={Boolean(selectedInvoice)}
        onClose={() => setSelectedInvoice(null)}
        invoice={selectedInvoice}
      />
    </div>
  );
};

export default MyOrders;

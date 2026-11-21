import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import InvoiceModal from '../../components/common/InvoiceModal';
import Badge from '../../components/common/Badge';
import { Search, Eye, Filter } from 'lucide-react';

const SalesRecords = () => {
  const [sales, setSales] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [selectedInvoice, setSelectedInvoice] = useState(null);
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');

  const loadSales = async () => {
    try {
      setIsLoading(true);
      let url = '/sales?';
      if (startDate) url += `startDate=${startDate}&`;
      if (endDate) url += `endDate=${endDate}&`;
      const res = await api.get(url);
      if (res.data?.success) setSales(res.data.sales);
    } catch (err) {
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadSales();
  }, [startDate, endDate]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight">Sales & Billing Records</h1>
          <p className="text-sm text-slate-500 font-medium">
            Search invoices, verify batch allocations, and print historical tax receipts
          </p>
        </div>
      </div>

      {/* Date Filter Bar */}
      <div className="bg-white p-3.5 sm:p-4 rounded-2xl border border-slate-200/80 shadow-sm flex flex-col sm:flex-row gap-3 items-stretch sm:items-center">
        <span className="text-xs font-bold text-slate-600 uppercase flex items-center gap-1.5 shrink-0">
          <Filter className="w-3.5 h-3.5 text-brand-600" /> Date Filter:
        </span>
        <div className="flex items-center gap-2 flex-1">
          <input
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="w-full sm:w-auto p-2 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-700 focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
          <span className="text-xs text-slate-400">to</span>
          <input
            type="date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="w-full sm:w-auto p-2 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-700 focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>
        {(startDate || endDate) && (
          <button
            onClick={() => {
              setStartDate('');
              setEndDate('');
            }}
            className="text-xs font-bold text-rose-600 hover:text-rose-700 self-end sm:self-auto py-1 px-2.5 rounded-lg hover:bg-rose-50 transition-colors btn-tactile"
          >
            Clear Filter
          </button>
        )}
      </div>

      {/* Sales Table */}
      <div className="bg-white rounded-2xl border border-slate-200/80 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="min-w-[700px] w-full divide-y divide-slate-200 text-left text-xs">
            <thead className="bg-slate-50 text-slate-500 font-bold uppercase tracking-wider">
              <tr>
                <th className="py-3 px-4">Invoice #</th>
                <th className="py-3 px-4">Date & Time</th>
                <th className="py-3 px-4">Customer</th>
                <th className="py-3 px-4">Items Dispensed</th>
                <th className="py-3 px-4">Subtotal</th>
                <th className="py-3 px-4">Tax / GST</th>
                <th className="py-3 px-4">Total Amount</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Invoice</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white">
              {sales.map((sale) => (
                <tr key={sale._id} className="hover:bg-slate-50/60 transition-colors">
                  <td className="py-3 px-4 font-mono font-bold text-slate-900">{sale.invoiceNumber}</td>
                  <td className="py-3 px-4 text-slate-500">
                    <div>{new Date(sale.createdAt).toLocaleDateString()}</div>
                    <div className="text-[10px] text-slate-400">{new Date(sale.createdAt).toLocaleTimeString()}</div>
                  </td>
                  <td className="py-3 px-4">
                    <div className="font-bold text-slate-900">
                      {sale.customer?.name || sale.customerInfo?.name || 'Walk-in Customer'}
                    </div>
                    <div className="text-[10px] text-slate-400 uppercase font-semibold">{sale.paymentMethod}</div>
                  </td>
                  <td className="py-3 px-4 text-slate-600">
                    <span className="font-semibold text-slate-800">{sale.items?.length || 0}</span> products
                  </td>
                  <td className="py-3 px-4 text-slate-600">₹{sale.subtotal?.toFixed(2)}</td>
                  <td className="py-3 px-4 text-slate-600">₹{sale.taxAmount?.toFixed(2)}</td>
                  <td className="py-3 px-4 font-bold text-slate-900 text-sm">₹{sale.totalAmount?.toFixed(2)}</td>
                  <td className="py-3 px-4">
                    <Badge
                      variant={
                        sale.status === 'completed'
                          ? 'success'
                          : sale.status === 'refunded'
                          ? 'danger'
                          : 'warning'
                      }
                      size="sm"
                    >
                      {sale.status}
                    </Badge>
                  </td>
                  <td className="py-3 px-4 text-right">
                    <button
                      onClick={() => setSelectedInvoice(sale)}
                      className="px-2.5 py-1 text-slate-600 hover:text-brand-700 bg-slate-50 hover:bg-brand-50 border border-slate-200 rounded-lg text-xs font-semibold transition-colors inline-flex items-center gap-1"
                    >
                      <Eye className="w-3.5 h-3.5" /> View
                    </button>
                  </td>
                </tr>
              ))}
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

export default SalesRecords;

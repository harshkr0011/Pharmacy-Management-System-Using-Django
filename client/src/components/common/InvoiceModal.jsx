import React, { useEffect } from 'react';
import Modal from './Modal';
import { Printer, Pill, CheckCircle2 } from 'lucide-react';

const InvoiceModal = ({ isOpen, onClose, invoice }) => {
  useEffect(() => {
    if (isOpen && invoice) {
      document.body.classList.add('has-printable-invoice');
    } else {
      document.body.classList.remove('has-printable-invoice');
    }
    return () => {
      document.body.classList.remove('has-printable-invoice');
    };
  }, [isOpen, invoice]);

  if (!invoice) return null;

  const handlePrint = () => {
    window.print();
  };

  const pharmacy = invoice.pharmacy || {
    name: 'PharmaCare Chemist & Druggists',
    address: 'Shop No. 14, Apollo Healthcare Complex, MG Road, Bengaluru, Karnataka - 560001',
    phone: '+91 80 2558 4321',
    email: 'support@pharmacare.in',
    taxId: 'GSTIN: 29AABCP1234M1Z8 | DL: KA-BLR-98765',
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Tax Invoice & Sales Receipt" maxWidth="max-w-3xl">
      <div id="printable-invoice" className="p-4 bg-white text-slate-800">
        {/* Header */}
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center border-b border-slate-200 pb-4 mb-4 gap-3">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 sm:w-12 sm:h-12 rounded-xl bg-brand-600 flex items-center justify-center text-white shadow-sm shrink-0">
              <Pill className="w-6 h-6 sm:w-7 sm:h-7 rotate-45" />
            </div>
            <div>
              <h2 className="text-lg sm:text-xl font-bold text-slate-900">{pharmacy.name}</h2>
              <p className="text-[11px] sm:text-xs text-slate-500">{pharmacy.address}</p>
              <p className="text-[11px] sm:text-xs text-slate-500">
                Phone: {pharmacy.phone} | GST/Tax ID: {pharmacy.taxId}
              </p>
            </div>
          </div>
          <div className="text-left sm:text-right w-full sm:w-auto pt-2 sm:pt-0 border-t sm:border-t-0 border-slate-100 flex sm:flex-col justify-between sm:justify-start items-center sm:items-end">
            <div className="inline-flex items-center gap-1.5 px-2.5 py-1 bg-emerald-50 text-emerald-700 border border-emerald-200 rounded-lg text-xs font-bold mb-1">
              <CheckCircle2 className="w-3.5 h-3.5" /> PAID
            </div>
            <div>
              <p className="text-xs font-mono font-bold text-slate-900">{invoice.invoiceNumber}</p>
              <p className="text-[10px] sm:text-xs text-slate-500">
                {new Date(invoice.invoiceDate || invoice.createdAt).toLocaleString()}
              </p>
            </div>
          </div>
        </div>

        {/* Billed To / Staff Info */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 bg-slate-50 p-3.5 rounded-xl mb-5 text-xs border border-slate-100">
          <div>
            <span className="text-slate-600 font-semibold uppercase tracking-wider block mb-1">Billed To:</span>
            <p className="font-bold text-slate-900 text-sm">{invoice.customer?.name || invoice.customerInfo?.name || 'Walk-in Customer'}</p>
            {(invoice.customer?.email || invoice.customerInfo?.email) && (
              <p className="text-slate-600">{invoice.customer?.email || invoice.customerInfo?.email}</p>
            )}
            {(invoice.customer?.phone || invoice.customerInfo?.phone) && (
              <p className="text-slate-600">Phone: {invoice.customer?.phone || invoice.customerInfo?.phone}</p>
            )}
          </div>
          <div className="text-left sm:text-right border-t sm:border-t-0 pt-2 sm:pt-0 border-slate-200/60">
            <span className="text-slate-600 font-semibold uppercase tracking-wider block mb-1">Transaction Details:</span>
            <p className="text-slate-700">Payment: <span className="font-semibold uppercase text-slate-900">{invoice.paymentMethod || 'Cash'}</span></p>
            <p className="text-slate-700">Cashier: <span className="font-semibold text-slate-900">{invoice.billedBy || invoice.createdBy?.name || 'Staff'}</span></p>
            <p className="text-slate-700">Inventory Allocation: <span className="font-semibold text-brand-600">FEFO Engine</span></p>
          </div>
        </div>

        {/* Itemized Table */}
        <div className="border border-slate-200 rounded-xl overflow-x-auto print:overflow-visible mb-6">
          <table className="min-w-[480px] print:min-w-0 w-full divide-y divide-slate-200 text-left text-xs">
            <thead className="bg-slate-100 text-slate-700 font-bold uppercase tracking-wider">
              <tr>
                <th className="py-2.5 px-3">Item / Medicine</th>
                <th className="py-2.5 px-3">Batch Allocation</th>
                <th className="py-2.5 px-3 text-center">Qty</th>
                <th className="py-2.5 px-3 text-right">Price</th>
                <th className="py-2.5 px-3 text-right">Total</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 bg-white">
              {invoice.items?.map((item, idx) => (
                <tr key={idx} className="hover:bg-slate-50/50">
                  <td className="py-2.5 px-3">
                    <span className="font-semibold text-slate-900">{item.medicineName}</span>
                  </td>
                  <td className="py-2.5 px-3 text-slate-500">
                    {item.batchAllocations && item.batchAllocations.length > 0 ? (
                      item.batchAllocations.map((b, bIdx) => (
                        <div key={bIdx} className="font-mono text-[11px]">
                          <span className="font-semibold text-slate-700">{b.batchNumber}</span> ({b.quantity}u, Exp: {new Date(b.expiryDate).toLocaleDateString()})
                        </div>
                      ))
                    ) : (
                      <span className="italic text-slate-400">Direct FEFO</span>
                    )}
                  </td>
                  <td className="py-2.5 px-3 text-center font-bold text-slate-800">{item.quantity}</td>
                  <td className="py-2.5 px-3 text-right text-slate-600">₹{item.unitPrice?.toFixed(2)}</td>
                  <td className="py-2.5 px-3 text-right font-semibold text-slate-900">
                    ₹{(item.subtotal || item.quantity * item.unitPrice)?.toFixed(2)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Calculation Totals */}
        <div className="flex justify-end mb-6">
          <div className="w-full sm:w-72 space-y-2 text-xs bg-slate-50/70 p-3 rounded-xl border border-slate-100">
            <div className="flex justify-between text-slate-600">
              <span>Subtotal:</span>
              <span className="font-semibold text-slate-900">₹{invoice.subtotal?.toFixed(2)}</span>
            </div>
            <div className="flex justify-between text-slate-600">
              <span>GST / Tax:</span>
              <span className="font-semibold text-slate-900">₹{invoice.taxAmount?.toFixed(2)}</span>
            </div>
            {invoice.discount > 0 && (
              <div className="flex justify-between text-emerald-600 font-semibold">
                <span>Discount:</span>
                <span>-₹{invoice.discount?.toFixed(2)}</span>
              </div>
            )}
            <div className="flex justify-between text-base font-bold text-slate-900 pt-2 border-t border-slate-200">
              <span>Total Amount:</span>
              <span className="text-brand-600">₹{invoice.totalAmount?.toFixed(2)}</span>
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="text-center pt-4 border-t border-slate-100 text-[11px] text-slate-600">
          <p>Thank you for choosing {pharmacy.name}. Please keep this invoice for returns or adjustments.</p>
          <p className="text-slate-600 mt-0.5">Medicines dispensed under strict First-Expiry, First-Out (FEFO) quality guidelines.</p>
        </div>
      </div>

      {/* Action Buttons */}
      <div className="mt-5 pt-4 border-t border-slate-100 flex flex-col-reverse sm:flex-row justify-end gap-2.5 sm:gap-3 no-print">
        <button
          onClick={onClose}
          className="w-full sm:w-auto px-4 py-2.5 border border-slate-200 text-slate-700 text-xs font-semibold rounded-xl hover:bg-slate-50 transition-colors btn-tactile text-center"
        >
          Close
        </button>
        <button
          onClick={handlePrint}
          className="w-full sm:w-auto flex items-center justify-center space-x-1.5 px-5 py-2.5 bg-brand-600 text-white text-xs font-bold rounded-xl hover:bg-brand-700 transition-colors shadow-sm btn-tactile"
        >
          <Printer className="w-4 h-4" />
          <span>Print Tax Invoice</span>
        </button>
      </div>
    </Modal>
  );
};

export default InvoiceModal;

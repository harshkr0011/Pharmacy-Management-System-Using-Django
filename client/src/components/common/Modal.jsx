import React, { useEffect } from 'react';
import { X } from 'lucide-react';

const Modal = ({ isOpen, onClose, title, children, maxWidth = 'max-w-2xl' }) => {
  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') onClose();
    };
    if (isOpen) {
      document.body.style.overflow = 'hidden';
      window.addEventListener('keydown', handleKeyDown);
    }
    return () => {
      document.body.style.overflow = 'unset';
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto no-print animate-fade-in">
      <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm transition-opacity" onClick={onClose} />
      <div className="flex min-h-full items-end sm:items-center justify-center p-0 sm:p-4 my-auto">
        <div
          className={`relative bg-white rounded-t-3xl sm:rounded-2xl shadow-2xl border border-slate-200 w-full ${maxWidth} max-h-[90vh] sm:max-h-[92vh] flex flex-col transform transition-all p-4 sm:p-6 animate-slide-up`}
          onClick={(e) => e.stopPropagation()}
        >
          {/* Mobile swipe/sheet drag bar */}
          <div className="w-12 h-1.5 bg-slate-200 rounded-full mx-auto mb-3 sm:hidden shrink-0" />

          <div className="flex items-center justify-between pb-3.5 border-b border-slate-100 mb-4 shrink-0">
            <h3 className="text-base sm:text-lg font-bold text-slate-900 line-clamp-1">{title}</h3>
            <button
              onClick={onClose}
              className="p-1.5 text-slate-400 hover:text-slate-700 hover:bg-slate-100 rounded-xl transition-colors shrink-0 ml-2 btn-tactile"
              aria-label="Close dialog"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
          <div className="overflow-y-auto flex-1 pr-0.5">{children}</div>
        </div>
      </div>
    </div>
  );
};

export default Modal;

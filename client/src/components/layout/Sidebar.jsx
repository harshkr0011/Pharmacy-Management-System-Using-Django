import React from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import {
  LayoutDashboard,
  Pill,
  Tags,
  Truck,
  Boxes,
  ShoppingBag,
  Receipt,
  RotateCcw,
  BarChart3,
  FileClock,
  Users,
  Calculator,
  BellRing,
  ShoppingBasket,
  ClipboardList,
  CalendarDays,
  Bot,
  X,
  Sparkles,
} from 'lucide-react';

const Sidebar = ({ isOpen, onClose }) => {
  const { role, quickLogin } = useAuth();
  const navigate = useNavigate();

  const adminLinks = [
    { name: 'Dashboard', path: '/admin/dashboard', icon: LayoutDashboard },
    { name: 'Medicines', path: '/admin/medicines', icon: Pill },
    { name: 'Categories', path: '/admin/categories', icon: Tags },
    { name: 'Suppliers', path: '/admin/suppliers', icon: Truck },
    { name: 'Batch Inventory', path: '/admin/inventory', icon: Boxes },
    { name: 'Purchases', path: '/admin/purchases', icon: ShoppingBag },
    { name: 'Sales & Billing', path: '/admin/sales', icon: Receipt },
    { name: 'Returns', path: '/admin/returns', icon: RotateCcw },
    { name: 'Reports & Analytics', path: '/admin/reports', icon: BarChart3 },
    { name: 'Audit Logs', path: '/admin/audit-logs', icon: FileClock },
    { name: 'Staff & Users', path: '/admin/users', icon: Users },
    { name: 'Calendar & Reminders', path: '/calendar', icon: CalendarDays },
  ];

  const staffLinks = [
    { name: 'Staff Dashboard', path: '/staff/dashboard', icon: LayoutDashboard },
    { name: 'Point of Sale (POS)', path: '/staff/pos', icon: Calculator },
    { name: 'Inventory Lookup', path: '/staff/inventory', icon: Boxes },
    { name: 'Alerts & Expiry', path: '/staff/alerts', icon: BellRing },
    { name: 'Sales History', path: '/admin/sales', icon: Receipt },
    { name: 'Calendar & Reminders', path: '/calendar', icon: CalendarDays },
  ];

  const customerLinks = [
    { name: 'Browse Medicines', path: '/shop', icon: ShoppingBasket },
    { name: 'My Cart', path: '/cart', icon: ShoppingBag },
    { name: 'Order History', path: '/my-orders', icon: ClipboardList },
    { name: 'Calendar & Refills', path: '/calendar', icon: CalendarDays },
  ];

  const currentLinks =
    role === 'admin'
      ? adminLinks
      : role === 'staff'
      ? staffLinks
      : customerLinks;

  const handleMobileLinkClick = () => {
    if (onClose) onClose();
  };

  const handleDemoSwitch = async (targetRole) => {
    try {
      await quickLogin(targetRole);
      if (targetRole === 'admin') navigate('/admin/dashboard');
      else if (targetRole === 'staff') navigate('/staff/dashboard');
      else navigate('/shop');
      if (onClose) onClose();
    } catch (err) {
      console.error('Demo switch error:', err);
    }
  };

  const sidebarContent = (
    <div className="flex flex-col justify-between h-full p-4 overflow-y-auto">
      <div className="space-y-3">
        {/* Mobile Header with close button */}
        <div className="flex items-center justify-between pb-3 border-b border-slate-100 md:hidden">
          <div className="flex items-center space-x-2">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-brand-600 to-emerald-400 flex items-center justify-center text-white shadow-xs">
              <Pill className="w-5 h-5 rotate-45" />
            </div>
            <span className="font-extrabold text-slate-900 text-sm">PharmaCare Menu</span>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 text-slate-400 hover:text-slate-700 hover:bg-slate-100 rounded-lg transition-colors"
            aria-label="Close menu"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Mobile & Tablet Quick Demo Switcher */}
        <div className="xl:hidden bg-slate-50 p-2.5 rounded-xl border border-slate-200">
          <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500 flex items-center gap-1 mb-2">
            <Sparkles className="w-3.5 h-3.5 text-amber-500" /> Switch Demo Role:
          </span>
          <div className="grid grid-cols-1 gap-1.5 text-xs">
            <button
              onClick={() => handleDemoSwitch('admin')}
              className={`py-1.5 px-2.5 rounded-lg font-bold text-left transition-all ${
                role === 'admin' ? 'bg-brand-600 text-white shadow-xs' : 'bg-white border text-slate-700 hover:bg-slate-100'
              }`}
            >
              Harsh (Admin)
            </button>
            <button
              onClick={() => handleDemoSwitch('staff')}
              className={`py-1.5 px-2.5 rounded-lg font-bold text-left transition-all ${
                role === 'staff' ? 'bg-brand-600 text-white shadow-xs' : 'bg-white border text-slate-700 hover:bg-slate-100'
              }`}
            >
              Dheeraj (Staff)
            </button>
            <button
              onClick={() => handleDemoSwitch('customer')}
              className={`py-1.5 px-2.5 rounded-lg font-bold text-left transition-all ${
                role === 'customer' ? 'bg-brand-600 text-white shadow-xs' : 'bg-white border text-slate-700 hover:bg-slate-100'
              }`}
            >
              Ashmit (Customer)
            </button>
          </div>
        </div>

        <div className="px-2 pt-1 text-[11px] font-bold uppercase tracking-wider text-slate-500">
          {role === 'admin' ? 'Administration' : role === 'staff' ? 'Staff Operations' : 'Customer Portal'}
        </div>

        <nav className="space-y-1">
          {currentLinks.map((link) => {
            const Icon = link.icon;
            return (
              <NavLink
                key={link.path}
                to={link.path}
                onClick={handleMobileLinkClick}
                className={({ isActive }) =>
                  `group flex items-center space-x-3 px-3.5 py-2.5 rounded-xl text-xs sm:text-sm font-semibold transition-all duration-150 btn-tactile ${
                    isActive
                      ? 'bg-gradient-to-r from-brand-50 to-emerald-50/60 text-brand-700 font-bold border border-brand-200/70 shadow-xs'
                      : 'text-slate-600 hover:bg-slate-100/80 hover:text-slate-900'
                  }`
                }
              >
                <Icon className="w-4 h-4 shrink-0 transition-transform duration-150 group-hover:scale-110" />
                <span>{link.name}</span>
              </NavLink>
            );
          })}

          <button
            type="button"
            onClick={() => {
              handleMobileLinkClick();
              window.dispatchEvent(new Event('pharmacare:open-chatbot'));
            }}
            className="w-full group flex items-center space-x-3 px-3.5 py-2.5 rounded-xl text-xs sm:text-sm font-semibold text-slate-600 hover:bg-brand-50 hover:text-brand-700 transition-all duration-150 btn-tactile"
          >
            <Bot className="w-4 h-4 shrink-0 text-brand-600 transition-transform duration-150 group-hover:scale-110" />
            <span>AI Assistant</span>
          </button>
        </nav>
      </div>

      <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl mt-6 text-xs text-slate-500">
        <div className="font-semibold text-slate-700 mb-1 flex items-center gap-1.5">
          <span className="w-2 h-2 rounded-full bg-emerald-500"></span>
          PharmaCare Engine v1.0
        </div>
        <p className="text-[11px] text-slate-600 leading-relaxed">
          FEFO allocation active. Multi-batch tracking enabled.
        </p>
      </div>
    </div>
  );

  return (
    <>
      {/* Mobile Drawer Backdrop */}
      {isOpen && (
        <div
          onClick={onClose}
          className="fixed inset-0 bg-slate-900/50 backdrop-blur-xs z-40 md:hidden transition-opacity"
        />
      )}

      {/* Mobile Drawer (Slide-in) */}
      <aside
        className={`fixed top-0 bottom-0 left-0 z-50 w-72 max-w-[85vw] bg-white shadow-2xl transform transition-transform duration-300 ease-in-out md:hidden no-print ${
          isOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        {sidebarContent}
      </aside>

      {/* Desktop / Laptop / TV Sidebar */}
      <aside className="hidden md:flex flex-col w-64 2xl:w-72 3xl:w-80 bg-white border-r border-slate-200 min-h-[calc(100vh-4rem)] shrink-0 no-print">
        {sidebarContent}
      </aside>
    </>
  );
};

export default Sidebar;
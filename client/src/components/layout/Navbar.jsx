import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useCart } from '../../context/CartContext';
import {
  Pill,
  ShoppingCart,
  LogOut,
  User,
  Sparkles,
  Menu,
  CalendarDays,
  Bot,
} from 'lucide-react';

const Navbar = ({ onToggleMobileMenu }) => {
  const { user, role, logout, quickLogin } = useAuth();
  const { totalItemCount } = useCart();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const handleDemoSwitch = async (targetRole) => {
    try {
      await quickLogin(targetRole);
      if (targetRole === 'admin') navigate('/admin/dashboard');
      else if (targetRole === 'staff') navigate('/staff/dashboard');
      else navigate('/shop');
    } catch (err) {
      console.error('Demo switch error:', err);
    }
  };

  return (
    <header className="bg-white/95 backdrop-blur-md border-b border-slate-200/80 sticky top-0 z-30 no-print shadow-xs transition-all">
      <div className="max-w-7xl 2xl:max-w-[1800px] 3xl:max-w-[2400px] mx-auto px-3 sm:px-6 lg:px-8 3xl:px-12">
        <div className="flex justify-between items-center h-16">
          {/* Left: Mobile Hamburger & Logo */}
          <div className="flex items-center space-x-2 sm:space-x-3">
            {/* Hamburger button for Phone & Tablet */}
            <button
              onClick={onToggleMobileMenu}
              className="p-2 -ml-1 text-slate-600 hover:text-brand-600 hover:bg-slate-100 rounded-xl md:hidden transition-colors btn-tactile"
              aria-label="Open mobile navigation menu"
            >
              <Menu className="w-5 h-5" />
            </button>

            {/* Brand Logo */}
            <Link to="/" className="flex items-center space-x-2 sm:space-x-2.5 group">
              <div className="w-9 h-9 sm:w-10 sm:h-10 rounded-xl bg-gradient-to-tr from-brand-600 to-emerald-400 flex items-center justify-center text-white shadow-sm shadow-brand-500/25 shrink-0 group-hover:scale-105 transition-transform duration-200">
                <Pill className="w-5 h-5 sm:w-6 sm:h-6 rotate-45" />
              </div>
              <div>
                <span className="text-lg sm:text-xl 3xl:text-2xl font-extrabold tracking-tight text-slate-900 flex items-center gap-1">
                  Pharma<span className="text-brand-600">Care</span>
                </span>
                <span className="hidden sm:block text-[10px] 3xl:text-xs text-slate-500 -mt-1 font-semibold tracking-wider uppercase">
                  Pharmacy Management System
                </span>
              </div>
            </Link>
          </div>

          {/* Center: Quick Demo Role Switcher (Laptop, Desktop, TV) */}
          <div className="hidden xl:flex items-center space-x-1 bg-slate-100/80 p-1 rounded-xl border border-slate-200/80 text-xs font-semibold backdrop-blur-xs shrink-0">
            <span className="px-2 py-1 text-slate-500 flex items-center gap-1 text-[11px] uppercase tracking-wider font-bold whitespace-nowrap">
              <Sparkles className="w-3.5 h-3.5 text-amber-500 shrink-0" />
              Demo:
            </span>
            <button
              onClick={() => handleDemoSwitch('admin')}
              className={`px-2.5 py-1.5 rounded-lg transition-all whitespace-nowrap btn-tactile ${
                role === 'admin'
                  ? 'bg-white text-purple-700 shadow-sm font-bold border border-purple-100'
                  : 'text-slate-600 hover:text-slate-900 hover:bg-white/50'
              }`}
            >
              Admin (Harsh)
            </button>
            <button
              onClick={() => handleDemoSwitch('staff')}
              className={`px-2.5 py-1.5 rounded-lg transition-all whitespace-nowrap btn-tactile ${
                role === 'staff'
                  ? 'bg-white text-blue-700 shadow-sm font-bold border border-blue-100'
                  : 'text-slate-600 hover:text-slate-900 hover:bg-white/50'
              }`}
            >
              Staff (Dheeraj)
            </button>
            <button
              onClick={() => handleDemoSwitch('customer')}
              className={`px-2.5 py-1.5 rounded-lg transition-all whitespace-nowrap btn-tactile ${
                role === 'customer'
                  ? 'bg-white text-emerald-700 shadow-sm font-bold border border-emerald-100'
                  : 'text-slate-600 hover:text-slate-900 hover:bg-white/50'
              }`}
            >
              Customer (Ashmit)
            </button>
          </div>

          {/* Right section: Calendar, AI Chat, Cart, User Role Badge, Logout */}
          <div className="flex items-center space-x-1.5 sm:space-x-2.5">
            {user && (
              <>
                <Link
                  to="/calendar"
                  className="p-2 text-slate-600 hover:text-brand-600 hover:bg-slate-100 rounded-xl transition-colors btn-tactile"
                  title="Pharmacy Calendar"
                >
                  <CalendarDays className="w-5 h-5" />
                </Link>
                <button
                  type="button"
                  onClick={() => window.dispatchEvent(new Event('pharmacare:open-chatbot'))}
                  className="p-2 text-slate-600 hover:text-brand-600 hover:bg-slate-100 rounded-xl transition-colors btn-tactile"
                  title="Open AI Assistant"
                >
                  <Bot className="w-5 h-5" />
                </button>
              </>
            )}

            {/* Cart Button */}
            <Link
              to="/cart"
              className="relative p-2 text-slate-600 hover:text-brand-600 hover:bg-slate-100 rounded-xl transition-colors btn-tactile"
              title="Shopping Cart"
            >
              <ShoppingCart className="w-5 h-5" />
              {totalItemCount > 0 && (
                <span className="absolute top-0.5 right-0.5 w-4 h-4 bg-brand-600 text-white text-[10px] font-extrabold rounded-full flex items-center justify-center animate-pulse shadow-xs">
                  {totalItemCount}
                </span>
              )}
            </Link>

            {user ? (
              <div className="flex items-center space-x-2 sm:space-x-3 border-l border-slate-200/80 pl-2 sm:pl-3">
                {/* User avatar circle */}
                <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-brand-100 to-emerald-200 text-brand-800 font-extrabold flex items-center justify-center text-xs shadow-xs uppercase border border-brand-200 shrink-0">
                  {user.name ? user.name.charAt(0) : 'U'}
                </div>

                <div className="text-right hidden sm:block">
                  <div className="text-xs font-bold text-slate-900 whitespace-nowrap">{user.name}</div>
                  <span
                    className={`inline-block px-2 py-0.5 text-[9px] font-extrabold uppercase rounded-full tracking-wider border ${
                      role === 'admin'
                        ? 'bg-purple-50 text-purple-700 border-purple-200'
                        : role === 'staff'
                        ? 'bg-blue-50 text-blue-700 border-blue-200'
                        : 'bg-emerald-50 text-emerald-700 border-emerald-200'
                    }`}
                  >
                    {role}
                  </span>
                </div>

                <button
                  onClick={handleLogout}
                  className="p-2 text-slate-500 hover:text-rose-600 hover:bg-rose-50 rounded-xl transition-colors btn-tactile"
                  title="Sign Out"
                >
                  <LogOut className="w-5 h-5" />
                </button>
              </div>
            ) : (
              <div className="flex items-center space-x-1.5 sm:space-x-2">
                <Link
                  to="/login"
                  className="px-2.5 sm:px-3 py-1.5 text-xs font-bold text-slate-700 hover:text-brand-600 transition-colors btn-tactile"
                >
                  Sign In
                </Link>
                <Link
                  to="/register"
                  className="px-3 sm:px-3.5 py-1.5 text-xs font-bold bg-brand-600 text-white rounded-xl hover:bg-brand-700 transition-colors shadow-sm btn-tactile"
                >
                  Register
                </Link>
              </div>
            )}
          </div>
        </div>
      </div>
    </header>
  );
};

export default Navbar;
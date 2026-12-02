import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { Pill, Lock, Mail, ArrowRight, Sparkles, ShieldCheck, UserCheck, User } from 'lucide-react';

const ROLE_OPTIONS = [
  {
    id: 'admin',
    label: 'Admin',
    persona: 'Harsh',
    subtitle: 'Harsh • Full Control',
    email: 'admin@pharmacare.in',
    altEmail: 'harsh@pharmacare.in',
    password: 'Admin@123',
    icon: ShieldCheck,
    activeClass: 'border-purple-500 bg-purple-50 text-purple-700 shadow-xs',
  },
  {
    id: 'staff',
    label: 'Staff (POS)',
    persona: 'Dheeraj',
    subtitle: 'Dheeraj • Billing & Stock',
    email: 'staff@pharmacare.in',
    altEmail: 'dheeraj@pharmacare.in',
    password: 'Staff@123',
    icon: UserCheck,
    activeClass: 'border-blue-500 bg-blue-50 text-blue-700 shadow-xs',
  },
  {
    id: 'customer',
    label: 'Customer',
    persona: 'Ashmit / Kirti',
    subtitle: 'Ashmit & Kirti • Shop',
    email: 'customer@pharmacare.in',
    altEmail: 'ashmit@pharmacare.in / kirti@pharmacare.in',
    password: 'Customer@123',
    icon: User,
    activeClass: 'border-emerald-500 bg-emerald-50 text-emerald-700 shadow-xs',
  },
];

const LoginPage = () => {
  const [selectedRole, setSelectedRole] = useState('admin');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const { login, quickLogin } = useAuth();
  const navigate = useNavigate();

  const currentRoleMeta = ROLE_OPTIONS.find((r) => r.id === selectedRole) || ROLE_OPTIONS[0];

  const handleRoleSelect = (roleOption) => {
    setSelectedRole(roleOption.id);
    setError('');
  };

  const handleFillDemo = () => {
    setEmail(currentRoleMeta.email);
    setPassword(currentRoleMeta.password);
    setError('');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setIsLoading(true);
    try {
      const user = await login(email, password);
      if (user.role === 'admin') navigate('/admin/dashboard');
      else if (user.role === 'staff') navigate('/staff/dashboard');
      else navigate('/shop');
    } catch (err) {
      setError(err.response?.data?.message || err.message || 'Invalid credentials');
    } finally {
      setIsLoading(false);
    }
  };

  const handleQuick = async (role) => {
    setSelectedRole(role);
    setError('');
    setIsLoading(true);
    try {
      const user = await quickLogin(role);
      if (user.role === 'admin') navigate('/admin/dashboard');
      else if (user.role === 'staff') navigate('/staff/dashboard');
      else navigate('/shop');
    } catch (err) {
      setError(err.response?.data?.message || err.message || 'Demo login failed');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-brand-50/20 to-slate-100 flex flex-col justify-center py-12 sm:px-6 lg:px-8">
      <div className="sm:mx-auto sm:w-full sm:max-w-md">
        <div className="flex justify-center">
          <div className="w-14 h-14 rounded-2xl bg-gradient-to-tr from-brand-600 to-emerald-400 flex items-center justify-center text-white shadow-lg shadow-brand-500/30">
            <Pill className="w-8 h-8 rotate-45" />
          </div>
        </div>
          <h2 className="mt-4 text-center text-3xl font-extrabold text-slate-900 tracking-tight">
            Pharma<span className="text-brand-600">Care</span> India
          </h2>
          <p className="mt-1 text-center text-sm text-slate-500 font-medium">
            Chemist & Druggist Management System (₹ INR)
          </p>
      </div>

      <div className="mt-8 sm:mx-auto sm:w-full sm:max-w-md px-4 sm:px-0">
        <div className="bg-white py-8 px-6 shadow-xl shadow-slate-200/50 rounded-2xl border border-slate-200/80 sm:px-10">
          {/* Quick Demo Login Box */}
          <div className="mb-6 p-4 bg-slate-50 border border-slate-200 rounded-xl">
            <div className="flex items-center gap-1.5 text-xs font-bold text-slate-700 uppercase tracking-wider mb-2.5">
              <Sparkles className="w-3.5 h-3.5 text-amber-500" />
              1-Click Assessment Demo Logins
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
              <button
                type="button"
                onClick={() => handleQuick('admin')}
                className="py-2.5 px-2.5 bg-purple-50 hover:bg-purple-100 text-purple-700 border border-purple-200 rounded-xl text-xs font-bold transition-all btn-tactile text-center shadow-xs"
              >
                Admin (Harsh)
              </button>
              <button
                type="button"
                onClick={() => handleQuick('staff')}
                className="py-2.5 px-2.5 bg-blue-50 hover:bg-blue-100 text-blue-700 border border-blue-200 rounded-xl text-xs font-bold transition-all btn-tactile text-center shadow-xs"
              >
                Staff (Dheeraj)
              </button>
              <button
                type="button"
                onClick={() => handleQuick('customer')}
                className="py-2.5 px-2.5 bg-emerald-50 hover:bg-emerald-100 text-emerald-700 border border-emerald-200 rounded-xl text-xs font-bold transition-all btn-tactile text-center shadow-xs"
              >
                Customer (Ashmit)
              </button>
            </div>
          </div>

          <div className="relative mb-6">
            <div className="absolute inset-0 flex items-center">
              <div className="w-full border-t border-slate-200" />
            </div>
            <div className="relative flex justify-center text-xs uppercase">
              <span className="bg-white px-3 text-slate-400 font-semibold">Or sign in manually</span>
            </div>
          </div>

          {error && (
            <div className="mb-4 p-3 bg-rose-50 border border-rose-200 text-rose-700 rounded-xl text-xs font-medium">
              {error}
            </div>
          )}

          <form className="space-y-4" onSubmit={handleSubmit}>
            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider">
                  Login As
                </label>
                <button
                  type="button"
                  onClick={handleFillDemo}
                  className="text-[11px] font-semibold text-brand-600 hover:text-brand-700 hover:underline"
                >
                  Fill {currentRoleMeta.label} Demo Credentials
                </button>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                {ROLE_OPTIONS.map((roleOpt) => {
                  const Icon = roleOpt.icon;
                  const isSelected = selectedRole === roleOpt.id;
                  return (
                    <button
                      key={roleOpt.id}
                      type="button"
                      onClick={() => handleRoleSelect(roleOpt)}
                      className={`p-2.5 rounded-xl border text-left transition-all ${
                        isSelected
                          ? roleOpt.activeClass
                          : 'border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100'
                      }`}
                    >
                      <div className="flex items-center gap-1.5 text-xs font-bold">
                        <Icon className="w-3.5 h-3.5 shrink-0" />
                        <span>{roleOpt.label}</span>
                      </div>
                      <div className="text-[10px] opacity-80 mt-0.5 leading-snug break-words">{roleOpt.subtitle}</div>
                    </button>
                  );
                })}
              </div>
              <p className="mt-1.5 text-[11px] text-slate-500">
                Demo {currentRoleMeta.label} ({currentRoleMeta.persona}):{' '}
                <span className="font-mono text-slate-700">{currentRoleMeta.email}</span> (or{' '}
                <span className="font-mono text-slate-700">{currentRoleMeta.altEmail}</span>) /{' '}
                <span className="font-mono text-slate-700">{currentRoleMeta.password}</span>
              </p>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
                Email Address
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-400">
                  <Mail className="w-4 h-4" />
                </div>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder={currentRoleMeta.email}
                  className="block w-full pl-9 pr-3 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 focus:bg-white transition-all text-slate-900 placeholder-slate-400"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
                Password
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-400">
                  <Lock className="w-4 h-4" />
                </div>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="block w-full pl-9 pr-3 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 focus:bg-white transition-all text-slate-900 placeholder-slate-400"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={isLoading}
              className="w-full flex justify-center items-center py-3 px-4 border border-transparent rounded-xl shadow-md text-sm font-bold text-white bg-brand-600 hover:bg-brand-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-brand-500 transition-all disabled:opacity-50 btn-tactile"
            >
              {isLoading ? (
                'Signing in...'
              ) : (
                <span className="flex items-center gap-1.5">
                  Sign In <ArrowRight className="w-4 h-4" />
                </span>
              )}
            </button>
          </form>

          <div className="mt-6 text-center text-xs text-slate-500">
            Don't have an account?{' '}
            <Link to="/register" className="font-semibold text-brand-600 hover:text-brand-700">
              Register Account (Customer / Staff)
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};

export default LoginPage;

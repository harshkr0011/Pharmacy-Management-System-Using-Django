import React from 'react';

const StatCard = ({ title, value, subtitle, icon: Icon, color = 'brand', trend }) => {
  const colorMap = {
    brand: 'bg-gradient-to-tr from-brand-50 to-emerald-100 text-brand-700 border-brand-200/80',
    emerald: 'bg-gradient-to-tr from-emerald-50 to-teal-100 text-emerald-700 border-emerald-200/80',
    blue: 'bg-gradient-to-tr from-blue-50 to-sky-100 text-blue-700 border-blue-200/80',
    amber: 'bg-gradient-to-tr from-amber-50 to-yellow-100 text-amber-700 border-amber-200/80',
    rose: 'bg-gradient-to-tr from-rose-50 to-pink-100 text-rose-700 border-rose-200/80',
    purple: 'bg-gradient-to-tr from-purple-50 to-indigo-100 text-purple-700 border-purple-200/80',
    slate: 'bg-gradient-to-tr from-slate-50 to-slate-100 text-slate-700 border-slate-200/80',
  };

  return (
    <div className="bg-white p-4 sm:p-5 3xl:p-6 rounded-2xl border border-slate-200/80 shadow-sm hover:shadow-card-hover hover:-translate-y-0.5 transition-all duration-200 flex flex-col justify-between">
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0 flex-1">
          <p className="text-[11px] sm:text-xs font-bold tracking-wider text-slate-500 uppercase mb-1 truncate">{title}</p>
          <h3 className="text-xl sm:text-2xl 3xl:text-3xl font-extrabold text-slate-900 tracking-tight truncate">{value}</h3>
          {subtitle && <p className="text-[11px] sm:text-xs text-slate-500 mt-1 line-clamp-1">{subtitle}</p>}
        </div>
        {Icon && (
          <div className={`p-2.5 sm:p-3 rounded-xl border shrink-0 shadow-xs ${colorMap[color] || colorMap.brand}`}>
            <Icon className="w-5 h-5 sm:w-6 sm:h-6" />
          </div>
        )}
      </div>
      {trend && (
        <div className="mt-3 pt-3 border-t border-slate-100 flex items-center text-[11px] sm:text-xs">
          <span className="font-bold text-emerald-600 mr-1.5">{trend}</span>
          <span className="text-slate-500">vs last period</span>
        </div>
      )}
    </div>
  );
};

export default StatCard;

import React, { useState, useEffect, useRef } from 'react';
import api from '../../services/api';
import { useCart } from '../../context/CartContext';
import { Search, ShoppingCart, CheckCircle2, Sparkles } from 'lucide-react';

const CustomerShop = () => {
  const [medicines, setMedicines] = useState([]);
  const [categories, setCategories] = useState([]);
  const [search, setSearch] = useState('');
  const [selectedCat, setSelectedCat] = useState('');
  const [isLoading, setIsLoading] = useState(true);
  const [addedNotice, setAddedNotice] = useState('');
  const noticeTimerRef = useRef(null);
  const { addToCart } = useCart();

  useEffect(() => {
    let ignore = false;
    const timer = setTimeout(async () => {
      try {
        setIsLoading(true);
        const [medRes, catRes] = await Promise.all([
          api.get(`/medicines?search=${encodeURIComponent(search)}&category=${selectedCat}&limit=100`),
          api.get('/categories'),
        ]);
        if (!ignore) {
          if (medRes.data?.success) setMedicines(medRes.data.medicines);
          if (catRes.data?.success) setCategories(catRes.data.categories);
        }
      } catch (err) {
        if (!ignore) console.error(err);
      } finally {
        if (!ignore) setIsLoading(false);
      }
    }, 150);

    return () => {
      ignore = true;
      clearTimeout(timer);
    };
  }, [search, selectedCat]);

  useEffect(() => {
    return () => {
      if (noticeTimerRef.current) clearTimeout(noticeTimerRef.current);
    };
  }, []);

  const handleAdd = (med) => {
    addToCart(med, 1);
    setAddedNotice(`Added '${med.name}' to cart!`);
    if (noticeTimerRef.current) clearTimeout(noticeTimerRef.current);
    noticeTimerRef.current = setTimeout(() => setAddedNotice(''), 2500);
  };

  return (
    <div className="space-y-6">
      {/* Hero Banner */}
      <div className="bg-gradient-to-r from-brand-600 via-emerald-600 to-teal-700 rounded-2xl sm:rounded-3xl p-5 sm:p-8 3xl:p-12 text-white shadow-xl flex flex-col md:flex-row justify-between items-start md:items-center gap-4 sm:gap-6">
        <div>
          <span className="inline-flex items-center gap-1.5 px-3 py-1 bg-white/20 backdrop-blur-md rounded-full text-xs font-semibold mb-2 sm:mb-3">
            <Sparkles className="w-3.5 h-3.5" /> Certified Quality Medicine
          </span>
          <h1 className="text-xl sm:text-2xl md:text-3xl 3xl:text-4xl font-extrabold tracking-tight">
            Prescription & OTC Health Products
          </h1>
          <p className="text-xs sm:text-sm text-brand-100 mt-1 max-w-xl">
            Order genuine pharmaceuticals directly from our certified pharmacy with automated batch verification.
          </p>
        </div>
      </div>

      {addedNotice && (
        <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-xl text-xs font-bold flex items-center justify-between">
          <span>{addedNotice}</span>
          <button onClick={() => setAddedNotice('')}>&times;</button>
        </div>
      )}

      {/* Category Pills & Search */}
      <div className="space-y-3">
        <div className="relative">
          <Search className="w-4 h-4 absolute left-3 top-3.5 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search medications by brand name, generic formulation, or use..."
            className="w-full pl-9 pr-3 py-2.5 sm:py-3 bg-white border border-slate-200 rounded-2xl text-xs sm:text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 shadow-sm text-slate-900"
          />
        </div>

        <div className="flex items-center space-x-2 overflow-x-auto pb-2 text-xs scrollbar-none -mx-1 px-1">
          <button
            onClick={() => setSelectedCat('')}
            className={`px-3.5 py-1.5 rounded-xl font-semibold transition-all shrink-0 ${
              selectedCat === ''
                ? 'bg-brand-600 text-white shadow-sm'
                : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'
            }`}
          >
            All Products
          </button>
          {categories.map((c) => (
            <button
              key={c._id}
              onClick={() => setSelectedCat(c._id)}
              className={`px-3.5 py-1.5 rounded-xl font-semibold transition-all shrink-0 ${
                selectedCat === c._id
                  ? 'bg-brand-600 text-white shadow-sm'
                  : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'
              }`}
            >
              {c.name}
            </button>
          ))}
        </div>
      </div>

      {/* Products Grid (Phone: 1 col, Tab: 2 col, Laptop: 3 col, Desktop: 3-4 col, TV/4K: 4-5 col) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-4 3xl:grid-cols-5 gap-4 sm:gap-5 3xl:gap-6">
        {medicines.map((med) => (
          <div
            key={med._id}
            className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm hover:shadow-card-hover hover:-translate-y-1 transition-all duration-200 flex flex-col justify-between"
          >
            <div>
              <div className="flex justify-between items-start mb-2 gap-2">
                <span className="text-[10px] font-bold uppercase tracking-wider text-brand-700 bg-brand-50 px-2.5 py-0.5 rounded-full border border-brand-100 break-words">
                  {med.category?.name || med.categoryName || 'General Health'}
                </span>
                <span className="text-base font-extrabold text-slate-900 shrink-0">₹{med.price?.toFixed(2)}</span>
              </div>
              <h3 className="text-base font-bold text-slate-900 mb-1">{med.name}</h3>
              <p className="text-xs text-slate-400 font-medium mb-2">{med.genericName}</p>
              <p className="text-xs text-slate-500 line-clamp-2 leading-relaxed">
                {med.description || med.MedicalUse || 'Standard pharmaceutical therapy'}
              </p>
            </div>

            <div className="mt-5 pt-4 border-t border-slate-100 flex items-center justify-between">
              <div>
                {med.eligibleStock > 0 ? (
                  <span className="text-xs font-semibold text-emerald-600 flex items-center gap-1">
                    <CheckCircle2 className="w-3.5 h-3.5" /> In Stock
                  </span>
                ) : (
                  <span className="text-xs font-semibold text-rose-500">Temporarily Out of Stock</span>
                )}
              </div>
              <button
                onClick={() => handleAdd(med)}
                disabled={med.eligibleStock <= 0}
                className="flex items-center space-x-1.5 px-3.5 py-2 bg-brand-600 hover:bg-brand-700 disabled:opacity-40 disabled:cursor-not-allowed text-white rounded-xl text-xs font-bold transition-all shadow-sm btn-tactile"
              >
                <ShoppingCart className="w-3.5 h-3.5" />
                <span>Add to Cart</span>
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default CustomerShop;

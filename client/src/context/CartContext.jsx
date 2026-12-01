import React, { createContext, useContext, useState, useEffect } from 'react';

const CartContext = createContext(null);

const isValidMedicineId = (id) => /^\d+$/.test(String(id ?? '').trim());

const loadInitialCart = () => {
  try {
    const saved = localStorage.getItem('pharmacare_cart');
    if (!saved) return [];
    const parsed = JSON.parse(saved);
    if (!Array.isArray(parsed)) return [];
    // Drop stale non-numeric IDs (e.g., legacy MongoDB ObjectIds in localStorage)
    return parsed.filter((item) => item && isValidMedicineId(item.medicineId));
  } catch {
    return [];
  }
};

export const CartProvider = ({ children }) => {
  const [cartItems, setCartItems] = useState(loadInitialCart);

  useEffect(() => {
    localStorage.setItem('pharmacare_cart', JSON.stringify(cartItems));
  }, [cartItems]);

  const addToCart = (medicine, quantity = 1) => {
    const rawId = medicine?._id ?? medicine?.id;
    if (!isValidMedicineId(rawId)) return;
    const medicineId = String(rawId).trim();

    setCartItems((prev) => {
      const existing = prev.find((item) => String(item.medicineId) === medicineId);
      const maxStock = typeof medicine.eligibleStock === 'number' ? medicine.eligibleStock : Infinity;
      if (maxStock <= 0) return prev;
      if (existing) {
        const cappedQty = Math.min(maxStock, existing.quantity + quantity);
        return prev.map((item) =>
          String(item.medicineId) === medicineId
            ? { ...item, quantity: cappedQty, eligibleStock: medicine.eligibleStock ?? item.eligibleStock }
            : item
        );
      }
      return [
        ...prev,
        {
          medicineId,
          medicine,
          name: medicine.name,
          price: medicine.price,
          taxRate: medicine.taxRate ?? 5,
          eligibleStock: medicine.eligibleStock,
          quantity: Math.min(maxStock, quantity),
          sku: medicine.sku,
        },
      ];
    });
  };

  const updateQuantity = (medicineId, newQuantity) => {
    if (newQuantity <= 0) {
      removeFromCart(medicineId);
      return;
    }
    setCartItems((prev) =>
      prev.map((item) => {
        if (String(item.medicineId) !== String(medicineId)) return item;
        const maxStock =
          typeof item.eligibleStock === 'number'
            ? item.eligibleStock
            : typeof item.medicine?.eligibleStock === 'number'
            ? item.medicine.eligibleStock
            : Infinity;
        return { ...item, quantity: Math.min(maxStock, newQuantity) };
      })
    );
  };

  const removeFromCart = (medicineId) => {
    setCartItems((prev) => prev.filter((item) => String(item.medicineId) !== String(medicineId)));
  };

  const clearCart = () => {
    setCartItems([]);
    localStorage.removeItem('pharmacare_cart');
  };

  // Calculations
  const subtotal = cartItems.reduce((acc, item) => acc + item.price * item.quantity, 0);
  const taxAmount = cartItems.reduce(
    (acc, item) => acc + (item.price * item.quantity * (item.taxRate || 0)) / 100,
    0
  );
  const totalAmount = subtotal + taxAmount;
  const totalItemCount = cartItems.reduce((acc, item) => acc + item.quantity, 0);

  return (
    <CartContext.Provider
      value={{
        cartItems,
        addToCart,
        updateQuantity,
        removeFromCart,
        clearCart,
        subtotal: Math.round(subtotal * 100) / 100,
        taxAmount: Math.round(taxAmount * 100) / 100,
        totalAmount: Math.round(totalAmount * 100) / 100,
        totalItemCount,
      }}
    >
      {children}
    </CartContext.Provider>
  );
};

export const useCart = () => {
  const context = useContext(CartContext);
  if (!context) {
    throw new Error('useCart must be used within a CartProvider');
  }
  return context;
};

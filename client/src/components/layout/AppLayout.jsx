import React, { useState } from 'react';
import { Outlet } from 'react-router-dom';
import Navbar from './Navbar';
import Sidebar from './Sidebar';
import AiChatbot from '../common/AiChatbot';

const AppLayout = () => {
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);

  return (
    <div className="min-h-screen flex flex-col bg-slate-50 text-slate-800">
      <Navbar onToggleMobileMenu={() => setIsMobileMenuOpen((prev) => !prev)} />
      <div className="flex flex-1 relative">
        <Sidebar isOpen={isMobileMenuOpen} onClose={() => setIsMobileMenuOpen(false)} />
        <main className="flex-1 w-full max-w-7xl 2xl:max-w-[1800px] 3xl:max-w-[2400px] mx-auto p-3 sm:p-4 md:p-6 lg:p-8 3xl:p-12 overflow-x-hidden transition-all">
          <Outlet />
        </main>
      </div>
      <AiChatbot />
    </div>
  );
};

export default AppLayout;

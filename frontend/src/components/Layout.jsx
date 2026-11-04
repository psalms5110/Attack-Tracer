import React from 'react';
import Sidebar from './Sidebar';
import Header from './Header';

export default function Layout({ children }) {
  return (
    <div className="relative flex h-screen overflow-hidden bg-[#02040c] text-left text-slate-100">
  {/* 배경 글로우 (유리 효과가 비치는 층) */}
  <div className="pointer-events-none absolute inset-0 z-0">
    <div className="absolute -top-[10%] left-[10%] h-[500px] w-[500px] rounded-full bg-blue-700/15 blur-[140px]" />
    <div className="absolute top-[30%] -right-[5%] h-[450px] w-[450px] rounded-full bg-indigo-700/10 blur-[140px]" />
    <div className="absolute -bottom-[10%] left-[30%] h-[500px] w-[500px] rounded-full bg-cyan-600/8 blur-[160px]" />
  </div>

      {/* 좌측 사이드바 */}
        <div className="relative z-10 flex p-4 pr-0">
        <Sidebar />
      </div>

      {/* 우측 영역 (헤더 + 본문) */}
      <div className="relative z-10 flex min-w-0 flex-1 flex-col">
        <Header />
        <main className="flex-1 overflow-y-auto p-8">
          {children}
        </main>
      </div>
    </div>
  );
}
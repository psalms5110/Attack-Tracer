import React from 'react';
import Sidebar from './Sidebar';
import Header from './Header';

export default function Layout({ children }) {
  return (
    <div className="relative flex h-screen overflow-hidden bg-[#02040d] text-left text-slate-100">
      {/* 좌측 아이콘 레일: 마우스를 올리면 본문 위로 펼쳐짐 */}
      <Sidebar />

      {/* 헤더 + 본문 */}
      <div className="relative z-10 flex min-w-0 flex-1 flex-col">
        {/* 접힌 레일 너비(left-4 + w-[4.5rem] = 5.5rem)만큼 왼쪽을 비운다.
            배경 그라데이션은 레일 뒤까지 화면 전체 너비로 깔린다. */}
        <div className="pl-[5.5rem]">
          <Header />
        </div>
        <main className="flex-1 overflow-y-auto">
          {/* 본문과 함께 스크롤되는 배경: 맨 위는 짙은 검푸른색, 내려갈수록 남색 → 청록.
              내용 전체 높이에 걸쳐 그라데이션이 펼쳐진다 (짧은 페이지는 화면 높이 기준). */}
          <div className="min-h-full bg-[linear-gradient(to_bottom,#02040d_0%,#0a1840_50%,#0b3a48_100%)] py-8 pl-[7.5rem] pr-8">
            {children}
          </div>
        </main>
      </div>
    </div>
  );
}
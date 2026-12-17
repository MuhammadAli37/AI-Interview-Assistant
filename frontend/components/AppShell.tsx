"use client";
import Link from "next/link";
import { LayoutDashboard, UserRound, LogOut, MessagesSquare, BarChart3 } from "lucide-react";
import { useEffect, useState } from "react";
import Logo from "./Logo";
import ThemeToggle from "./ThemeToggle";
import { auth, User } from "@/lib/api";

export default function AppShell({children}:{children:React.ReactNode}) {
  const [user,setUser]=useState<User|null>(null);
  useEffect(()=>{const token=localStorage.getItem("access_token");if(!token){location.href="/login";return;}auth.me(token).then(setUser).catch(()=>{location.href="/login"})},[]);
  if(!user)return <div className="grid min-h-screen place-items-center text-slate-400">Loading your workspace…</div>;
  return <div className="min-h-screen md:flex"><aside className="hidden w-64 border-r border-slate-200 bg-white p-5 md:block"><Logo/><nav className="mt-12 space-y-2"><Link href="/dashboard" className="flex items-center gap-3 rounded-xl bg-indigo-50 px-4 py-3 text-sm font-semibold text-brand"><LayoutDashboard size={18}/>Resumes</Link><Link href="/interviews" className="flex items-center gap-3 rounded-xl px-4 py-3 text-sm font-semibold text-slate-500 hover:bg-slate-50"><MessagesSquare size={18}/>Interviews</Link><Link href="/analytics" className="flex items-center gap-3 rounded-xl px-4 py-3 text-sm font-semibold text-slate-500 hover:bg-slate-50"><BarChart3 size={18}/>Analytics</Link><Link href="/profile" className="flex items-center gap-3 rounded-xl px-4 py-3 text-sm font-semibold text-slate-500 hover:bg-slate-50"><UserRound size={18}/>Profile</Link></nav></aside><section className="flex-1"><header className="flex items-center justify-between border-b border-slate-200 bg-white px-6 py-4"><div className="md:hidden"><Logo/></div><div className="ml-auto flex items-center gap-3"><ThemeToggle/><button onClick={async()=>{const token=localStorage.getItem("refresh_token");if(token)await auth.logout(token).catch(()=>{});localStorage.clear();location.href="/"}} className="rounded-xl p-2 text-slate-500" aria-label="Log out"><LogOut size={18}/></button></div></header><main className="mx-auto max-w-6xl p-6 md:p-10">{children}</main></section></div>;
}

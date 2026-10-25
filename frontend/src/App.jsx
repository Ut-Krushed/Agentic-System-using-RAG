import { useEffect, useState } from "react";
import AdminPanel from "./components/AdminPanel";
import ChatPanel from "./components/ChatPanel";
import DocumentPanel from "./components/DocumentPanel";
import LoginPanel from "./components/LoginPanel";
import { clearIdentity, getIdentity, login, me } from "./services/api";
const tabs = [{ id: "chat", label: "Chat" }, { id: "documents", label: "Documents" }, { id: "admin", label: "Admin" }];
export default function App() { const [identity, setCurrentIdentity] = useState(null); useEffect(() => { if (getIdentity()) me().then(setCurrentIdentity).catch(clearIdentity); }, []); const [tab, setTab] = useState("chat"); if (!identity) return <main className="min-h-screen bg-canvas p-6"><div className="mx-auto mb-8 max-w-md"><h1 className="text-2xl font-bold">Enterprise Knowledge</h1></div><LoginPanel onLogin={async (email, password) => setCurrentIdentity(await login(email, password))} /></main>; return <div className="min-h-screen bg-canvas"><header className="border-b border-slate-200 bg-white"><div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4"><div><h1 className="font-bold">Enterprise Knowledge</h1><p className="text-xs text-slate-500">{identity.tenant_id} · {identity.user_id}</p></div><button onClick={() => { clearIdentity(); setCurrentIdentity(null); }} className="text-sm font-medium text-slate-600">Sign out</button></div></header><div className="mx-auto flex max-w-7xl gap-6 px-6 pt-6"><nav className="hidden w-44 shrink-0 space-y-1 md:block">{tabs.map((item) => <button key={item.id} onClick={() => setTab(item.id)} className={`w-full rounded-lg px-3 py-2 text-left text-sm font-medium ${tab === item.id ? "bg-indigo-50 text-brand" : "text-slate-600 hover:bg-slate-100"}`}>{item.label}</button>)}</nav><main className="min-w-0 flex-1 pb-8">{tab === "chat" && <ChatPanel />}{tab === "documents" && <DocumentPanel />}{tab === "admin" && <AdminPanel />}</main></div></div>; }



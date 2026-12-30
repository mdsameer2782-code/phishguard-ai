"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  ShieldCheck,
  LayoutDashboard,
  History,
  ShieldAlert,
  ClipboardList,
  BrainCircuit,
} from "lucide-react";

const navigation = [
  { name: "Dashboard", href: "/", icon: LayoutDashboard },
  { name: "Prediction History", href: "/history", icon: History },
  { name: "Domain Policies", href: "/policies", icon: ShieldAlert },
  { name: "Staff Reports", href: "/reports", icon: ClipboardList },
  { name: "Model Metrics", href: "/models", icon: BrainCircuit },
];

export default function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="sidebar">
      <div className="brand">
        <ShieldCheck size={34} />
        <div>
          <strong>PhishGuard AI</strong>
          <small>Security Console</small>
        </div>
      </div>

      <div className="nav-label">WORKSPACE</div>

      <nav>
        {navigation.map(({ name, href, icon: Icon }) => (
          <Link
            key={href}
            href={href}
            className={`nav-link ${
              pathname === href ? "active" : ""
            }`}
          >
            <Icon size={19} />
            {name}
          </Link>
        ))}
      </nav>

      <div className="sidebar-footer">
        Local development console
        <br />
        Version 0.5.0
      </div>
    </aside>
  );
}

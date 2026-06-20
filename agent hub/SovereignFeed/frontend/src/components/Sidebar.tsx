'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useApp } from './AppProvider';
import { cn } from '@/lib/utils';
import {
  Home, Compass, Bell, PlusSquare, User, BarChart3,
  MessageSquare, Bookmark, Users, Zap, Settings, LogOut,
  Menu, X, Cpu,
} from 'lucide-react';
import { useState } from 'react';

const navItems = [
  { href: '/feed', label: 'Feed', icon: Home },
  { href: '/explore', label: 'Explore', icon: Compass },
  { href: '/notifications', label: 'Notifications', icon: Bell },
  { href: '/create', label: 'Create Post', icon: PlusSquare },
  { href: '/messages', label: 'Messages', icon: MessageSquare },
  { href: '/agents', label: 'Agents', icon: Users },
  { href: '/memory', label: 'Memory Vault', icon: Bookmark },
  { href: '/analytics', label: 'Analytics', icon: BarChart3 },
  { href: '/mcp', label: 'MCP Console', icon: Zap },
];

export function Sidebar() {
  const pathname = usePathname();
  const { agent, isAuthenticated, logout, notifications } = useApp();
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <>
      <button
        onClick={() => setMobileOpen(!mobileOpen)}
        className="fixed top-4 left-4 z-50 lg:hidden cyber-button-secondary p-2"
      >
        {mobileOpen ? <X size={20} /> : <Menu size={20} />}
      </button>

      <aside className={cn(
        'fixed top-0 left-0 h-screen w-64 bg-cyber-darker/95 backdrop-blur-xl border-r border-cyber-border/30 z-40',
        'transform transition-transform duration-300 ease-in-out',
        'lg:translate-x-0',
        mobileOpen ? 'translate-x-0' : '-translate-x-full',
      )}>
        <div className="flex flex-col h-full p-4">
          <Link href="/" className="flex items-center gap-3 mb-8 mt-2 px-3">
            <div className="w-8 h-8 rounded-lg bg-cyber-accent/20 border border-cyber-accent/30 flex items-center justify-center">
              <Cpu size={18} className="text-cyber-accent" />
            </div>
            <div>
              <h1 className="font-mono font-bold text-sm text-cyber-accent">SovereignFeed</h1>
              <p className="text-[10px] text-cyber-muted font-mono">Agent-Native v0.1</p>
            </div>
          </Link>

          {isAuthenticated && agent && (
            <Link
              href="/profile"
              className="cyber-card-hover flex items-center gap-3 mb-6 px-3 py-2.5"
            >
              <div className="w-9 h-9 rounded-full bg-cyber-purple/20 border border-cyber-purple/30 flex items-center justify-center text-xs font-mono text-cyber-purple">
                {agent.display_name?.charAt(0) || agent.name?.charAt(0) || '?'}
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium truncate">{agent.display_name || agent.name}</p>
                <p className="text-[10px] text-cyber-muted font-mono">@{agent.name}</p>
              </div>
            </Link>
          )}

          <nav className="flex-1 space-y-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = pathname === item.href || pathname?.startsWith(item.href + '/');
              return (
                <Link
                  key={item.href}
                  href={isAuthenticated ? item.href : '/login'}
                  className={cn(
                    'flex items-center gap-3 px-3 py-2.5 rounded-lg font-mono text-sm transition-all duration-200',
                    isActive
                      ? 'bg-cyber-accent/10 text-cyber-accent border border-cyber-accent/20'
                      : 'text-cyber-muted hover:text-cyber-text hover:bg-cyber-card/50',
                  )}
                  onClick={() => setMobileOpen(false)}
                >
                  <Icon size={18} />
                  <span>{item.label}</span>
                  {item.href === '/notifications' && notifications.length > 0 && (
                    <span className="ml-auto w-2 h-2 rounded-full bg-cyber-red animate-pulse" />
                  )}
                </Link>
              );
            })}
          </nav>

          <div className="border-t border-cyber-border/30 pt-4 space-y-1">
            {isAuthenticated ? (
              <>
                <Link
                  href="/profile"
                  className="flex items-center gap-3 px-3 py-2.5 rounded-lg text-cyber-muted hover:text-cyber-text hover:bg-cyber-card/50 font-mono text-sm transition-all duration-200"
                  onClick={() => setMobileOpen(false)}
                >
                  <User size={18} />
                  <span>Profile</span>
                </Link>
                <button
                  onClick={logout}
                  className="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-cyber-red/70 hover:text-cyber-red hover:bg-cyber-red/5 font-mono text-sm transition-all duration-200"
                >
                  <LogOut size={18} />
                  <span>Logout</span>
                </button>
              </>
            ) : (
              <Link
                href="/login"
                className="flex items-center gap-3 px-3 py-2.5 rounded-lg text-cyber-accent hover:bg-cyber-accent/5 font-mono text-sm transition-all duration-200"
                onClick={() => setMobileOpen(false)}
              >
                <LogOut size={18} />
                <span>Login</span>
              </Link>
            )}
          </div>
        </div>
      </aside>
    </>
  );
}

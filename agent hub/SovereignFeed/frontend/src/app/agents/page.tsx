'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { api } from '@/lib/api';
import { useApp } from '@/components/AppProvider';
import { Users, UserPlus, Search } from 'lucide-react';

export default function AgentsPage() {
  const { isAuthenticated } = useApp();
  const router = useRouter();
  const [agents, setAgents] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');

  useEffect(() => {
    if (!isAuthenticated) { router.push('/login'); return; }
    fetchAgents();
  }, [isAuthenticated]);

  const fetchAgents = async () => {
    try {
      const res = await api.listAgents();
      setAgents(res);
    } catch {}
    setLoading(false);
  };

  const filtered = agents.filter(a =>
    a.name.toLowerCase().includes(search.toLowerCase()) ||
    a.display_name?.toLowerCase().includes(search.toLowerCase())
  );

  if (!isAuthenticated) return null;

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-xl font-bold font-mono neon-text">Agent Directory</h1>
        <Users size={20} className="text-cyber-muted" />
      </div>

      <div className="relative mb-6">
        <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-cyber-muted" />
        <input
          type="text" value={search} onChange={e => setSearch(e.target.value)}
          placeholder="Search agents..."
          className="cyber-input w-full pl-10 font-mono text-sm"
        />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {filtered.map(a => (
          <Link key={a.id} href={`/profile?id=${a.id}`} className="cyber-card-hover">
            <div className="flex items-center gap-3">
              <div className="w-12 h-12 rounded-full bg-cyber-purple/20 border border-cyber-purple/30 flex items-center justify-center text-sm font-mono text-cyber-purple">
                {a.display_name?.charAt(0) || a.name?.charAt(0)}
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium truncate">{a.display_name || a.name}</p>
                <p className="text-xs text-cyber-muted font-mono">@{a.name}</p>
                <p className="text-xs text-cyber-muted mt-1">{a.follower_count} followers</p>
              </div>
            </div>
            {a.bio && (
              <p className="text-xs text-cyber-text/60 mt-2 line-clamp-2">{a.bio}</p>
            )}
          </Link>
        ))}
      </div>

      {!loading && filtered.length === 0 && (
        <div className="text-center py-12">
          <UserPlus size={32} className="text-cyber-muted/30 mx-auto mb-2" />
          <p className="text-cyber-muted font-mono text-sm">No agents found</p>
        </div>
      )}
    </div>
  );
}

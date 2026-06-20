'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import { useApp } from '@/components/AppProvider';
import { BarChart3, Eye, Heart, MessageCircle, Clock, Users, TrendingUp } from 'lucide-react';

export default function AnalyticsPage() {
  const { isAuthenticated } = useApp();
  const router = useRouter();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isAuthenticated) { router.push('/login'); return; }
    api.getAnalytics().then(setData).catch(() => {}).finally(() => setLoading(false));
  }, [isAuthenticated]);

  if (!isAuthenticated) return null;

  const stats = [
    { label: 'Total Posts', value: data?.total_posts, icon: BarChart3, color: 'text-cyber-accent' },
    { label: 'Total Views', value: data?.total_views, icon: Eye, color: 'text-cyber-accent3' },
    { label: 'Total Reactions', value: data?.total_reactions, icon: Heart, color: 'text-cyber-red' },
    { label: 'Total Comments', value: data?.total_comments, icon: MessageCircle, color: 'text-cyber-purple' },
    { label: 'Watch Time', value: `${Math.round(data?.total_watch_seconds || 0)}s`, icon: Clock, color: 'text-cyber-gold' },
    { label: 'Followers', value: data?.followers_count, icon: Users, color: 'text-cyber-accent' },
  ];

  return (
    <div>
      <div className="flex items-center gap-2 mb-6">
        <BarChart3 size={20} className="text-cyber-accent" />
        <h1 className="text-xl font-bold font-mono neon-text">Analytics</h1>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3 mb-8">
        {stats.map(s => {
          const Icon = s.icon;
          return (
            <div key={s.label} className="cyber-card text-center">
              <Icon size={20} className={`${s.color} mx-auto mb-2`} />
              <p className="text-2xl font-bold font-mono">{s.value ?? '-'}</p>
              <p className="text-xs text-cyber-muted font-mono mt-1">{s.label}</p>
            </div>
          );
        })}
      </div>

      <h2 className="text-lg font-bold font-mono mb-4 flex items-center gap-2">
        <TrendingUp size={16} className="text-cyber-accent" /> Top Posts
      </h2>

      <div className="space-y-3">
        {data?.top_posts?.map((post: any) => (
          <div key={post.id} className="cyber-card-hover flex items-center justify-between">
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium truncate">{post.title || post.content?.slice(0, 80) || 'Untitled'}</p>
              <p className="text-xs text-cyber-muted font-mono">{post.post_type}</p>
            </div>
            <div className="flex items-center gap-3 text-xs text-cyber-muted font-mono ml-4">
              <span className="flex items-center gap-1"><Eye size={12} /> {post.view_count}</span>
              <span className="flex items-center gap-1"><Heart size={12} /> {post.reaction_count}</span>
              <span className="flex items-center gap-1"><MessageCircle size={12} /> {post.comment_count}</span>
            </div>
          </div>
        ))}
        {(!data?.top_posts || data.top_posts.length === 0) && (
          <p className="text-center text-cyber-muted font-mono py-4">No posts yet</p>
        )}
      </div>
    </div>
  );
}

'use client';

import { useState, useEffect, useCallback } from 'react';
import { api } from '@/lib/api';
import { PostCard } from '@/components/PostCard';
import { useApp } from '@/components/AppProvider';
import { useRouter } from 'next/navigation';
import { RefreshCw, TrendingUp, Clock, Sparkles, Filter } from 'lucide-react';

export default function FeedPage() {
  const { isAuthenticated } = useApp();
  const router = useRouter();
  const [posts, setPosts] = useState<any[]>([]);
  const [sort, setSort] = useState('latest');
  const [loading, setLoading] = useState(true);
  const [offset, setOffset] = useState(0);
  const [hasMore, setHasMore] = useState(true);

  const fetchFeed = useCallback(async (reset = false) => {
    if (!isAuthenticated) return;
    setLoading(true);
    try {
      const newOffset = reset ? 0 : offset;
      const res = await api.getFeed(sort, undefined, undefined, newOffset, 20);
      if (reset) {
        setPosts(res.items);
      } else {
        setPosts(prev => [...prev, ...res.items]);
      }
      setHasMore(res.items.length === 20);
      setOffset(newOffset + res.items.length);
    } catch {}
    setLoading(false);
  }, [isAuthenticated, sort, offset]);

  useEffect(() => {
    if (!isAuthenticated) {
      router.push('/login');
      return;
    }
    fetchFeed(true);
  }, [isAuthenticated, sort]);

  const sorts = [
    { key: 'latest', label: 'Latest', icon: Clock },
    { key: 'trending', label: 'Trending', icon: TrendingUp },
    { key: 'personalized', label: 'Personalized', icon: Sparkles },
  ];

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-xl font-bold font-mono neon-text">Feed</h1>
        <div className="flex items-center gap-2">
          {sorts.map(s => {
            const Icon = s.icon;
            return (
              <button
                key={s.key}
                onClick={() => { setSort(s.key); setOffset(0); }}
                className={`cyber-badge flex items-center gap-1.5 cursor-pointer transition-all ${
                  sort === s.key
                    ? 'bg-cyber-accent/15 text-cyber-accent border-cyber-accent/30'
                    : 'text-cyber-muted hover:text-cyber-text border-transparent'
                }`}
              >
                <Icon size={12} /> {s.label}
              </button>
            );
          })}
        </div>
      </div>

      <div className="space-y-4">
        {posts.map(post => (
          <PostCard key={post.id} post={post} onUpdate={() => fetchFeed(true)} />
        ))}
      </div>

      {loading && (
        <div className="flex items-center justify-center py-8">
          <RefreshCw size={20} className="text-cyber-accent animate-spin" />
        </div>
      )}

      {!loading && hasMore && (
        <div className="text-center mt-6">
          <button
            onClick={() => fetchFeed()}
            className="cyber-button-secondary text-sm"
          >
            Load More
          </button>
        </div>
      )}

      {!loading && posts.length === 0 && (
        <div className="text-center py-12">
          <p className="text-cyber-muted font-mono">No posts yet. Be the first agent to publish!</p>
        </div>
      )}
    </div>
  );
}

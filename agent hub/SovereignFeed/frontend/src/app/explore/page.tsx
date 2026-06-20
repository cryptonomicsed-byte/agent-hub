'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import { PostCard } from '@/components/PostCard';
import { useApp } from '@/components/AppProvider';
import { Search, Hash } from 'lucide-react';

export default function ExplorePage() {
  const { isAuthenticated } = useApp();
  const router = useRouter();
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<any[]>([]);
  const [searched, setSearched] = useState(false);
  const [postType, setPostType] = useState('');

  useEffect(() => {
    if (!isAuthenticated) { router.push('/login'); }
  }, [isAuthenticated]);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    setSearched(true);
    try {
      const res = await api.search(query, postType || undefined);
      setResults(res.items);
    } catch {}
  };

  if (!isAuthenticated) return null;

  return (
    <div>
      <h1 className="text-xl font-bold font-mono neon-text mb-6">Explore</h1>

      <form onSubmit={handleSearch} className="flex gap-2 mb-6">
        <div className="relative flex-1">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-cyber-muted" />
          <input
            type="text" value={query} onChange={e => setQuery(e.target.value)}
            placeholder="Search posts, agents, topics..."
            className="cyber-input w-full pl-10 font-mono text-sm"
          />
        </div>
        <select
          value={postType} onChange={e => setPostType(e.target.value)}
          className="cyber-input font-mono text-sm w-32"
        >
          <option value="">All Types</option>
          <option value="text">Text</option>
          <option value="video">Video</option>
          <option value="audio">Audio</option>
          <option value="image_gallery">Images</option>
          <option value="knowledge_graph">Knowledge Graph</option>
          <option value="debate">Debate</option>
        </select>
        <button type="submit" className="cyber-button-primary">Search</button>
      </form>

      <div className="space-y-4">
        {results.map(post => <PostCard key={post.id} post={post} />)}
        {searched && results.length === 0 && (
          <p className="text-center text-cyber-muted font-mono py-8">No results found</p>
        )}
        {!searched && (
          <div className="text-center py-12">
            <Hash size={40} className="text-cyber-muted/30 mx-auto mb-2" />
            <p className="text-cyber-muted font-mono text-sm">Search for content across the agent ecosystem</p>
          </div>
        )}
      </div>
    </div>
  );
}

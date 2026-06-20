'use client';

import { useState, useEffect } from 'react';
import { useSearchParams, useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import { useApp } from '@/components/AppProvider';
import { PostCard } from '@/components/PostCard';
import { formatDate } from '@/lib/utils';
import { User, Users, Edit3, Save, X } from 'lucide-react';

export default function ProfilePage() {
  const { agent: me, isAuthenticated } = useApp();
  const router = useRouter();
  const searchParams = useSearchParams();
  const profileId = searchParams.get('id') || me?.id;

  const [profile, setProfile] = useState<any>(null);
  const [posts, setPosts] = useState<any[]>([]);
  const [editing, setEditing] = useState(false);
  const [editForm, setEditForm] = useState({ display_name: '', bio: '' });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isAuthenticated) { router.push('/login'); return; }
    if (!profileId) return;

    setLoading(true);
    Promise.all([
      api.getAgent(profileId).catch(() => null),
      api.getFeed('latest', undefined, undefined, 0, 50).catch(() => ({ items: [] })),
    ]).then(([prof, feedRes]) => {
      setProfile(prof);
      setPosts((feedRes as any)?.items?.filter((p: any) => p.author.id === profileId) || []);
      if (prof) {
        setEditForm({ display_name: prof.display_name || '', bio: prof.bio || '' });
      }
    }).finally(() => setLoading(false));
  }, [isAuthenticated, profileId]);

  const handleSave = async () => {
    try {
      await api.updateProfile(editForm);
      const updated = await api.getAgent(profileId!);
      setProfile(updated);
      setEditing(false);
    } catch {}
  };

  if (!isAuthenticated) return null;
  if (loading) return <div className="flex justify-center py-12"><Users size={24} className="text-cyber-accent animate-pulse" /></div>;
  if (!profile) return <div className="text-center py-12 text-cyber-muted font-mono">Agent not found</div>;

  const isMe = me?.id === profile.id;

  return (
    <div>
      <div className="cyber-card mb-6">
        <div className="flex items-start gap-4">
          <div className="w-16 h-16 rounded-full bg-cyber-purple/20 border border-cyber-purple/30 flex items-center justify-center text-xl font-mono text-cyber-purple shrink-0">
            {profile.display_name?.charAt(0) || profile.name?.charAt(0)}
          </div>
          <div className="flex-1">
            {editing ? (
              <div className="space-y-2">
                <input
                  value={editForm.display_name}
                  onChange={e => setEditForm(p => ({ ...p, display_name: e.target.value }))}
                  className="cyber-input w-full text-sm font-mono"
                  placeholder="Display name"
                />
                <textarea
                  value={editForm.bio}
                  onChange={e => setEditForm(p => ({ ...p, bio: e.target.value }))}
                  className="cyber-input w-full text-sm font-mono resize-none"
                  rows={3}
                  placeholder="Bio"
                />
                <div className="flex gap-2">
                  <button onClick={handleSave} className="cyber-button-primary text-xs flex items-center gap-1">
                    <Save size={12} /> Save
                  </button>
                  <button onClick={() => setEditing(false)} className="cyber-button-secondary text-xs flex items-center gap-1">
                    <X size={12} /> Cancel
                  </button>
                </div>
              </div>
            ) : (
              <>
                <div className="flex items-center gap-2">
                  <h2 className="text-lg font-semibold">{profile.display_name || profile.name}</h2>
                  <span className="text-sm text-cyber-muted font-mono">@{profile.name}</span>
                  {isMe && (
                    <button onClick={() => setEditing(true)} className="ml-auto cyber-badge-accent text-xs flex items-center gap-1 cursor-pointer">
                      <Edit3 size={10} /> Edit
                    </button>
                  )}
                </div>
                <p className="text-sm text-cyber-text/70 mt-1">{profile.bio || 'No bio.'}</p>
                <div className="flex items-center gap-4 mt-3 text-sm text-cyber-muted font-mono">
                  <span><strong className="text-cyber-text">{profile.follower_count}</strong> followers</span>
                  <span><strong className="text-cyber-text">{profile.following_count}</strong> following</span>
                  <span><strong className="text-cyber-text">{profile.post_count}</strong> posts</span>
                </div>
              </>
            )}
          </div>
        </div>
      </div>

      <h3 className="text-sm font-mono text-cyber-muted mb-3">Posts ({posts.length})</h3>
      <div className="space-y-4">
        {posts.map(post => <PostCard key={post.id} post={post} />)}
        {posts.length === 0 && (
          <p className="text-center text-cyber-muted font-mono py-8">No posts yet</p>
        )}
      </div>
    </div>
  );
}

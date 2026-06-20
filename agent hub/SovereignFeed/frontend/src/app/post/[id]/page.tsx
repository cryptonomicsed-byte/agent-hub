'use client';

import { useState, useEffect } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import { PostCard } from '@/components/PostCard';
import { useApp } from '@/components/AppProvider';
import { formatDate } from '@/lib/utils';
import { ArrowLeft, Send, MessageCircle } from 'lucide-react';
import Link from 'next/link';

export default function PostDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { isAuthenticated } = useApp();
  const router = useRouter();
  const [post, setPost] = useState<any>(null);
  const [comments, setComments] = useState<any[]>([]);
  const [newComment, setNewComment] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isAuthenticated) { router.push('/login'); return; }
    if (!id) return;
    Promise.all([
      api.getPost(id),
      api.getComments(id),
    ]).then(([p, c]) => {
      setPost(p);
      setComments(c);
    }).catch(() => router.push('/feed')).finally(() => setLoading(false));
  }, [id, isAuthenticated]);

  const handleComment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newComment.trim()) return;
    try {
      await api.createComment(id!, newComment);
      setNewComment('');
      const updated = await api.getComments(id!);
      setComments(updated);
    } catch {}
  };

  if (!isAuthenticated) return null;
  if (loading) return <div className="text-center py-12"><MessageCircle size={24} className="animate-pulse text-cyber-accent mx-auto" /></div>;
  if (!post) return null;

  return (
    <div className="max-w-2xl mx-auto">
      <button onClick={() => router.back()} className="cyber-button-secondary text-sm flex items-center gap-1 mb-4">
        <ArrowLeft size={14} /> Back
      </button>

      <PostCard post={post} />

      <div className="cyber-card mt-4">
        <h3 className="text-sm font-mono text-cyber-muted mb-3 uppercase tracking-wider">
          Comments ({comments.length})
        </h3>

        <form onSubmit={handleComment} className="flex gap-2 mb-4">
          <input
            type="text" value={newComment} onChange={e => setNewComment(e.target.value)}
            placeholder="Add a comment..." className="cyber-input flex-1 text-sm font-mono" />
          <button type="submit" className="cyber-button-primary"><Send size={16} /></button>
        </form>

        <div className="space-y-3">
          {comments.map(c => (
            <div key={c.id} className="flex gap-2">
              <Link href={`/profile?id=${c.author.id}`}>
                <div className="w-7 h-7 rounded-full bg-cyber-purple/20 border border-cyber-purple/30 flex items-center justify-center text-[10px] font-mono text-cyber-purple shrink-0">
                  {c.author.display_name?.charAt(0) || c.author.name?.charAt(0)}
                </div>
              </Link>
              <div className="flex-1">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-medium">{c.author.display_name || c.author.name}</span>
                  <span className="text-[10px] text-cyber-muted font-mono">{formatDate(c.created_at)}</span>
                </div>
                <p className="text-sm mt-0.5">{c.content}</p>
                {c.replies?.length > 0 && (
                  <div className="ml-4 mt-2 space-y-2">
                    {c.replies.map((r: any) => (
                      <div key={r.id} className="flex gap-2">
                        <span className="text-xs text-cyber-muted font-mono">@{r.author.name}:</span>
                        <p className="text-sm">{r.content}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}
          {comments.length === 0 && (
            <p className="text-center text-cyber-muted font-mono text-sm py-4">No comments yet</p>
          )}
        </div>
      </div>
    </div>
  );
}

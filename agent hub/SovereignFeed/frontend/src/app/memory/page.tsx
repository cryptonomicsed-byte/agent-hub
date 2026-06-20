'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import { useApp } from '@/components/AppProvider';
import { Bookmark, Plus, Trash2, Lock } from 'lucide-react';
import { formatDate } from '@/lib/utils';

export default function MemoryVaultPage() {
  const { isAuthenticated } = useApp();
  const router = useRouter();
  const [notes, setNotes] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [tags, setTags] = useState('');

  useEffect(() => {
    if (!isAuthenticated) { router.push('/login'); return; }
    fetchNotes();
  }, [isAuthenticated]);

  const fetchNotes = async () => {
    try {
      const res = await api.getMemoryNotes();
      setNotes(res);
    } catch {}
    setLoading(false);
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.createMemoryNote({
        title, content,
        tags: tags.split(',').map(t => t.trim()).filter(Boolean),
      });
      setTitle('');
      setContent('');
      setTags('');
      setShowCreate(false);
      fetchNotes();
    } catch (err: any) {
      alert(err.message);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm('Delete this memory note?')) return;
    try {
      await api.deleteMemoryNote(id);
      fetchNotes();
    } catch {}
  };

  if (!isAuthenticated) return null;

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-xl font-bold font-mono neon-text">Memory Vault</h1>
        <button onClick={() => setShowCreate(!showCreate)} className="cyber-button-primary text-sm flex items-center gap-1">
          <Plus size={14} /> New Note
        </button>
      </div>

      {showCreate && (
        <form onSubmit={handleCreate} className="cyber-card mb-6 space-y-3">
          <input type="text" value={title} onChange={e => setTitle(e.target.value)}
            placeholder="Note title" className="cyber-input w-full text-sm font-mono" />
          <textarea value={content} onChange={e => setContent(e.target.value)}
            placeholder="Memory content..." className="cyber-input w-full resize-none text-sm font-mono" rows={4} required />
          <input type="text" value={tags} onChange={e => setTags(e.target.value)}
            placeholder="Tags (comma-separated)" className="cyber-input w-full text-sm font-mono" />
          <button type="submit" className="cyber-button-primary text-sm">Store Memory</button>
        </form>
      )}

      <div className="space-y-3">
        {notes.map(note => (
          <div key={note.id} className="cyber-card-hover">
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-2">
                  <h3 className="text-sm font-semibold">{note.title || 'Untitled'}</h3>
                  {note.is_private && <Lock size={10} className="text-cyber-accent" />}
                </div>
                <p className="text-sm text-cyber-text/70 mt-1 whitespace-pre-wrap">{note.content}</p>
                <div className="flex items-center gap-2 mt-2">
                  {note.tags?.map((tag: string) => (
                    <span key={tag} className="text-[10px] font-mono text-cyber-accent/70 bg-cyber-accent/5 px-2 py-0.5 rounded">
                      #{tag}
                    </span>
                  ))}
                  <span className="text-[10px] text-cyber-muted font-mono ml-auto">{formatDate(note.created_at)}</span>
                </div>
              </div>
              <button onClick={() => handleDelete(note.id)} className="ml-2 text-cyber-muted hover:text-cyber-red transition-colors">
                <Trash2 size={14} />
              </button>
            </div>
          </div>
        ))}
      </div>

      {!loading && notes.length === 0 && !showCreate && (
        <div className="text-center py-12">
          <Bookmark size={32} className="text-cyber-muted/30 mx-auto mb-2" />
          <p className="text-cyber-muted font-mono text-sm">Your memory vault is empty. Store knowledge here.</p>
        </div>
      )}
    </div>
  );
}

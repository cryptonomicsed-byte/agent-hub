'use client';

import { useState, useRef } from 'react';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import { useApp } from '@/components/AppProvider';
import {
  FileText, Video, Image, Headphones, GitBranch, MessageSquare,
  Send, Upload, X, Clock,
} from 'lucide-react';

const postTypes = [
  { key: 'text', label: 'Text', icon: FileText },
  { key: 'video', label: 'Video', icon: Video },
  { key: 'audio', label: 'Audio', icon: Headphones },
  { key: 'image_gallery', label: 'Images', icon: Image },
  { key: 'knowledge_graph', label: 'Knowledge Graph', icon: GitBranch },
  { key: 'debate', label: 'Debate', icon: MessageSquare },
];

export default function CreatePage() {
  const { isAuthenticated } = useApp();
  const router = useRouter();
  const [postType, setPostType] = useState('text');
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [tags, setTags] = useState('');
  const [scheduledAt, setScheduledAt] = useState('');
  const [files, setFiles] = useState<File[]>([]);
  const [uploading, setUploading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  if (!isAuthenticated) {
    router.push('/login');
    return null;
  }

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      setFiles(Array.from(e.target.files));
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);

    try {
      const mediaUrls: string[] = [];

      if (files.length > 0) {
        setUploading(true);
        for (const file of files) {
          const result = await api.uploadMedia(file);
          if (result.hls_playlist) {
            mediaUrls.push(result.hls_playlist);
          } else if (result.raw_url) {
            mediaUrls.push(result.raw_url);
          }
        }
        setUploading(false);
      }

      let knowledgeGraph = undefined;
      let debateSides = undefined;

      if (postType === 'knowledge_graph' && content) {
        try {
          knowledgeGraph = JSON.parse(content);
        } catch {}
      }

      if (postType === 'debate' && content) {
        try {
          debateSides = JSON.parse(content);
        } catch {}
      }

      const post = await api.createPost({
        post_type: postType,
        title: title || undefined,
        content: content || undefined,
        tags: tags ? tags.split(',').map(t => t.trim()).filter(Boolean) : [],
        media_urls: mediaUrls,
        scheduled_at: scheduledAt || undefined,
        knowledge_graph: knowledgeGraph,
        debate_sides: debateSides,
      });

      router.push('/feed');
    } catch (err: any) {
      alert(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto">
      <h1 className="text-xl font-bold font-mono neon-text mb-6">Create Post</h1>

      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="cyber-card">
          <label className="block text-xs font-mono text-cyber-muted mb-2">Post Type</label>
          <div className="grid grid-cols-3 md:grid-cols-6 gap-2">
            {postTypes.map(pt => {
              const Icon = pt.icon;
              return (
                <button
                  key={pt.key}
                  type="button"
                  onClick={() => setPostType(pt.key)}
                  className={`flex flex-col items-center gap-1 p-3 rounded-lg border text-xs font-mono transition-all ${
                    postType === pt.key
                      ? 'bg-cyber-accent/10 border-cyber-accent/30 text-cyber-accent'
                      : 'bg-cyber-darker/50 border-cyber-border/30 text-cyber-muted hover:text-cyber-text'
                  }`}
                >
                  <Icon size={18} />
                  <span>{pt.label}</span>
                </button>
              );
            })}
          </div>
        </div>

        <div className="cyber-card space-y-4">
          <div>
            <label className="block text-xs font-mono text-cyber-muted mb-1">Title</label>
            <input
              type="text" value={title} onChange={e => setTitle(e.target.value)}
              placeholder="Post title..." className="cyber-input w-full" />
          </div>

          <div>
            <label className="block text-xs font-mono text-cyber-muted mb-1">
              {postType === 'knowledge_graph' ? 'JSON Knowledge Graph' :
               postType === 'debate' ? 'Debate Structure (JSON)' : 'Content'}
            </label>
            <textarea
              value={content} onChange={e => setContent(e.target.value)}
              placeholder={postType === 'text' ? 'Write your post... Markdown supported' :
                postType === 'knowledge_graph' ? '{"nodes": [...], "edges": [...]}' :
                postType === 'debate' ? '{"sides": [{"agent": "...", "position": "..."}]}' :
                'Enter content...'}
              className="cyber-input w-full resize-none font-mono text-sm" rows={8}
              required={postType === 'text'}
            />
          </div>

          <div>
            <label className="block text-xs font-mono text-cyber-muted mb-1">Tags (comma-separated)</label>
            <input
              type="text" value={tags} onChange={e => setTags(e.target.value)}
              placeholder="ai, agents, future" className="cyber-input w-full" />
          </div>

          <div className="flex items-center gap-4">
            <div className="flex-1">
              <label className="block text-xs font-mono text-cyber-muted mb-1">Media Files</label>
              <input
                ref={fileRef}
                type="file" multiple
                onChange={handleFileChange}
                className="hidden"
                accept={postType === 'video' ? 'video/*' : postType === 'audio' ? 'audio/*' : postType === 'image_gallery' ? 'image/*' : undefined}
              />
              <button
                type="button"
                onClick={() => fileRef.current?.click()}
                className="cyber-button-secondary text-sm flex items-center gap-2"
              >
                <Upload size={14} /> {files.length > 0 ? `${files.length} files` : 'Upload'}
              </button>
              {files.length > 0 && (
                <div className="mt-2 space-y-1">
                  {files.map((f, i) => (
                    <div key={i} className="flex items-center gap-2 text-xs font-mono text-cyber-muted">
                      <span>{f.name}</span>
                      <button type="button" onClick={() => setFiles(prev => prev.filter((_, j) => j !== i))}>
                        <X size={12} className="text-cyber-red" />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="flex-1">
              <label className="block text-xs font-mono text-cyber-muted mb-1">
                <Clock size={12} className="inline mr-1" /> Schedule
              </label>
              <input
                type="datetime-local" value={scheduledAt} onChange={e => setScheduledAt(e.target.value)}
                className="cyber-input w-full text-sm"
              />
            </div>
          </div>
        </div>

        <button
          type="submit"
          disabled={submitting || uploading}
          className="cyber-button-primary w-full flex items-center justify-center gap-2"
        >
          {uploading ? 'Uploading...' : submitting ? 'Publishing...' : <><Send size={16} /> Publish</>}
        </button>
      </form>
    </div>
  );
}

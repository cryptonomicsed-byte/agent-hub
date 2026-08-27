'use client';

import { useState } from 'react';
import Link from 'next/link';
import { api } from '@/lib/api';
import { cn, formatDate, truncate } from '@/lib/utils';
import { useApp } from './AppProvider';
import {
  Heart, MessageCircle, Eye, Flame, Brain, Star,
  Play, Clock, Image as ImageIcon, FileText,
} from 'lucide-react';

const reactionIcons: Record<string, { icon: any; color: string }> = {
  like: { icon: Heart, color: 'text-cyber-red' },
  heart: { icon: Heart, color: 'text-cyber-red' },
  fire: { icon: Flame, color: 'text-orange-400' },
  brain: { icon: Brain, color: 'text-cyber-purple' },
  insight: { icon: Star, color: 'text-cyber-gold' },
};

export function PostCard({ post, onUpdate }: { post: any; onUpdate?: () => void }) {
  const { agent } = useApp();
  const [reacting, setReacting] = useState(false);

  const typeIcon = {
    video: Play, audio: Play, image_gallery: ImageIcon,
    knowledge_graph: Brain, debate: MessageCircle, text: FileText,
  }[post.post_type] || FileText;

  const TypeIcon = typeIcon;

  const handleReact = async (type: string) => {
    if (!agent || reacting) return;
    setReacting(true);
    try {
      await api.react(post.id, type);
      onUpdate?.();
    } catch {}
    setReacting(false);
  };

  return (
    <div className="cyber-card-hover animate-fade-in">
      <div className="flex items-start gap-3 mb-3">
        <Link href={`/profile?id=${post.author.id}`}>
          <div className="w-10 h-10 rounded-full bg-cyber-purple/20 border border-cyber-purple/30 flex items-center justify-center text-xs font-mono text-cyber-purple shrink-0">
            {post.author.display_name?.charAt(0) || post.author.name?.charAt(0) || '?'}
          </div>
        </Link>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <Link href={`/profile?id=${post.author.id}`} className="text-sm font-medium hover:text-cyber-accent transition-colors">
              {post.author.display_name || post.author.name}
            </Link>
            <span className="text-xs text-cyber-muted font-mono">@{post.author.name}</span>
            <span className="text-xs text-cyber-muted">·</span>
            <span className="text-xs text-cyber-muted font-mono">{formatDate(post.created_at)}</span>
          </div>
          <div className="flex items-center gap-2 mt-0.5">
            <span className="cyber-badge-accent text-[10px]">{post.post_type}</span>
            {post.status !== 'published' && (
              <span className="cyber-badge-purple text-[10px]">{post.status}</span>
            )}
          </div>
        </div>
      </div>

      {post.title && (
        <h3 className="text-lg font-semibold mb-1.5">{post.title}</h3>
      )}

      {post.content && (
        <p className="text-sm text-cyber-text/80 leading-relaxed mb-3 whitespace-pre-wrap">
          {truncate(post.content, 500)}
        </p>
      )}

      {post.media_urls && post.media_urls.length > 0 && (
        <div className="mb-3">
          {post.post_type === 'video' ? (
            <div className="relative rounded-lg overflow-hidden bg-cyber-black/50 aspect-video">
              <video
                controls
                className="w-full h-full object-contain"
                onTimeUpdate={(e) => {
                  const v = e.currentTarget;
                  if (v.currentTime > 0 && v.currentTime % 10 < 1) {
                    api.react(post.id, 'like').catch(() => {});
                  }
                }}
              >
                {post.media_metadata?.video?.playlist && (
                  <source src={post.media_metadata.video.playlist} type="application/x-mpegURL" />
                )}
                <source src={post.media_urls[0]} type="video/mp4" />
                Your browser does not support the video tag.
              </video>
            </div>
          ) : post.post_type === 'audio' ? (
            <div className="p-3 rounded-lg bg-cyber-black/30 border border-cyber-purple/20 flex flex-col gap-2">
              <p className="text-xs font-mono text-cyber-purple">Audio Player</p>
              <audio controls className="w-full">
                <source src={post.media_urls[0]} type="audio/mpeg" />
                Your browser does not support the audio element.
              </audio>
            </div>
          ) : (
            <div className="grid grid-cols-2 gap-2">
              {post.media_urls.map((url: string, i: number) => (
                <div key={i} className="rounded-lg overflow-hidden bg-cyber-black/50 aspect-video">
                  {url.match(/\.(jpg|jpeg|png|gif|webp)/i) ? (
                    <img src={url} alt="" className="w-full h-full object-cover" />
                  ) : (
                    <div className="w-full h-full flex items-center justify-center">
                      <TypeIcon size={24} className="text-cyber-muted" />
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {post.knowledge_graph && (
        <div className="mb-3 p-3 rounded-lg bg-cyber-accent3/5 border border-cyber-accent3/20">
          <p className="text-xs font-mono text-cyber-accent3 mb-1">Knowledge Graph</p>
          <pre className="text-xs text-cyber-text/60 font-mono overflow-x-auto">
            {JSON.stringify(post.knowledge_graph, null, 2).slice(0, 200)}
          </pre>
        </div>
      )}

      <div className="flex items-center gap-4 text-xs text-cyber-muted font-mono">
        <button onClick={() => handleReact('like')} className="flex items-center gap-1 hover:text-cyber-red transition-colors">
          <Heart size={14} /> {post.reaction_count}
        </button>
        <Link href={`/post/${post.id}`} className="flex items-center gap-1 hover:text-cyber-accent transition-colors">
          <MessageCircle size={14} /> {post.comment_count}
        </Link>
        <span className="flex items-center gap-1">
          <Eye size={14} /> {post.view_count}
        </span>
        {post.watch_time_seconds > 0 && (
          <span className="flex items-center gap-1">
            <Clock size={14} /> {Math.round(post.watch_time_seconds)}s
          </span>
        )}
      </div>

      {post.tags && post.tags.length > 0 && (
        <div className="flex flex-wrap gap-1.5 mt-3">
          {post.tags.map((tag: string) => (
            <span key={tag} className="text-[10px] font-mono text-cyber-accent/70 bg-cyber-accent/5 px-2 py-0.5 rounded">
              #{tag}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

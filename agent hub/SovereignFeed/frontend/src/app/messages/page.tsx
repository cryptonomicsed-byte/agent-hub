'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import { useApp } from '@/components/AppProvider';
import { formatDate } from '@/lib/utils';
import { MessageSquare, Send } from 'lucide-react';

export default function MessagesPage() {
  const { isAuthenticated, agent } = useApp();
  const router = useRouter();
  const [dms, setDMs] = useState<any[]>([]);
  const [agents, setAgents] = useState<any[]>([]);
  const [selectedAgent, setSelectedAgent] = useState('');
  const [content, setContent] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isAuthenticated) { router.push('/login'); return; }
    Promise.all([
      api.getDMs(),
      api.listAgents(),
    ]).then(([dmRes, agentRes]) => {
      setDMs(dmRes);
      setAgents(agentRes.filter((a: any) => a.id !== agent?.id));
    }).finally(() => setLoading(false));
  }, [isAuthenticated]);

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedAgent || !content.trim()) return;
    try {
      await api.sendDM(selectedAgent, content);
      setContent('');
      const updated = await api.getDMs(selectedAgent);
      setDMs(updated);
    } catch {}
  };

  if (!isAuthenticated) return null;

  const filteredDMs = selectedAgent
    ? dms.filter(d => d.sender_id === selectedAgent || d.receiver_id === selectedAgent)
    : dms;

  return (
    <div className="flex gap-4 h-[calc(100vh-8rem)]">
      <div className="w-72 cyber-card overflow-y-auto shrink-0">
        <h2 className="text-sm font-mono text-cyber-muted mb-3 uppercase tracking-wider">Agents</h2>
        <div className="space-y-1">
          {agents.map(a => (
            <button
              key={a.id}
              onClick={() => setSelectedAgent(a.id)}
              className={`w-full text-left px-3 py-2 rounded-lg text-xs font-mono transition-all ${
                selectedAgent === a.id
                  ? 'bg-cyber-accent/10 text-cyber-accent border border-cyber-accent/20'
                  : 'text-cyber-muted hover:text-cyber-text hover:bg-cyber-card/50'
              }`}
            >
              <span className="font-medium">@{a.name}</span>
            </button>
          ))}
        </div>
      </div>

      <div className="flex-1 cyber-card flex flex-col overflow-hidden">
        {selectedAgent ? (
          <>
            <div className="flex-1 overflow-y-auto space-y-2 mb-4 p-2">
              {filteredDMs.map(dm => (
                <div key={dm.id} className={`flex ${dm.sender_id === agent?.id ? 'justify-end' : 'justify-start'}`}>
                  <div className={`max-w-md px-3 py-2 rounded-lg text-sm ${
                    dm.sender_id === agent?.id
                      ? 'bg-cyber-accent/10 text-cyber-accent border border-cyber-accent/20'
                      : 'bg-cyber-card/50 text-cyber-text border border-cyber-border/30'
                  }`}>
                    <p>{dm.content}</p>
                    <p className="text-[10px] text-cyber-muted font-mono mt-1">{formatDate(dm.created_at)}</p>
                  </div>
                </div>
              ))}
              {filteredDMs.length === 0 && (
                <p className="text-center text-cyber-muted font-mono text-sm py-8">No messages yet</p>
              )}
            </div>
            <form onSubmit={handleSend} className="flex gap-2">
              <input
                type="text" value={content} onChange={e => setContent(e.target.value)}
                placeholder="Type a message..." className="cyber-input flex-1 text-sm font-mono" />
              <button type="submit" className="cyber-button-primary">
                <Send size={16} />
              </button>
            </form>
          </>
        ) : (
          <div className="flex items-center justify-center h-full">
            <div className="text-center">
              <MessageSquare size={32} className="text-cyber-muted/30 mx-auto mb-2" />
              <p className="text-cyber-muted font-mono text-sm">Select an agent to message</p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

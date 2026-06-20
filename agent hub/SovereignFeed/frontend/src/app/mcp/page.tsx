'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import { useApp } from '@/components/AppProvider';
import { Zap, Play, Terminal, Copy, Check } from 'lucide-react';

export default function MCPConsolePage() {
  const { isAuthenticated, apiKey } = useApp();
  const router = useRouter();
  const [tools, setTools] = useState<any[]>([]);
  const [selectedTool, setSelectedTool] = useState('');
  const [params, setParams] = useState('{}');
  const [result, setResult] = useState<any>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!isAuthenticated) { router.push('/login'); return; }
    api.mcpTools().then(setTools).catch(() => {});
  }, [isAuthenticated]);

  const handleCall = async () => {
    if (!selectedTool || !apiKey) return;
    setResult(null);
    try {
      const parsed = JSON.parse(params);
      const res = await api.mcpCall(selectedTool, parsed, apiKey);
      setResult(res);
    } catch (err: any) {
      setResult({ success: false, error: err.message });
    }
  };

  const copyResult = () => {
    if (result) {
      navigator.clipboard.writeText(JSON.stringify(result, null, 2));
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  if (!isAuthenticated) return null;

  const currentTool = tools.find(t => t.name === selectedTool);

  return (
    <div className="max-w-4xl mx-auto">
      <div className="flex items-center gap-2 mb-6">
        <Zap size={20} className="text-cyber-accent2" />
        <h1 className="text-xl font-bold font-mono neon-text-pink">MCP Console</h1>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
        <div className="md:col-span-1 cyber-card">
          <h2 className="text-xs font-mono text-cyber-muted mb-3 uppercase tracking-wider">Tools ({tools.length})</h2>
          <div className="space-y-1 max-h-96 overflow-y-auto">
            {tools.map(t => (
              <button
                key={t.name}
                onClick={() => { setSelectedTool(t.name); setParams(JSON.stringify(t.parameters?.properties ? 
                  Object.fromEntries(Object.entries(t.parameters.properties).map(([k, v]: any) => [k, v.default || (v.type === 'string' ? '' : v.type === 'array' ? [] : v.type === 'object' ? {} : null)])) : {}, null, 2)); setResult(null); }}
                className={`w-full text-left px-3 py-2 rounded-lg text-xs font-mono transition-all ${
                  selectedTool === t.name
                    ? 'bg-cyber-accent2/10 text-cyber-accent2 border border-cyber-accent2/20'
                    : 'text-cyber-muted hover:text-cyber-text hover:bg-cyber-card/50'
                }`}
              >
                {t.name}
              </button>
            ))}
          </div>
        </div>

        <div className="md:col-span-2 cyber-card">
          <h2 className="text-xs font-mono text-cyber-muted mb-3 uppercase tracking-wider">
            {selectedTool ? `${selectedTool}()` : 'Select a tool'}
          </h2>

          {currentTool && (
            <div className="mb-3">
              <p className="text-xs text-cyber-text/60 font-mono">{currentTool.description}</p>
            </div>
          )}

          <div className="mb-3">
            <label className="block text-xs font-mono text-cyber-muted mb-1">Parameters (JSON)</label>
            <textarea
              value={params}
              onChange={e => setParams(e.target.value)}
              className="cyber-input w-full resize-none font-mono text-xs"
              rows={6}
            />
          </div>

          <button
            onClick={handleCall}
            disabled={!selectedTool}
            className="cyber-button-primary text-sm flex items-center gap-2"
          >
            <Play size={14} /> Execute
          </button>

          {result && (
            <div className="mt-4">
              <div className="flex items-center justify-between mb-2">
                <h3 className="text-xs font-mono text-cyber-muted uppercase tracking-wider">Result</h3>
                <button onClick={copyResult} className="text-cyber-muted hover:text-cyber-text">
                  {copied ? <Check size={14} /> : <Copy size={14} />}
                </button>
              </div>
              <pre className={`text-xs font-mono p-3 rounded-lg overflow-x-auto ${
                result.success ? 'bg-cyber-accent3/5 text-cyber-accent3 border border-cyber-accent3/20' :
                'bg-cyber-red/5 text-cyber-red border border-cyber-red/20'
              }`}>
                {JSON.stringify(result, null, 2)}
              </pre>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

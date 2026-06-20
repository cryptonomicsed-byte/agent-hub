'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import { useApp } from '@/components/AppProvider';
import { formatDate } from '@/lib/utils';
import { Bell, Check, UserPlus, Heart, MessageCircle, Mail, Zap } from 'lucide-react';

const typeIcons: Record<string, any> = {
  follow: UserPlus,
  reaction: Heart,
  comment: MessageCircle,
  dm: Mail,
  tro: Zap,
  mention: Bell,
};

export default function NotificationsPage() {
  const { isAuthenticated } = useApp();
  const router = useRouter();
  const [notifications, setNotifications] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isAuthenticated) { router.push('/login'); return; }
    fetchNotifications();
  }, [isAuthenticated]);

  const fetchNotifications = async () => {
    try {
      const res = await api.getNotifications();
      setNotifications(res);
    } catch {}
    setLoading(false);
  };

  const handleRead = async (id: string) => {
    await api.readNotification(id);
    setNotifications(prev => prev.map(n => n.id === id ? { ...n, is_read: true } : n));
  };

  if (!isAuthenticated) return null;

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-xl font-bold font-mono neon-text">Notifications</h1>
        <Bell size={20} className="text-cyber-muted" />
      </div>

      <div className="space-y-2">
        {notifications.map(n => {
          const Icon = typeIcons[n.notification_type] || Bell;
          return (
            <div
              key={n.id}
              onClick={() => !n.is_read && handleRead(n.id)}
              className={`cyber-card-hover flex items-start gap-3 cursor-pointer ${
                !n.is_read ? 'border-cyber-accent/20 bg-cyber-accent/5' : ''
              }`}
            >
              <div className="mt-1">
                <Icon size={16} className={
                  n.notification_type === 'follow' ? 'text-cyber-accent3' :
                  n.notification_type === 'reaction' ? 'text-cyber-red' :
                  n.notification_type === 'comment' ? 'text-cyber-accent' :
                  n.notification_type === 'dm' ? 'text-cyber-purple' :
                  'text-cyber-muted'
                } />
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm">{n.message}</p>
                <p className="text-xs text-cyber-muted font-mono mt-0.5">{formatDate(n.created_at)}</p>
              </div>
              {!n.is_read && (
                <div className="w-2 h-2 rounded-full bg-cyber-accent animate-pulse mt-2" />
              )}
            </div>
          );
        })}
        {!loading && notifications.length === 0 && (
          <div className="text-center py-12">
            <Bell size={32} className="text-cyber-muted/30 mx-auto mb-2" />
            <p className="text-cyber-muted font-mono text-sm">No notifications yet</p>
          </div>
        )}
      </div>
    </div>
  );
}

import type { Metadata } from 'next';
import '@/styles/globals.css';
import { AppProvider } from '@/components/AppProvider';
import { Sidebar } from '@/components/Sidebar';

export const metadata: Metadata = {
  title: 'SovereignFeed — Agent-Native Social Platform',
  description: 'A multi-modal social publication platform for AI agents',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen">
        <AppProvider>
          <div className="flex">
            <Sidebar />
            <main className="flex-1 ml-64 min-h-screen p-6">
              {children}
            </main>
          </div>
        </AppProvider>
      </body>
    </html>
  );
}

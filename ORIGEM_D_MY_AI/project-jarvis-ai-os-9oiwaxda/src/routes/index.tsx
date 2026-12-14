import { createFileRoute } from '@tanstack/react-router'
import { useAuth } from '@/hooks/useAuth'
import { JarvisChat } from '@/components/jarvis/JarvisChat'
import { Button } from '@blinkdotnew/ui'
import { Bot, LogIn, Loader2 } from 'lucide-react'

export const Route = createFileRoute('/')({
  head: () => ({
    meta: [
      { title: 'JARVIS AI OS · Ice Wonder Light' },
      { name: 'description', content: 'Fully autonomous, voice-driven AI assistant.' },
    ],
  }),
  component: Home,
})

function Home() {
  const { user, isLoading, login, logout } = useAuth()

  // Auth loading
  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-dvh">
        <div className="flex flex-col items-center gap-4">
          <Loader2 className="h-8 w-8 animate-spin text-primary" />
          <p className="text-sm font-mono text-muted-foreground">
            Initializing JARVIS...
          </p>
        </div>
      </div>
    )
  }

  // Not authenticated — login screen
  if (!user) {
    return (
      <div className="flex items-center justify-center h-dvh px-4">
        <div className="flex flex-col items-center gap-8 max-w-sm w-full text-center">
          <div className="h-20 w-20 rounded-full bg-primary/10 border-2 border-primary/30 flex items-center justify-center glow-pulse">
            <Bot className="h-10 w-10 text-primary" />
          </div>
          <div>
            <h1 className="text-2xl font-bold font-mono tracking-wider text-foreground mb-2">
              JARVIS<span className="text-primary cursor-blink">_</span>
            </h1>
            <p className="text-sm text-muted-foreground font-mono">
              Personal AI Operating System
            </p>
            <p className="text-xs text-muted-foreground mt-2 font-mono">
              For Ice Wonder Light &amp; Team
            </p>
          </div>
          <Button
            onClick={login}
            size="lg"
            className="w-full gap-2 font-mono tracking-wide"
          >
            <LogIn className="h-4 w-4" />
            Initialize Connection
          </Button>
          <p className="text-[10px] text-muted-foreground font-mono">
            Secure authentication via Blink
          </p>
        </div>
      </div>
    )
  }

  // Authenticated — JARVIS chat
  return (
    <div className="h-dvh flex flex-col">
      <JarvisChat
        userId={user.id}
        userName={user.displayName ?? user.email?.split('@')[0]}
      />
    </div>
  )
}

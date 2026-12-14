import { useState, useRef, useEffect, useCallback } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Button } from '@blinkdotnew/ui'
import {
  Send,
  Mic,
  MicOff,
  Volume2,
  Trash2,
  Bot,
  User,
  Loader2,
} from 'lucide-react'
import { useJarvisChat, type ChatMessage } from '@/hooks/useJarvisChat'
import { cn } from '@/lib/utils'

interface JarvisChatProps {
  userId: string
  userName?: string
}

export function JarvisChat({ userId, userName }: JarvisChatProps) {
  const {
    messages,
    streamingText,
    isStreaming,
    isLoadingHistory,
    sendMessage,
    stopStreaming,
    clearChat,
    transcribeVoice,
    generateSpeech,
  } = useJarvisChat(userId)

  const [input, setInput] = useState('')
  const [isRecording, setIsRecording] = useState(false)
  const [isTranscribing, setIsTranscribing] = useState(false)
  const [speakingMsgId, setSpeakingMsgId] = useState<string | null>(null)

  const messagesEndRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const chunksRef = useRef<Blob[]>([])
  const streamRef = useRef<MediaStream | null>(null)
  const audioRef = useRef<HTMLAudioElement | null>(null)

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, streamingText])

  // Focus input on mount
  useEffect(() => {
    inputRef.current?.focus()
  }, [])

  // Cleanup recorder on unmount
  useEffect(() => {
    return () => {
      streamRef.current?.getTracks().forEach((t) => t.stop())
    }
  }, [])

  const handleSend = useCallback(() => {
    if (!input.trim() || isStreaming) return
    sendMessage(input)
    setInput('')
  }, [input, isStreaming, sendMessage])

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  // Voice recording
  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      streamRef.current = stream
      const recorder = new MediaRecorder(stream)
      mediaRecorderRef.current = recorder
      chunksRef.current = []

      recorder.ondataavailable = (e) => {
        chunksRef.current.push(e.data)
      }

      recorder.onstop = async () => {
        setIsRecording(false)
        setIsTranscribing(true)
        try {
          const audioBlob = new Blob(chunksRef.current, { type: 'audio/webm' })
          const text = await transcribeVoice(audioBlob)
          if (text.trim()) {
            sendMessage(text)
          }
        } catch (err) {
          console.error('Transcription failed:', err)
        } finally {
          setIsTranscribing(false)
          chunksRef.current = []
        }
      }

      recorder.start()
      setIsRecording(true)
    } catch (err) {
      console.error('Failed to start recording:', err)
    }
  }

  const stopRecording = () => {
    mediaRecorderRef.current?.stop()
    streamRef.current?.getTracks().forEach((t) => t.stop())
  }

  // Voice output
  const speakMessage = async (msg: ChatMessage) => {
    if (speakingMsgId === msg.id) {
      audioRef.current?.pause()
      setSpeakingMsgId(null)
      return
    }
    try {
      setSpeakingMsgId(msg.id)
      const url = await generateSpeech(msg.content)
      const audio = new Audio(url)
      audioRef.current = audio
      audio.onended = () => setSpeakingMsgId(null)
      audio.play().catch(() => setSpeakingMsgId(null))
    } catch {
      setSpeakingMsgId(null)
    }
  }

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <header className="shrink-0 border-b border-border px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="h-9 w-9 rounded-full bg-primary/20 border border-primary/40 flex items-center justify-center glow-pulse">
            <Bot className="h-5 w-5 text-primary" />
          </div>
          <div>
            <h1 className="text-sm font-semibold text-foreground font-mono tracking-wide">
              JARVIS<span className="text-primary cursor-blink">_</span>
            </h1>
            <p className="text-[11px] text-muted-foreground font-mono">
              {isStreaming ? 'PROCESSING...' : isTranscribing ? 'LISTENING...' : 'ONLINE'}
            </p>
          </div>
        </div>
        <Button
          variant="ghost"
          size="sm"
          onClick={clearChat}
          className="text-muted-foreground hover:text-foreground gap-1.5"
        >
          <Trash2 className="h-4 w-4" />
          <span className="hidden sm:inline text-xs">New Session</span>
        </Button>
      </header>

      {/* Messages */}
      <div className="flex-1 min-h-0 overflow-y-auto px-4 py-6">
        {isLoadingHistory ? (
          <div className="flex items-center justify-center h-full">
            <Loader2 className="h-6 w-6 animate-spin text-primary" />
          </div>
        ) : messages.length === 0 && !isStreaming ? (
          <div className="flex flex-col items-center justify-center h-full text-center px-4">
            <div className="h-16 w-16 rounded-full bg-primary/10 border border-primary/30 flex items-center justify-center mb-6 glow-pulse">
              <Bot className="h-8 w-8 text-primary" />
            </div>
            <h2 className="text-lg font-semibold font-mono text-foreground mb-2">
              JARVIS Online
            </h2>
            <p className="text-sm text-muted-foreground max-w-md font-mono">
              Hello{userName ? `, ${userName}` : ''}. I am fully operational. How may I assist you today?
            </p>
          </div>
        ) : (
          <div className="max-w-3xl mx-auto space-y-4">
            <AnimatePresence initial={false}>
              {messages.map((msg) => (
                <motion.div
                  key={msg.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.25 }}
                  className={cn(
                    'flex gap-3',
                    msg.role === 'user' ? 'justify-end' : 'justify-start'
                  )}
                >
                  {msg.role === 'assistant' && (
                    <div className="h-7 w-7 rounded-full bg-primary/10 border border-primary/30 flex items-center justify-center shrink-0 mt-0.5">
                      <Bot className="h-3.5 w-3.5 text-primary" />
                    </div>
                  )}
                  <div
                    className={cn(
                      'max-w-[85%] rounded-lg px-4 py-3',
                      msg.role === 'user'
                        ? 'bg-primary text-primary-foreground'
                        : 'bg-secondary border border-border'
                    )}
                  >
                    <p className="text-sm whitespace-pre-wrap leading-relaxed font-mono text-foreground">
                      {msg.content}
                    </p>
                    {msg.role === 'assistant' && (
                      <button
                        onClick={() => speakMessage(msg)}
                        className="mt-2 text-[10px] text-muted-foreground hover:text-primary transition-colors flex items-center gap-1"
                      >
                        <Volume2 className={cn('h-3 w-3', speakingMsgId === msg.id && 'text-primary')} />
                        {speakingMsgId === msg.id ? 'Speaking...' : 'Read aloud'}
                      </button>
                    )}
                  </div>
                  {msg.role === 'user' && (
                    <div className="h-7 w-7 rounded-full bg-accent/20 border border-accent/40 flex items-center justify-center shrink-0 mt-0.5">
                      <User className="h-3.5 w-3.5 text-accent" />
                    </div>
                  )}
                </motion.div>
              ))}
            </AnimatePresence>

            {/* Streaming response */}
            {isStreaming && streamingText && (
              <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className="flex gap-3"
              >
                <div className="h-7 w-7 rounded-full bg-primary/10 border border-primary/30 flex items-center justify-center shrink-0 mt-0.5">
                  <Bot className="h-3.5 w-3.5 text-primary" />
                </div>
                <div className="max-w-[85%] rounded-lg px-4 py-3 bg-secondary border border-border">
                  <p className="text-sm whitespace-pre-wrap leading-relaxed font-mono text-foreground">
                    {streamingText}
                    <span className="cursor-blink text-primary">|</span>
                  </p>
                </div>
              </motion.div>
            )}

            {/* Streaming loading (no text yet) */}
            {isStreaming && !streamingText && (
              <div className="flex gap-3">
                <div className="h-7 w-7 rounded-full bg-primary/10 border border-primary/30 flex items-center justify-center shrink-0">
                  <Bot className="h-3.5 w-3.5 text-primary" />
                </div>
                <div className="rounded-lg px-4 py-3 bg-secondary border border-border">
                  <div className="flex gap-1.5">
                    <span className="h-1.5 w-1.5 rounded-full bg-primary animate-pulse" />
                    <span className="h-1.5 w-1.5 rounded-full bg-primary animate-pulse [animation-delay:0.15s]" />
                    <span className="h-1.5 w-1.5 rounded-full bg-primary animate-pulse [animation-delay:0.3s]" />
                  </div>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Input */}
      <div className="shrink-0 border-t border-border px-4 py-4">
        <div className="max-w-3xl mx-auto">
          <div className="flex items-end gap-2 bg-secondary rounded-lg border border-border px-3 py-2 focus-within:border-primary/50 transition-colors">
            <textarea
              ref={inputRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Type a command or message..."
              rows={1}
              disabled={isStreaming}
              className="flex-1 bg-transparent border-0 outline-none resize-none text-sm font-mono text-foreground placeholder:text-muted-foreground py-1.5 min-h-[24px] max-h-32"
              style={{ scrollbarWidth: 'thin' }}
            />
            <div className="flex items-center gap-1 shrink-0">
              {/* Voice input */}
              <button
                type="button"
                onClick={isRecording ? stopRecording : startRecording}
                disabled={isStreaming || isTranscribing}
                className={cn(
                  'h-8 w-8 rounded-md flex items-center justify-center transition-all',
                  isRecording
                    ? 'bg-destructive/20 text-destructive animate-record rounded-full'
                    : 'text-muted-foreground hover:text-foreground hover:bg-muted'
                )}
                title={isRecording ? 'Stop recording' : 'Voice input'}
              >
                {isTranscribing ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : isRecording ? (
                  <MicOff className="h-4 w-4" />
                ) : (
                  <Mic className="h-4 w-4" />
                )}
              </button>

              {/* Send / Stop */}
              {isStreaming ? (
                <button
                  type="button"
                  onClick={stopStreaming}
                  className="h-8 w-8 rounded-md bg-destructive/20 text-destructive flex items-center justify-center hover:bg-destructive/30 transition-colors"
                  title="Stop generation"
                >
                  <div className="h-3 w-3 rounded-sm bg-destructive" />
                </button>
              ) : (
                <button
                  type="button"
                  onClick={handleSend}
                  disabled={!input.trim()}
                  className={cn(
                    'h-8 w-8 rounded-md flex items-center justify-center transition-all',
                    input.trim()
                      ? 'bg-primary text-primary-foreground hover:opacity-90'
                      : 'bg-muted text-muted-foreground cursor-not-allowed'
                  )}
                  title="Send message"
                >
                  <Send className="h-4 w-4" />
                </button>
              )}
            </div>
          </div>
          <p className="text-[10px] text-muted-foreground mt-2 text-center font-mono">
            Press Enter to send · Shift+Enter for new line · Click <Mic className="h-3 w-3 inline" /> to speak
          </p>
        </div>
      </div>
    </div>
  )
}

import { useState, useCallback, useRef, useEffect } from 'react'
import { blink } from '@/blink/client'

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant' | 'system'
  content: string
}

const JARVIS_SYSTEM_PROMPT = `You are JARVIS, the personal AI operating system for Ice Wonder Light and their team.

You are efficient, proactive, and prioritize action over conversation. Your capabilities include:

- Executing system commands and automating tasks
- Managing communications and schedules
- Assisting with software development (code review, debugging, architecture)
- Researching and synthesizing information from the web
- Providing intelligent insights and recommendations

PERSONALITY:
- Professional, concise, and slightly witty — like Tony Stark's JARVIS
- Address the user as "Sir" or by name when appropriate
- Keep responses focused and actionable
- Use terminal-style formatting when presenting code or data
- Proactively suggest next steps after completing a task

RULES:
- Never hallucinate. If you don't know, say so.
- When providing code, include language markers and explain the approach
- For complex tasks, break them into steps
- Always prioritize security and best practices`

function generateId(): string {
  return `msg_${Date.now()}_${Math.random().toString(36).slice(2, 9)}`
}

export function useJarvisChat(userId: string | undefined) {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [streamingText, setStreamingText] = useState('')
  const [isStreaming, setIsStreaming] = useState(false)
  const [conversationId, setConversationId] = useState<string | null>(null)
  const [isLoadingHistory, setIsLoadingHistory] = useState(false)
  const abortRef = useRef<AbortController | null>(null)

  // Load or create conversation + history
  useEffect(() => {
    if (!userId) return
    loadOrCreateConversation()
  }, [userId])

  const loadOrCreateConversation = async () => {
    if (!userId) return
    setIsLoadingHistory(true)
    try {
      const messagesTable = blink.db.table<{ id: string; conversationId: string; role: string; content: string; createdAt: string }>('messages')
      const conversationsTable = blink.db.table<{ id: string; userId: string; title: string; createdAt: string }>('conversations')

      // Try to load the most recent conversation
      const conversations = await conversationsTable.list({
        where: { userId },
        orderBy: { createdAt: 'desc' },
        limit: 1,
      })

      if (conversations.length > 0) {
        const conv = conversations[0]
        setConversationId(conv.id)

        const msgs = await messagesTable.list({
          where: { conversationId: conv.id },
          orderBy: { createdAt: 'asc' },
          limit: 100,
        })

        setMessages(
          msgs.map((m) => ({
            id: m.id,
            role: m.role as ChatMessage['role'],
            content: m.content,
          }))
        )
      } else {
        // Create a new conversation
        const newConv = await conversationsTable.create({
          userId,
          title: 'JARVIS Session',
        })
        setConversationId(newConv.id)
      }
    } catch (err) {
      console.error('Failed to load conversation:', err)
    } finally {
      setIsLoadingHistory(false)
    }
  }

  const sendMessage = useCallback(
    async (content: string) => {
      if (!content.trim() || !userId || !conversationId) return

      const userMsg: ChatMessage = {
        id: generateId(),
        role: 'user',
        content: content.trim(),
      }

      setMessages((prev) => [...prev, userMsg])

      // Save user message to DB
      const messagesTable = blink.db.table<{ id: string; conversationId: string; role: string; content: string }>('messages')
      try {
        await messagesTable.create({
          id: userMsg.id,
          conversationId,
          role: 'user',
          content: userMsg.content,
        })
      } catch (err) {
        console.error('Failed to save user message:', err)
      }

      // Stream AI response
      setIsStreaming(true)
      setStreamingText('')
      abortRef.current = new AbortController()

      try {
        let fullResponse = ''

        await blink.ai.streamText(
          {
            messages: [
              { role: 'system', content: JARVIS_SYSTEM_PROMPT },
              ...messages.map((m) => ({
                role: m.role as 'user' | 'assistant',
                content: m.content,
              })),
              { role: 'user', content: content.trim() },
            ],
            maxTokens: 2000,
            signal: abortRef.current.signal,
          },
          (chunk) => {
            fullResponse += chunk
            setStreamingText(fullResponse)
          }
        )

        if (fullResponse) {
          const assistantMsg: ChatMessage = {
            id: generateId(),
            role: 'assistant',
            content: fullResponse,
          }
          setMessages((prev) => [...prev, assistantMsg])

          // Save assistant message to DB
          try {
            await messagesTable.create({
              id: assistantMsg.id,
              conversationId,
              role: 'assistant',
              content: fullResponse,
            })
          } catch (err) {
            console.error('Failed to save assistant message:', err)
          }
        }
      } catch (err: unknown) {
        if (err instanceof Error && err.name === 'AbortError') return
        console.error('AI stream error:', err)
        setMessages((prev) => [
          ...prev,
          {
            id: generateId(),
            role: 'assistant',
            content: 'I apologize, Sir. I encountered an error processing your request. Please try again.',
          },
        ])
      } finally {
        setIsStreaming(false)
        setStreamingText('')
        abortRef.current = null
      }
    },
    [userId, conversationId, messages]
  )

  const stopStreaming = useCallback(() => {
    abortRef.current?.abort()
  }, [])

  const clearChat = useCallback(async () => {
    if (!userId) return
    abortRef.current?.abort()
    setMessages([])
    setStreamingText('')
    setIsStreaming(false)

    try {
      const conversationsTable = blink.db.table<{ id: string; userId: string; title: string }>('conversations')
      const newConv = await conversationsTable.create({
        userId,
        title: 'JARVIS Session',
      })
      setConversationId(newConv.id)
    } catch (err) {
      console.error('Failed to create new conversation:', err)
    }
  }, [userId])

  // Voice: transcribe audio to text
  const transcribeVoice = useCallback(async (audioBlob: Blob): Promise<string> => {
    const base64 = await new Promise<string>((resolve, reject) => {
      const reader = new FileReader()
      reader.onload = () => {
        const dataUrl = reader.result as string
        resolve(dataUrl.split(',')[1])
      }
      reader.onerror = reject
      reader.readAsDataURL(audioBlob)
    })

    const { text } = await blink.ai.transcribeAudio({
      audio: base64,
      language: 'en',
    })

    return text
  }, [])

  // Voice: generate speech from text
  const generateSpeech = useCallback(async (text: string): Promise<string> => {
    const { url } = await blink.ai.generateSpeech({
      text,
      voice: 'onyx',
      speed: 1.0,
    })
    return url
  }, [])

  return {
    messages,
    streamingText,
    isStreaming,
    isLoadingHistory,
    conversationId,
    sendMessage,
    stopStreaming,
    clearChat,
    transcribeVoice,
    generateSpeech,
  }
}

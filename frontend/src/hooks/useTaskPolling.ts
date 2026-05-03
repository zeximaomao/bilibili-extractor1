import { useEffect, useRef, useCallback, useState } from 'react'
import { getTaskStatus } from '../services/api'
import type { TaskStatusResponse } from '../services/api'

export default function useTaskPolling(taskId: string | null) {
  const [task, setTask] = useState<TaskStatusResponse | null>(null)
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null)

  const poll = useCallback(async () => {
    if (!taskId) return
    try {
      const data = await getTaskStatus(taskId)
      setTask(data)
      if (data.state === 'completed' || data.state === 'failed') {
        if (timerRef.current) {
          clearInterval(timerRef.current)
          timerRef.current = null
        }
      }
    } catch {
      // 静默失败，下一次轮询重试
    }
  }, [taskId])

  useEffect(() => {
    if (!taskId) {
      setTask(null)
      return
    }

    // 立即轮询一次
    poll()

    // 每 2 秒轮询
    timerRef.current = setInterval(poll, 2000)

    return () => {
      if (timerRef.current) {
        clearInterval(timerRef.current)
        timerRef.current = null
      }
    }
  }, [taskId, poll])

  const reset = useCallback(() => {
    setTask(null)
    if (timerRef.current) {
      clearInterval(timerRef.current)
      timerRef.current = null
    }
  }, [])

  return { task, reset }
}

// Tooltip nổi dùng cho các phần không phải biểu đồ Recharts (bản đồ nhiệt, danh sách xếp hạng)
import { useCallback, useEffect, useState, type ReactNode } from 'react'
import { createPortal } from 'react-dom'

export function useFloatTip() {
  const [tip, setTip] = useState<{ x: number; y: number; node: ReactNode } | null>(null)
  const show = useCallback((e: React.PointerEvent, node: ReactNode) => setTip({ x: e.clientX, y: e.clientY, node }), [])
  const hide = useCallback(() => setTip(null), [])
  useEffect(() => {
    if (!tip) return
    window.addEventListener('scroll', hide, { passive: true })
    return () => window.removeEventListener('scroll', hide)
  }, [tip, hide])
  const el = tip
    ? createPortal(
        <div
          className="pointer-events-none fixed z-[100]"
          style={{
            left: Math.min(tip.x + 14, window.innerWidth - 260),
            top: tip.y + 14 > window.innerHeight - 160 ? tip.y - 150 : tip.y + 14,
          }}
        >
          {tip.node}
        </div>,
        document.body,
      )
    : null
  return { show, hide, el }
}

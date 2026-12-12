/**
 * Lightweight, XSS-safe Markdown renderer for AI interview bubbles and feedback summaries.
 * Escapes raw HTML first, then formats code blocks, headings, lists, blockquotes, bold/italic, and inline code.
 */

function escapeHtml(raw: string): string {
  return raw
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

function formatInline(text: string): string {
  // Inline code spans (protect contents from bold/italic formatting)
  const codeTokens: string[] = []
  let s = text.replace(/`([^`\n]+)`/g, (_m, code: string) => {
    const idx = codeTokens.length
    codeTokens.push(
      `<code class="px-1.5 py-0.5 rounded bg-slate-100 text-indigo-700 font-mono text-[12px]">${code}</code>`
    )
    return `\u0000CODE${idx}\u0000`
  })

  // Bold & italic
  s = s.replace(/\*\*([^*\n]+)\*\*/g, '<strong class="font-bold text-slate-900">$1</strong>')
  s = s.replace(/__([^_\n]+)__/g, '<strong class="font-bold text-slate-900">$1</strong>')
  s = s.replace(/(^|[^*])\*([^*\n]+)\*(?!\*)/g, '$1<em class="italic">$2</em>')

  // Restore inline code tokens
  s = s.replace(/\u0000CODE(\d+)\u0000/g, (_m, i: string) => codeTokens[Number(i)] || '')
  return s
}

export function renderMarkdown(source: string): string {
  if (!source) return ''

  // Extract fenced code blocks before escaping & block parsing
  const fencedBlocks: string[] = []
  const placeholderText = source.replace(/```([a-zA-Z0-9_+-]*)\n?([\s\S]*?)```/g, (_m, lang: string, code: string) => {
    const idx = fencedBlocks.length
    const safeCode = escapeHtml(code.replace(/\n$/, ''))
    const langLabel = lang ? `<div class="text-[10px] uppercase tracking-wider text-slate-400 mb-1.5 font-mono">${escapeHtml(lang)}</div>` : ''
    fencedBlocks.push(
      `<pre class="my-2.5 p-3 rounded-xl bg-slate-900 text-slate-100 overflow-x-auto text-xs leading-relaxed font-mono">${langLabel}<code>${safeCode}</code></pre>`
    )
    return `\n\u0000FENCE${idx}\u0000\n`
  })

  const lines = escapeHtml(placeholderText).split(/\r?\n/)
  const out: string[] = []
  let inUl = false
  let inOl = false
  let paragraphBuf: string[] = []

  const flushParagraph = () => {
    if (paragraphBuf.length > 0) {
      out.push(`<p class="my-1.5 leading-relaxed">${paragraphBuf.join('<br />')}</p>`)
      paragraphBuf = []
    }
  }

  const closeLists = () => {
    if (inUl) {
      out.push('</ul>')
      inUl = false
    }
    if (inOl) {
      out.push('</ol>')
      inOl = false
    }
  }

  for (const rawLine of lines) {
    const trimmed = rawLine.trim()

    // Fenced code block placeholder
    const fenceMatch = trimmed.match(/^\u0000FENCE(\d+)\u0000$/)
    if (fenceMatch) {
      flushParagraph()
      closeLists()
      out.push(fencedBlocks[Number(fenceMatch[1])] || '')
      continue
    }

    if (!trimmed) {
      flushParagraph()
      closeLists()
      continue
    }

    // Horizontal rule
    if (/^([-*_]){3,}$/.test(trimmed)) {
      flushParagraph()
      closeLists()
      out.push('<hr class="my-3 border-slate-200" />')
      continue
    }

    // Headings
    const headingMatch = trimmed.match(/^(#{1,4})\s+(.+)$/)
    if (headingMatch) {
      flushParagraph()
      closeLists()
      const level = (headingMatch[1] || '#').length
      const content = formatInline(headingMatch[2] || '')
      const cls =
        level === 1
          ? 'text-base font-black text-slate-900 mt-3 mb-1.5'
          : level === 2
            ? 'text-[15px] font-bold text-slate-900 mt-3 mb-1'
            : 'text-sm font-bold text-slate-800 mt-2.5 mb-1'
      out.push(`<h${level} class="${cls}">${content}</h${level}>`)
      continue
    }

    // Blockquote
    const quoteMatch = trimmed.match(/^&gt;\s?(.*)$/)
    if (quoteMatch) {
      flushParagraph()
      closeLists()
      out.push(
        `<blockquote class="my-2 pl-3 border-l-3 border-indigo-400 text-slate-600 bg-slate-50/80 py-1.5 pr-2 rounded-r-lg">${formatInline(quoteMatch[1] || '')}</blockquote>`
      )
      continue
    }

    // Unordered list
    const ulMatch = trimmed.match(/^[-*•]\s+(.+)$/)
    if (ulMatch) {
      flushParagraph()
      if (inOl) {
        out.push('</ol>')
        inOl = false
      }
      if (!inUl) {
        out.push('<ul class="my-1.5 pl-5 list-disc space-y-1">')
        inUl = true
      }
      out.push(`<li>${formatInline(ulMatch[1] || '')}</li>`)
      continue
    }

    // Ordered list
    const olMatch = trimmed.match(/^\d+[.、]\s+(.+)$/)
    if (olMatch) {
      flushParagraph()
      if (inUl) {
        out.push('</ul>')
        inUl = false
      }
      if (!inOl) {
        out.push('<ol class="my-1.5 pl-5 list-decimal space-y-1">')
        inOl = true
      }
      out.push(`<li>${formatInline(olMatch[1] || '')}</li>`)
      continue
    }

    // Normal paragraph line
    closeLists()
    paragraphBuf.push(formatInline(trimmed))
  }

  flushParagraph()
  closeLists()

  return out.join('')
}

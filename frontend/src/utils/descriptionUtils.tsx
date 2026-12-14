import React from 'react';

/**
 * Decodes all common and numeric HTML entities.
 */
export function decodeHtmlEntities(str: string): string {
  if (!str) return '';
  return str
    .replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#039;|&apos;/g, "'")
    .replace(/&#038;/g, '&')
    .replace(/&nbsp;/g, ' ')
    .replace(/&bull;/g, '•')
    .replace(/&ndash;/g, '–')
    .replace(/&mdash;/g, '—')
    .replace(/&#8211;/g, '–')
    .replace(/&#8212;/g, '—')
    .replace(/&#8216;|&#8217;|&rsquo;|&lsquo;/g, "'")
    .replace(/&#8220;|&#8221;|&rdquo;|&ldquo;/g, '"');
}

/**
 * Cleans raw HTML, escaped HTML tags, and HTML entities into clean normal content text.
 */
export function cleanDescriptionText(raw: string): string {
  if (!raw) return '';

  // 1. Double entity decode to handle &amp;lt;p&amp;gt; or &lt;p&gt;
  let text = decodeHtmlEntities(raw);
  text = decodeHtmlEntities(text);

  // 2. Fix corrupted unicode characters
  text = text.replace(/([a-zA-Z])\ufffd([a-zA-Z])/g, "$1'$2");
  text = text.replace(/\ufffd/g, ' – ');

  // 3. Process HTML tags if present
  if (/<[a-zA-Z/][^>]*>/.test(text)) {
    text = text.replace(/<\/?(?:h[1-6]|p|div|section|article|header|footer)[^>]*>/gi, '\n\n');
    text = text.replace(/<br\s*\/?>/gi, '\n');
    text = text.replace(/<hr\s*\/?>/gi, '\n\n');
    text = text.replace(/<\/?(?:ul|ol)[^>]*>/gi, '\n\n');
    text = text.replace(/<li[^>]*>/gi, '\n• ');
    text = text.replace(/<\/li>/gi, '');
    text = text.replace(/<\/?(?:b|strong|i|em|u|span|a|code)[^>]*>/gi, '');
    text = text.replace(/<[^>]+>/g, '');
  }

  // 4. Final entity unescape
  text = decodeHtmlEntities(text);

  // 5. Clean extra whitespace line by line
  const lines = text.split('\n').map((line) => line.replace(/[ \t]+/g, ' ').trim());
  const cleaned = lines.join('\n').replace(/\n{3,}/g, '\n\n').trim();

  return cleaned;
}

/**
 * Strips all HTML/line breaks into a single clean line for card snippet previews.
 */
export function cleanSnippetText(raw: string): string {
  const cleaned = cleanDescriptionText(raw);
  return cleaned.replace(/\s+/g, ' ').trim();
}

/**
 * Formats job description text into clean normal content with clear section
 * headers, bullet points, and paragraphs.
 */
export const FormattedDescription: React.FC<{ text: string; className?: string }> = ({
  text,
  className = '',
}) => {
  const cleaned = cleanDescriptionText(text);
  if (!cleaned) return null;

  // Split into distinct blocks by double newline
  const blocks = cleaned.split(/\n\n+/).filter((b) => b.trim().length > 0);

  return (
    <div className={`space-y-3 ${className}`}>
      {blocks.map((block, blockIdx) => {
        const lines = block.split('\n').map((l) => l.trim()).filter((l) => l.length > 0);
        const isBulletList = lines.every((line) => line.startsWith('•') || line.startsWith('-'));

        if (isBulletList) {
          return (
            <ul key={blockIdx} className="space-y-1.5 my-2">
              {lines.map((line, lineIdx) => {
                const bulletContent = line.replace(/^[•\-*]\s*/, '').trim();
                return (
                  <li key={lineIdx} className="flex items-start gap-2 text-sm text-slate-300 leading-relaxed">
                    <span className="text-indigo-400 font-bold select-none mt-0.5">•</span>
                    <span>{bulletContent}</span>
                  </li>
                );
              })}
            </ul>
          );
        }

        // Check if single short line is a section header (e.g. ends with ':' or short title)
        const isHeader = lines.length === 1 && (
          block.endsWith(':') ||
          (block.length < 80 && !block.includes('.') && !block.includes(','))
        );

        if (isHeader) {
          return (
            <h4
              key={blockIdx}
              className="text-sm font-bold text-slate-100 tracking-wide pt-2 pb-0.5 border-b border-slate-800/80"
            >
              {block}
            </h4>
          );
        }

        // Paragraph block with possible inline bullets
        return (
          <div key={blockIdx} className="space-y-1.5">
            {lines.map((line, lineIdx) => {
              if (line.startsWith('•') || line.startsWith('-')) {
                const bulletContent = line.replace(/^[•\-*]\s*/, '').trim();
                return (
                  <div key={lineIdx} className="flex items-start gap-2 text-sm text-slate-300 leading-relaxed pl-2">
                    <span className="text-indigo-400 font-bold select-none mt-0.5">•</span>
                    <span>{bulletContent}</span>
                  </div>
                );
              }
              return (
                <p key={lineIdx} className="text-sm text-slate-300 leading-relaxed">
                  {line}
                </p>
              );
            })}
          </div>
        );
      })}
    </div>
  );
};

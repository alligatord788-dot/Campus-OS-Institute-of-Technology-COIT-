/* Hand-drawn style line art for the institute. Strokes use currentColor (ink);
   washes use the accent so both themes work. Purely decorative: aria-hidden. */

export function Crest({ size = 34 }: { size?: number }) {
  return (
    <svg className="brand-mark" width={size} height={size} viewBox="0 0 48 48" aria-hidden fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
      <path d="M24 3.5c6.2 2.8 12 3.4 17 3v16.2c0 10-7.3 16.8-17 21.8C14.3 39.5 7 32.7 7 22.7V6.5c5 .4 10.8-.2 17-3Z" fill="var(--surface-1)" />
      <path d="M12.5 27.5c3.6-1.6 7.5-1.6 11.5.6 4-2.2 7.9-2.2 11.5-.6v-12c-3.6-1.6-7.5-1.6-11.5.6-4-2.2-7.9-2.2-11.5-.6v12Z" />
      <path d="M24 16.1v12" />
      <path d="M24 9.2v3.2M21.6 10.4l1.2 1.3M26.4 10.4l-1.2 1.3" stroke="var(--accent)" />
      <path d="M14.5 33.5c3 2.6 6.2 4.4 9.5 5.8 3.3-1.4 6.5-3.2 9.5-5.8" />
    </svg>
  );
}

/* The main building with its clock tower, a neem tree and a cycle stand. */
export function CampusArt({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 640 380" aria-hidden fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">
      {/* sky wash and sun */}
      <path d="M40 300c40-70 140-120 270-128 140-8 240 40 300 128" stroke="none" fill="var(--accent-soft)" opacity="0.8" />
      <circle cx="508" cy="92" r="30" stroke="var(--accent)" fill="var(--accent-soft)" />
      <path d="M460 140c18-3 34 1 48-2M482 152c14-2 26 0 38-2" stroke="var(--accent)" opacity="0.7" />
      {/* birds */}
      <path d="M150 86c5-5 9-5 12 0 3-5 7-5 12 0M196 66c4-4 7-4 9 0 2-4 5-4 9 0M120 112c3-3 6-3 8 0 2-3 5-3 8 0" strokeWidth="1.4" />
      {/* ground */}
      <path d="M18 318c90-6 190-3 300-5 120-2 220 2 304 6" />
      <path d="M60 330c60 2 110 1 160 0M380 331c70 1 130 2 190 0" opacity="0.45" />
      {/* main block */}
      <path d="M176 314V196.5c0-.8.6-1.5 1.5-1.5h289c.8 0 1.5.7 1.5 1.5V314" fill="var(--surface-1)" />
      <path d="M170 196h302M174 188h294l-8-10H183l-9 10Z" />
      {/* clock tower */}
      <path d="M290 196V112h64v84" fill="var(--surface-1)" />
      <path d="M284 112h76M290 112l32-34 32 34" />
      <path d="M322 78V58M322 58c6 2 12 2 18 0v8c-6 2-12 2-18 0" />
      <circle cx="322" cy="140" r="15" />
      <path d="M322 140v-9M322 140l7 4" />
      <path d="M300 170h44M300 182h44" opacity="0.5" />
      {/* arched corridor */}
      {[196, 230, 380, 414].map((x) => (
        <path key={x} d={`M${x} 314v-46c0-9 7-16 14-16s14 7 14 16v46`} />
      ))}
      <path d="M300 314v-52c0-12 10-22 22-22s22 10 22 22v52" fill="var(--primary-soft)" />
      {/* windows */}
      {[198, 232, 382, 416].map((x) => (
        <g key={x}><path d={`M${x + 2} 212h20v22h-20z`} /><path d={`M${x + 12} 212v22M${x + 2} 223h20`} opacity="0.6" /></g>
      ))}
      {/* steps */}
      <path d="M286 314h72M292 320h60M298 326h48" />
      {/* neem tree */}
      <path d="M560 318c-2-40 1-74 6-104M566 250c-14-8-22-20-26-34M566 236c12-6 20-16 22-30" />
      <path d="M520 214c-18-6-22-28-6-38-6-18 12-34 30-26 8-18 34-18 42 0 18-6 34 10 26 28 16 10 10 34-8 36-4 14-22 20-34 12-12 10-34 8-40-6-6 2-10-2-10-6Z" fill="var(--success-soft)" />
      <path d="M540 196c6-4 10-4 14 0M578 178c5-3 9-3 12 0M560 212c4-3 8-3 11 0" opacity="0.6" />
      {/* small tree left */}
      <path d="M92 318v-50" />
      <path d="M92 270c-26 0-34-30-14-42-4-22 26-30 36-12 22-4 30 26 12 38 0 12-14 18-34 16Z" fill="var(--success-soft)" />
      {/* cycle stand */}
      <g transform="translate(108 288)">
        <circle cx="12" cy="18" r="11" /><circle cx="52" cy="18" r="11" />
        <path d="M12 18l14-20h20l6 20M26-2l8 20 12-20M22-8h10M46-2l-2-8h8" />
      </g>
      {/* lamp post */}
      <path d="M494 318v-76M486 242h16l-3-10h-10z" />
    </svg>
  );
}

/* Small open-book doodle for empty states and section breaks. */
export function BookDoodle({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 120 70" aria-hidden fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
      <path d="M10 56c16-7 32-7 50 2 18-9 34-9 50-2V14c-16-7-32-7-50 2-18-9-34-9-50-2v42Z" fill="var(--surface-1)" />
      <path d="M60 16v42M20 24c10-3 20-3 30 1M20 34c10-3 20-3 30 1M70 25c10-4 20-4 30-1M70 35c10-4 20-4 30-1" opacity="0.55" />
      <path d="M84 4l4 8M96 8l-6 6" stroke="var(--accent)" />
    </svg>
  );
}

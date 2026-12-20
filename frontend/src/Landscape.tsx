export default function Landscape() {
  return (
    <svg className="landscape" viewBox="0 0 700 250" aria-hidden="true">
      <defs>
        <linearGradient id="mist" x2="0" y2="1">
          <stop stopColor="#d2e1d9" />
          <stop offset="1" stopColor="#f7edcf" />
        </linearGradient>
        <linearGradient id="fade">
          <stop stopColor="#eaf0e8" />
          <stop offset=".42" stopColor="#eaf0e8" stopOpacity="0" />
        </linearGradient>
        <g id="pine">
          <path d="M0 0l-6 16 3-1-7 13 5-2-9 15h28L5 26l5 2-7-13 3 1Z" />
          <path d="M-1 39h2v9h-2z" />
        </g>
        <g id="coach">
          <rect width="143" height="45" rx="5" fill="#203939" />
          <rect y="2" width="142" height="37" rx="4" fill="#f8e8c6" />
          <path fill="#b7462b" d="M0 26h142v11H0z" />
          <path stroke="#e25e36" strokeWidth="3" d="M0 7h142" />
          {Array.from({ length: 9 }, (_, i) => (
            <rect
              key={i}
              x={6 + i * 15}
              y="12"
              width="11"
              height="11"
              rx="2"
              fill="#254749"
            />
          ))}
        </g>
      </defs>
      <path fill="url(#mist)" d="M0 0h700v250H0z" />
      <circle cx="465" cy="84" r="50" fill="#ffbd72" />
      <path
        fill="#adc8bf"
        d="M0 144L135 61l56 26 65-36 28 13 26-15 109 57 99-29 52-35 28 10L700 5V250H0"
      />
      <path
        fill="#83aaa2"
        d="M0 170L205 88l58 15 52-20 80 31 87 6 102-46 38 6 78-40v210H0"
      />
      <path d="M100 119q190-17 390 9l210-42v146H100" fill="#dbe3ce" />
      <path fill="#55877e" d="M0 206l270-70 76 15 168-13 84-24 102-51v187H0" />
      {Array.from({ length: 66 }, (_, i) => (
        <use
          key={i}
          href="#pine"
          fill={i % 3 ? "#43756b" : "#38665f"}
          transform={`translate(${i * 10 + 80} ${155 - Math.max(0, i - 38) * 2.7}) scale(${0.36 + ((i * 17) % 13) / 21}) translate(0 -38)`}
        />
      ))}
      <g stroke="#335653" strokeWidth="2" fill="none">
        <path d="M290 197V97h32m-32 17 20-17m274 94V63h-47m47 24-33-24" />
        <path
          strokeWidth="1"
          d="M0 72Q151 120 315 97Q423 107 545 63L700 41M0 136l315-20 230-31 155-18"
        />
      </g>
      <g transform="translate(328 151) rotate(-4)">
        <use href="#coach" x="107" />
        <use href="#coach" x="252" />
        <path fill="#203939" d="M-6 44V23L7 1h48l7-5h32l10 6v42z" />
        <path fill="#df5832" d="M-5 39V23L7 4h96v35Z" />
        <path
          fill="#193b3b"
          d="M0 21l9-14h15v14zm27 0V7h13v14zm19-12h10v12H46zm43 0h9v12h-9z"
        />
        <path fill="#ffda93" d="M-5 26h47l8 4h53v4H48l-8-4H-5z" />
        <path
          stroke="#873d2e"
          strokeWidth="2"
          d="M62 11h21M62 15h21M62 19h21"
        />
        <circle fill="#fffbd4" cx="10" cy="29" r="3" />
        <circle fill="#fffbd4" cx="32" cy="29" r="3" />
        <path
          d="M60-5L86-20 63-30h20"
          stroke="#253f40"
          strokeWidth="3"
          fill="none"
        />
      </g>
      <path fill="#1c4140" d="M0 219l700-52v8L0 228zm0 14 700-54v71H0z" />
      {[0, 1, 2, 3, 4, 5].map((i) => (
        <use
          key={i}
          href="#pine"
          fill="#153938"
          transform={`translate(${610 + i * 19} 255) scale(${1.4 + ((i * 13) % 5) * 0.5}) translate(0 -46)`}
        />
      ))}
      <path fill="url(#fade)" d="M0 0h700v250H0z" />
    </svg>
  );
}

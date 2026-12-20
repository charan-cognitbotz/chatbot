import React from 'react';

export function CognitChatLogo({ size = 34 }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      style={{ flexShrink: 0, display: 'block' }}
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="cognitchat-grad" x1="0" y1="0" x2="64" y2="64" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#2563eb" />
          <stop offset="100%" stopColor="#7c3aed" />
        </linearGradient>
      </defs>
      <rect width="64" height="64" rx="16" fill="#0f172a" />
      <path
        d="M15 20C15 15.5817 18.5817 12 23 12H43C47.4183 12 51 15.5817 51 20V35C51 39.4183 47.4183 43 43 43H28L18 51V43H23C18.5817 43 15 39.4183 15 35V20Z"
        fill="url(#cognitchat-grad)"
      />
      <circle cx="27" cy="27.5" r="2.8" fill="#ffffff" />
      <circle cx="39" cy="27.5" r="2.8" fill="#ffffff" />
      <path d="M27 27.5H39M33 21.5V27.5" stroke="#ffffff" strokeWidth="2.2" strokeLinecap="round" />
    </svg>
  );
}

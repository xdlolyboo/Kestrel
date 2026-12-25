import { memo } from 'react';

interface KestrelLogoProps {
  className?: string;
}

export const KestrelLogo = memo(function KestrelLogo({
  className = 'h-8 w-8',
}: KestrelLogoProps) {
  return (
    <svg
      viewBox="0 0 40 40"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      <rect width="40" height="40" rx="8" fill="#B91C1C" />
      <path
        d="M8.5 28.5C13.4 26 17.2 21.5 19.7 15.6L12.5 14L22.8 8.7L27.8 13.4L32 11.8L28.5 17.8L31.4 22.2L23.5 20.9C21 25.3 15.9 29.1 8.5 30.4V28.5Z"
        fill="#FAF8F4"
      />
      <circle cx="25.3" cy="13.2" r="1.2" fill="#B91C1C" />
    </svg>
  );
});

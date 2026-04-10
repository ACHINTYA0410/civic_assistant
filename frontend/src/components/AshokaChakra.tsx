const AshokaChakra = ({ className = "w-10 h-10" }: { className?: string }) => (
  <svg viewBox="0 0 100 100" className={className} aria-hidden="true">
    <circle cx="50" cy="50" r="48" fill="none" stroke="hsl(var(--navy))" strokeWidth="2" opacity="0.2" />
    <circle cx="50" cy="50" r="10" fill="hsl(var(--navy))" opacity="0.15" />
    {Array.from({ length: 24 }).map((_, i) => {
      const angle = (i * 15 * Math.PI) / 180;
      return (
        <line
          key={i}
          x1={50 + 14 * Math.cos(angle)}
          y1={50 + 14 * Math.sin(angle)}
          x2={50 + 44 * Math.cos(angle)}
          y2={50 + 44 * Math.sin(angle)}
          stroke="hsl(var(--navy))"
          strokeWidth="1.5"
          opacity="0.15"
        />
      );
    })}
  </svg>
);

export default AshokaChakra;

export function BrandMark({ size = 'sm', className = '' }) {
  const sizeClasses =
    size === 'lg'
      ? 'h-12 w-12'
      : size === 'md'
        ? 'h-10 w-10'
        : 'h-8 w-8';

  return (
    <div
      className={[
        'inline-flex items-center justify-center overflow-hidden rounded-2xl shadow-soft border border-slate-200/70 bg-white/70',
        sizeClasses,
        className
      ].join(' ')}
    >
      <img src="/profolio-logo.png" alt="Profolio" className="w-full h-full object-contain" />
    </div>
  );
}


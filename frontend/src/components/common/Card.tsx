import React from 'react';

interface CardProps {
  children: React.ReactNode;
  title?: string;
  subtitle?: string;
  action?: React.ReactNode;
  className?: string;
}

export const Card: React.FC<CardProps> = ({
  children,
  title,
  subtitle,
  action,
  className = '',
}) => {
  return (
    <div className={`bg-white rounded-xl border border-stonegrey-300 shadow-[0_1px_3px_rgba(36,55,70,0.06)] overflow-hidden transition-all duration-200 ${className}`}>
      {(title || action) && (
        <div className="px-5 py-4 border-b border-stonegrey-200 bg-paper-50 flex items-center justify-between">
          <div>
            {title && <h3 className="text-base font-bold text-harbor-900 tracking-tight">{title}</h3>}
            {subtitle && <p className="text-xs text-harbor-500 mt-0.5">{subtitle}</p>}
          </div>
          {action && <div>{action}</div>}
        </div>
      )}
      <div className="p-5">{children}</div>
    </div>
  );
};

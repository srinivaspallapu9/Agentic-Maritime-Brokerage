import React from 'react';

interface BadgeProps {
  children: React.ReactNode;
  variant?: 'primary' | 'success' | 'warning' | 'danger' | 'slate' | 'teal' | 'brass' | 'paper';
  className?: string;
}

export const Badge: React.FC<BadgeProps> = ({ children, variant = 'slate', className = '' }) => {
  const variantStyles = {
    primary: 'bg-harbor-100 text-harbor-800 border-harbor-300',
    success: 'bg-seagreen-50 text-seagreen-700 border-seagreen-200',
    warning: 'bg-amber-50 text-amber-800 border-amber-200',
    danger: 'bg-rose-50 text-rose-700 border-rose-200',
    slate: 'bg-stonegrey-100 text-harbor-700 border-stonegrey-300',
    teal: 'bg-seagreen-50 text-seagreen-700 border-seagreen-300',
    brass: 'bg-brass-50 text-brass-800 border-brass-300',
    paper: 'bg-paper-100 text-harbor-800 border-stonegrey-300',
  };

  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold font-mono tracking-wide border transition-colors ${variantStyles[variant]} ${className}`}
    >
      {children}
    </span>
  );
};
